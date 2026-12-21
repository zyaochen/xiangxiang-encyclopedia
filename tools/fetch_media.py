#!/usr/bin/env python3
"""Fetch verified CC0/CC-BY/Public-Domain photos from Wikimedia for encyclopedia entries.

Every photo is:
  1. Looked up via Wikipedia pageimages (by exact English wiki_title) or Wikimedia Commons
     search fallback.
  2. Verified for an open reusable license (CC0 / Public Domain / CC BY / CC BY-SA / FAL / GFDL).
  3. Center-cropped to 4:3 (480x360) and saved as local WebP (quality=80) under book/assets/photos/.
  4. Recorded with full attribution (author, license, source page, SHA-256) in
     data/media_manifest.json and CREDITS.md.

Usage:
  uv run --with pillow python3 tools/fetch_media.py
  uv run --with pillow python3 tools/fetch_media.py --only giraffe,giant-panda
  python3 tools/fetch_media.py --check
"""

from __future__ import annotations

import argparse
import hashlib
import html
import io
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENTRIES_PATH = ROOT / "data" / "entries.json"
MANIFEST_PATH = ROOT / "data" / "media_manifest.json"
PHOTOS_DIR = ROOT / "book" / "assets" / "photos"
CREDITS_PATH = ROOT / "CREDITS.md"

USER_AGENT = "XiangxiangEncyclopedia/1.0 (https://github.com/zyaochen/xiangxiang-encyclopedia; family kids book)"

ALLOWED_LICENSE_PATTERNS = (
    r"^cc0",
    r"^public domain",
    r"^pd\b",
    r"^pd-",
    r"^cc[\s-]by(\s|$|-)",
    r"^cc[\s-]by[\s-]sa",
    r"^fal\b",
    r"^gfdl\b",
    r"^no restrictions",
)

BAD_TITLE_KEYWORDS = (
    "flag_of_",
    "coat_of_arms",
    "map",
    "range",
    "distribution",
    "location",
    "diagram",
    "chart",
    "logo",
    "icon",
    "symbol",
    "skeleton_diagram",
    "dissection",
    "autopsy",
    "surgery",
    "corpse",
    "dead_",
    "skull_",
    "stamp_",
    "coin_",
)

TARGET_W = 480
TARGET_H = 360

# Curated child-friendly real Wikimedia Commons files for entries whose Wikipedia lead image
# was a diagram, illustration, duplicate, or clinical photo.
CURATED_COMMONS_OVERRIDES: dict[str, str] = {
    "hummingbird": "File:Archilochus_colubris_-flying_-male-8.jpg",
    "lotus-root": "File:JaRenkonLotus11R.jpg",
    "peanut": "File:Peanuts in their shells.jpg",
    "corn": "File:VegCorn.jpg",
    "kiwifruit": "File:Kiwifruit-Actinidia deliciosa sliced.jpg",
    "earthquake": "File:Kinemetrics_seismograph.jpg",
    "karst-cave": "File:Stone_curtains_on_display_at_Reed_Flute_Cave.JPG",
    "human-eye": "File:Human_eye_close_up,_anterior_view.jpg",
    "baby-teeth": "File:Toothbrush_20050716_004.jpg",
    "tongue-taste": "File:Strawberry_ice_cream_cone_(5076899310).jpg",
    "lungs-breathing": "File:Reflection_in_a_soap_bubble_edit.jpg",
    "stomach-digestion": "File:Fruktsallad_(Fruit_salad).jpg",
    "brain-dreams": "File:Center of the Milky Way Galaxy IV – Composite.jpg",
    "nails-hair": "File:Braid_final_rot.jpg",
    "high-speed-rail": "File:CR400AF Fuxing EMU.jpg",
    "tibetan-antelope": "File:Pantholops hodgsonii 367800821.jpg",
    "cricket": "File:Gryllus campestris.jpg",
    "silkworm": "File:Silkworms3000px.jpg",
    "rapeseed-flower": "File:Champ de colza Côte-d'Or Bourgogne avril 2014.jpg",
    "chinese-chestnut": "File:Avignon marchand de marrons chauds à la Porte Saint-Michel Foire Saint-André.jpg",
    "peach": "File:Autumn Red peaches.jpg",
}


