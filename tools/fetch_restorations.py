#!/usr/bin/env python3
"""Fetch and verify open-licensed paleoart life restorations for prehistoric entries.

Saves 640x400 letterboxed/fitted WebP illustrations (preserving full head & tail)
into book/assets/restorations/<slug>.webp, writes data/restoration_manifest.json,
and keeps strict open-license verification identical to fetch_media.py.

Usage:
  uv run --with pillow python3 tools/fetch_restorations.py
  python3 tools/fetch_restorations.py --check
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REST_DIR = ROOT / "book" / "assets" / "restorations"
MANIFEST_PATH = ROOT / "data" / "restoration_manifest.json"
UA = "XiangxiangEncyclopedia/2.0 (https://github.com/zyaochen/xiangxiang-encyclopedia; MIT)"
NET_ERRORS = (
    urllib.error.URLError,
    urllib.error.HTTPError,
    TimeoutError,
    OSError,
    ValueError,
)

# Curated open-licensed museum-grade paleoart life restorations on Wikimedia Commons.
CURATED_RESTORATIONS: dict[str, tuple[str, str]] = {
    "tyrannosaurus-rex": (
        "File:Rjpalmer tyrannosaurusrex (white background).jpg",
        "白垩纪霸王龙彩色科学复原画",
    ),
    "triceratops": (
        "File:Triceratops liveDB.jpg",
        "白垩纪三角龙彩色科学复原画",
    ),
    "stegosaurus": (
        "File:Stegosaurus 2026.jpg",
        "侏罗纪剑龙彩色科学复原画",
    ),
    "brachiosaurus": (
        "File:Brachiosaurus DB flipped.jpg",
        "侏罗纪腕龙彩色科学复原画",
    ),
    "ankylosaurus": (
        "File:Ankylosaurus 2026.jpg",
        "白垩纪甲龙彩色科学复原画",
    ),
    "parasaurolophus": (
        "File:Life reconstruction of Parasaurolophus walkeri.png",
        "白垩纪副栉龙彩色科学复原画",
    ),
    "velociraptor": (
        "File:Fred Wierum Velociraptor.png",
        "白垩纪有羽毛迅猛龙彩色科学复原画",
    ),
    "pteranodon": (
        "File:Pteranodon BW.jpg",
        "白垩纪无齿翼龙展翅彩色科学复原画",
    ),
}

ALLOWED_LICENSE_PATTERNS = (
    r"\bcc0\b",
    r"\bpublic domain\b",
    r"\bpd-",
    r"\bcc[- ]by\b",
    r"\bcc[- ]by-sa\b",
    r"\bfal\b",
    r"\bgfdl\b",
)
FORBIDDEN_LICENSE_PATTERNS = (
    r"\bnc\b",
    r"\bnd\b",
    r"non-commercial",
    r"no derivatives",
    r"fair use",
    r"copyrighted",
    r"all rights reserved",
)


def is_open_license(license_short: str, license_url: str = "") -> bool:
    combined = f"{license_short} {license_url}".lower()
    if not combined.strip():
        return False
    for pat in FORBIDDEN_LICENSE_PATTERNS:
        if re.search(pat, combined):
            return False
    return any(re.search(pat, combined) for pat in ALLOWED_LICENSE_PATTERNS)


def strip_html(raw: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", raw or "")).strip()


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=40) as resp:
        return resp.read()


def query_commons_file(file_title: str) -> dict:
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "format": "json",
            "titles": file_title,
            "prop": "imageinfo",
            "iiprop": "url|extmetadata|mime|size",
            "iiurlwidth": 1200,
        }
    )
    data = fetch_json(f"https://commons.wikimedia.org/w/api.php?{params}")
    pages = list(data.get("query", {}).get("pages", {}).values())
    if not pages or "imageinfo" not in pages[0]:
        raise RuntimeError(f"Commons file not found: {file_title}")
    ii = pages[0]["imageinfo"][0]
    meta = ii.get("extmetadata") or {}
    lic = strip_html((meta.get("LicenseShortName") or {}).get("value", ""))
    lic_url = strip_html((meta.get("LicenseUrl") or {}).get("value", ""))
    if not is_open_license(lic, lic_url):
        raise RuntimeError(f"License rejected for {file_title}: {lic}")
    artist = (
        strip_html((meta.get("Artist") or {}).get("value", "")) or "Wikimedia Commons"
    )
    return {
        "title": pages[0]["title"],
        "download_url": ii.get("thumburl") or ii["url"],
        "source_url": ii.get("descriptionurl")
        or f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(pages[0]['title'].replace(' ', '_'))}",
        "license": lic,
        "author": artist[:120],
    }


def save_fitted_webp(
    raw_bytes: bytes, dest: Path, size: tuple[int, int] = (640, 400)
) -> str:
    """Fit full paleoart illustration into 640x400 warm-paper canvas without cropping head/tail."""
    from PIL import Image, ImageOps

    with Image.open(io.BytesIO(raw_bytes)) as raw_im:
        im = ImageOps.exif_transpose(raw_im)
        bg = Image.new("RGB", size, (255, 255, 255))
        rgba = im.convert("RGBA")
        # Gently trim excessive transparent padding if PNG
        bbox = rgba.getbbox()
        if bbox:
            rgba = rgba.crop(bbox)
        tw, th = size
        iw, ih = rgba.size
        # Fill full width/height if aspect ratio is reasonably close; otherwise fit neatly with 14px margin
        aspect = iw / max(1, ih)
        if 1.25 <= aspect <= 2.15 and raw_im.mode != "RGBA":
            fitted = ImageOps.fit(
                rgba.convert("RGB"),
                size,
                method=Image.Resampling.LANCZOS,
                centering=(0.5, 0.5),
            )
            bg.paste(fitted, (0, 0))
        else:
            max_w, max_h = tw - 24, th - 24
            scale = min(max_w / max(1, iw), max_h / max(1, ih))
            nw, nh = max(1, int(iw * scale)), max(1, int(ih * scale))
            resized = rgba.resize((nw, nh), Image.Resampling.LANCZOS)
            ox, oy = (tw - nw) // 2, (th - nh) // 2
            bg.paste(resized, (ox, oy), resized)

        dest.parent.mkdir(parents=True, exist_ok=True)
        bg.save(dest, format="WEBP", quality=84, method=6)
    return hashlib.sha256(dest.read_bytes()).hexdigest()[:16]


def check_manifest() -> int:
    if not MANIFEST_PATH.exists():
        print("FAIL: data/restoration_manifest.json missing")
        return 1
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    errors: list[str] = []
    for slug in CURATED_RESTORATIONS:
        rec = manifest.get(slug)
        if not rec:
            errors.append(f"missing restoration manifest entry for {slug}")
            continue
        fp = ROOT / "book" / rec["file"]
        if not fp.exists() or fp.stat().st_size < 3000:
            errors.append(f"missing or tiny restoration WebP: {fp}")
            continue
        sha = hashlib.sha256(fp.read_bytes()).hexdigest()[:16]
        if sha != rec.get("sha256_16"):
            errors.append(f"sha mismatch for {slug}")
        if not is_open_license(rec.get("license", "")):
            errors.append(f"disallowed license for {slug}: {rec.get('license')}")

    if errors:
        for e in errors:
            print(f"FAIL: {e}")
        return 1
    total_kb = (
        sum(
            (ROOT / "book" / manifest[s]["file"]).stat().st_size
            for s in CURATED_RESTORATIONS
        )
        / 1024
    )
    print(
        f"OK: {len(CURATED_RESTORATIONS)}/{len(CURATED_RESTORATIONS)} open-licensed paleoart restoration WebPs verified ({total_kb:.0f} KB total)."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    if args.check:
        return check_manifest()

    manifest = (
        json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        if MANIFEST_PATH.exists()
        else {}
    )
    REST_DIR.mkdir(parents=True, exist_ok=True)

    for slug, (file_title, caption) in CURATED_RESTORATIONS.items():
        dest = REST_DIR / f"{slug}.webp"
        if not args.force and slug in manifest and dest.exists():
            continue
        print(f"Fetching restoration: {slug} <- {file_title}")
        info = query_commons_file(file_title)
        raw = fetch_bytes(info["download_url"])
        sha = save_fitted_webp(raw, dest)
        manifest[slug] = {
            "file": f"assets/restorations/{slug}.webp",
            "caption": caption,
            "commons_title": info["title"],
            "author": info["author"],
            "license": info["license"],
            "source_url": info["source_url"],
            "sha256_16": sha,
            "bytes": dest.stat().st_size,
        }
        time.sleep(0.4)

    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return check_manifest()


if __name__ == "__main__":
    raise SystemExit(main())