def clean_html(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def is_open_license(short_name: str, usage_terms: str = "") -> bool:
    for raw in (short_name, usage_terms):
        val = raw.strip().lower()
        if not val:
            continue
        if "non-commercial" in val or "nc" in re.split(r"[\s\-_/]+", val):
            return False
        if "no-derivatives" in val or "nd" in re.split(r"[\s\-_/]+", val):
            return False
        if any(re.search(pat, val) for pat in ALLOWED_LICENSE_PATTERNS):
            return True
    return False


def is_good_photo_title(title: str) -> bool:
    low = title.lower()
    if not low.endswith((".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff")):
        return False
    return not any(bad in low for bad in BAD_TITLE_KEYWORDS)


NET_ERRORS = (
    urllib.error.URLError,
    TimeoutError,
    OSError,
    json.JSONDecodeError,
    ValueError,
    RuntimeError,
)


def api_get_json(url: str, retries: int = 3) -> dict:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except NET_ERRORS as exc:
            last_err = exc
            time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"API GET failed for {url}: {last_err}")


def fetch_bytes(url: str, retries: int = 3) -> bytes:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=25) as resp:
                return resp.read()
        except NET_ERRORS as exc:
            last_err = exc
            time.sleep(0.9 * (attempt + 1))
    raise RuntimeError(f"Download failed for {url}: {last_err}")


def query_commons_file_info(file_title: str) -> dict | None:
    if not file_title.startswith("File:"):
        file_title = "File:" + file_title
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": file_title,
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": "800",
            "format": "json",
            "redirects": "1",
        }
    )
    data = api_get_json(f"https://commons.wikimedia.org/w/api.php?{params}")
    pages = data.get("query", {}).get("pages", {})
    for page in pages.values():
        infos = page.get("imageinfo")
        if not infos:
            continue
        info = infos[0]
        mime = info.get("mime", "")
        if not mime.startswith("image/") or "svg" in mime or "gif" in mime:
            continue
        meta = info.get("extmetadata", {})
        lic = clean_html(meta.get("LicenseShortName", {}).get("value", ""))
        terms = clean_html(meta.get("UsageTerms", {}).get("value", ""))
        if not is_open_license(lic, terms):
            continue
        width = int(info.get("width", 0) or 0)
        height = int(info.get("height", 0) or 0)
        if width < 320 or height < 220:
            continue
        artist = (
            clean_html(meta.get("Artist", {}).get("value", ""))
            or "Wikimedia Commons contributor"
        )
        if len(artist) > 120:
            artist = artist[:117] + "..."
        thumb_url = info.get("thumburl") or info.get("url")
        desc_url = (
            info.get("descriptionurl")
            or f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(file_title)}"
        )
        return {
            "file_title": page.get("title", file_title),
            "download_url": thumb_url,
            "source_url": desc_url,
            "license": lic or terms,
            "author": artist,
            "orig_width": width,
            "orig_height": height,
        }
    return None


def find_via_wikipedia_lead(wiki_title: str) -> dict | None:
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": wiki_title,
            "prop": "pageimages",
            "piprop": "name",
            "redirects": "1",
            "format": "json",
        }
    )
    data = api_get_json(f"https://en.wikipedia.org/w/api.php?{params}")
    pages = data.get("query", {}).get("pages", {})
    for page in pages.values():
        img_name = page.get("pageimage")
        if img_name and is_good_photo_title(img_name):
            cand = query_commons_file_info("File:" + img_name)
            if cand:
                return cand
    return None


def find_via_commons_search(query: str) -> dict | None:
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "list": "search",
            "srsearch": f"filetype:bitmap {query}",
            "srnamespace": "6",
            "srlimit": "8",
            "format": "json",
        }
    )
    data = api_get_json(f"https://commons.wikimedia.org/w/api.php?{params}")
    results = data.get("query", {}).get("search", [])
    for hit in results:
        title = hit.get("title", "")
        if not is_good_photo_title(title):
            continue
        cand = query_commons_file_info(title)
        if cand:
            return cand
    return None


def crop_and_save_webp(raw_bytes: bytes, dest: Path) -> tuple[int, int, str]:
    from PIL import Image, ImageOps

    img = Image.open(io.BytesIO(raw_bytes))
    img = ImageOps.exif_transpose(img)
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGB")
    if img.mode == "RGBA":
        bg = Image.new("RGB", img.size, (252, 251, 247))
        bg.paste(img, mask=img.split()[3])
        img = bg

    fitted = ImageOps.fit(
        img,
        (TARGET_W, TARGET_H),
        method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.42),
    )
    dest.parent.mkdir(parents=True, exist_ok=True)
    fitted.save(dest, format="WEBP", quality=80, method=6)
    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    return TARGET_W, TARGET_H, digest


def process_entry(entry: dict, force: bool = False) -> tuple[str, dict | None, str]:
    eid = entry["id"]
    dest = PHOTOS_DIR / f"{eid}.webp"
    if not force and dest.exists() and MANIFEST_PATH.exists():
        try:
            old = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            if (
                eid in old
                and old[eid].get("sha256")
                == hashlib.sha256(dest.read_bytes()).hexdigest()
            ):
                return eid, old[eid], "cached"
        except (OSError, json.JSONDecodeError, KeyError):
            old = {}

    cand = None
    override = CURATED_COMMONS_OVERRIDES.get(eid)
    if override:
        try:
            cand = query_commons_file_info(override)
        except NET_ERRORS:
            cand = None

    wiki_title = entry.get("wiki_title", "").strip()
    if not cand and wiki_title:
        try:
            cand = find_via_wikipedia_lead(wiki_title)
        except NET_ERRORS:
            cand = None

    if not cand:
        for q in (entry.get("commons_fallback", ""), entry.get("en", ""), wiki_title):
            if not q:
                continue
            try:
                cand = find_via_commons_search(q)
            except NET_ERRORS:
                cand = None
            if cand:
                break

    if not cand:
        return eid, None, f"NOT FOUND ({wiki_title} / {entry.get('commons_fallback')})"

    raw = fetch_bytes(cand["download_url"])
    w, h, sha = crop_and_save_webp(raw, dest)
    record = {
        "id": eid,
        "code": entry["code"],
        "name": entry["name"],
        "en": entry["en"],
        "file": f"book/assets/photos/{eid}.webp",
        "width": w,
        "height": h,
        "bytes": dest.stat().st_size,
        "sha256": sha,
        "commons_file": cand["file_title"],
        "source_url": cand["source_url"],
        "author": cand["author"],
        "license": cand["license"],
    }
    return eid, record, "downloaded"


def write_credits(entries: list[dict], manifest: dict[str, dict]) -> None:
    lines = [
        "# 图片署名与开放许可清单（CREDITS）",
        "",
        "> 本大百科的所有真实生态与自然照片均来自 Wikimedia Commons 的开放许可（CC0 / Public Domain / CC BY / CC BY-SA 等），经本地裁切压缩为 480×360 WebP 后静态打包，确保零外链裂图与清晰署名。手绘暖纸科普图解（`book/assets/svg/*.svg`）为本项目原创，采用 MIT 协议。",
        "",
        f"共收录实拍照片 **{len(manifest)}** 张。",
        "",
        "| 编号 | 词条 | 本地文件 | 许可证 | 作者 / 来源 | 原图页面 |",
        "|---|---|---|---|---|---|",
    ]
    for e in entries:
        rec = manifest.get(e["id"])
        if not rec:
            continue
        author = rec["author"].replace("|", "／")
        lic = rec["license"].replace("|", "／")
        title = rec["commons_file"].replace("|", "／")
        lines.append(
            f"| {e['code']} | {e['name']}（{e['en']}） | `{rec['file']}` | {lic} | {author} | [{title}]({rec['source_url']}) |"
        )
    lines.append("")
    audio_manifest_path = ROOT / "data" / "audio_manifest.json"
    if audio_manifest_path.exists():
        audio_manifest = json.loads(audio_manifest_path.read_text(encoding="utf-8"))
        by_id = {e["id"]: e for e in entries}
        lines.extend(
            [
                "## 真实动物与自然界声音署名清单（Audio）",
                "",
                f"共收录开放许可短音效 **{len(audio_manifest)}** 段（48 kbps 单声道 MP3，均裁切至 5 秒以内）。",
                "",
                "| 编号 | 词条 | 本地音频 | 时长 | 许可证 | 作者 / 来源 | 原音频页面 |",
                "|---|---|---|---:|---|---|---|",
            ]
        )
        for eid, arec in audio_manifest.items():
            ent = by_id.get(eid)
            if not ent:
                continue
            author = arec["author"].replace("|", "／")
            lic = arec["license"].replace("|", "／")
            title = arec["commons_file"].replace("|", "／")
            lines.append(
                f"| {ent['code']} | {ent['name']}（{ent['en']}） | `{arec['file']}` | {arec['duration_s']}s | {lic} | {author} | [{title}]({arec['source_url']}) |"
            )
        lines.append("")
    rest_manifest_path = ROOT / "data" / "restoration_manifest.json"
    if rest_manifest_path.exists():
        rest_manifest = json.loads(rest_manifest_path.read_text(encoding="utf-8"))
        by_id = {e["id"]: e for e in entries}
        lines.extend(
            [
                "## 古生物博物馆级彩色科学复原画署名清单（Paleoart Restorations）",
                "",
                f"共收录开放许可古生物彩色科学复原画 **{len(rest_manifest)}** 幅（640×400 高清 WebP，在「想想的自然博物馆」恐龙词条可与化石实拍一键切换）。",
                "",
                "| 编号 | 词条 | 本地复原画 | 许可证 | 作者 / 来源 | 原图页面 |",
                "|---|---|---|---|---|---|",
            ]
        )
        for eid, rrec in rest_manifest.items():
            ent = by_id.get(eid)
            if not ent:
                continue
            author = rrec["author"].replace("|", "／")
            lic = rrec["license"].replace("|", "／")
            title = rrec["commons_title"].replace("|", "／")
            lines.append(
                f"| {ent['code']} | {ent['name']}（{ent['en']}） | `book/{rrec['file']}` | {lic} | {author} | [{title}]({rrec['source_url']}) |"
            )
        lines.append("")
    CREDITS_PATH.write_text("\n".join(lines), encoding="utf-8")


def check_media() -> int:
    entries = json.loads(ENTRIES_PATH.read_text(encoding="utf-8"))
    if not MANIFEST_PATH.exists():
        print("FAIL: data/media_manifest.json missing")
        return 1
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    errors: list[str] = []
    for e in entries:
        eid = e["id"]
        rec = manifest.get(eid)
        if not rec:
            errors.append(f"missing manifest record: {eid}")
            continue
        photo = ROOT / rec["file"]
        if not photo.exists():
            errors.append(f"missing photo file: {rec['file']}")
            continue
        if photo.stat().st_size < 1500:
            errors.append(
                f"photo suspiciously small ({photo.stat().st_size}B): {rec['file']}"
            )
        actual_sha = hashlib.sha256(photo.read_bytes()).hexdigest()
        if actual_sha != rec.get("sha256"):
            errors.append(f"sha256 mismatch: {rec['file']}")
        if not is_open_license(rec.get("license", "")):
            errors.append(f"non-open license ({rec.get('license')}): {eid}")
    if not CREDITS_PATH.exists():
        errors.append("CREDITS.md missing")
    if errors:
        for err in errors[:30]:
            print(f"FAIL: {err}")
        print(f"Total media errors: {len(errors)}")
        return 1
    total_mb = sum((ROOT / r["file"]).stat().st_size for r in manifest.values()) / (
        1024 * 1024
    )
    print(
        f"OK: {len(entries)}/{len(entries)} open-licensed WebP photos verified ({total_mb:.2f} MB total)."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check", action="store_true", help="Verify all photos, hashes, and licenses"
    )
    parser.add_argument(
        "--force", action="store_true", help="Re-download even if cached"
    )
    parser.add_argument("--only", default="", help="Comma-separated entry IDs to fetch")
    parser.add_argument("--workers", type=int, default=4, help="Concurrent downloads")
    args = parser.parse_args()

    if args.check:
        return check_media()

    entries = json.loads(ENTRIES_PATH.read_text(encoding="utf-8"))
    manifest: dict[str, dict] = {}
    if MANIFEST_PATH.exists():
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    only_set = (
        {s.strip() for s in args.only.split(",") if s.strip()} if args.only else None
    )
    targets = [e for e in entries if not only_set or e["id"] in only_set]

    failures: list[str] = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(process_entry, e, args.force): e for e in targets}
        for done, fut in enumerate(as_completed(futs), 1):
            eid, rec, status = fut.result()
            if rec:
                manifest[eid] = rec
            else:
                failures.append(f"{eid}: {status}")
            if done % 15 == 0 or done == len(targets) or not rec:
                print(f"[{done}/{len(targets)}] {eid}: {status}", flush=True)

    ordered = {e["id"]: manifest[e["id"]] for e in entries if e["id"] in manifest}
    MANIFEST_PATH.write_text(
        json.dumps(ordered, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    write_credits(entries, ordered)

    if failures:
        print("\nFAILURES:")
        for f in failures:
            print(" -", f)
        return 1
    return check_media()


if __name__ == "__main__":
    sys.exit(main())
