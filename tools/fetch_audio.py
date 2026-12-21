#!/usr/bin/env python3
"""Fetch verified CC0/CC-BY/Public-Domain real animal & nature sound clips from Wikimedia Commons.

Each clip is:
  1. Found on Wikimedia Commons (namespace 6, audio filetype) with strict open-license filtering
     (CC0 / Public Domain / CC BY / CC BY-SA / FAL / GFDL).
  2. Trimmed to at most 5.0 seconds and encoded to lightweight 48 kbps mono MP3 via PyAV
     under book/assets/audio/<id>.mp3 (100% compatible with iOS Safari / Android / desktop).
  3. Recorded with author, license, source URL, and SHA-256 in data/audio_manifest.json.

Usage:
  uv run --with av python3 tools/fetch_audio.py
  python3 tools/fetch_audio.py --check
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
AUDIO_DIR = ROOT / "book" / "assets" / "audio"
MANIFEST_PATH = ROOT / "data" / "audio_manifest.json"
ENTRIES_PATH = ROOT / "data" / "entries.json"

USER_AGENT = "XiangxiangEncyclopedia/2.0 (https://github.com/zyaochen/xiangxiang-encyclopedia; family kids book)"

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

NET_ERRORS = (
    urllib.error.URLError,
    TimeoutError,
    OSError,
    json.JSONDecodeError,
    ValueError,
    RuntimeError,
)

# High-value kid-favorite animals & natural/machine sounds with targeted Commons queries
AUDIO_TARGETS: dict[str, list[str]] = {
    "asian-elephant": ["elephant trumpet", "Elephas maximus"],
    "lion": ["lion roar", "Panthera leo roar"],
    "siberian-tiger": ["tiger roar", "Panthera tigris"],
    "gray-wolf": ["wolf howl", "Canis lupus howl"],
    "red-fox": ["Vulpes vulpes", "red fox bark"],
    "chimpanzee": ["chimpanzee", "Pan troglodytes"],
    "domestic-cat": ["cat meow", "cat purr"],
    "hippopotamus": ["hippopotamus", "Hippopotamus amphibius"],
    "emperor-penguin": ["penguin", "Aptenodytes"],
    "owl": ["Bubo bubo", "owl hoot"],
    "woodpecker": ["woodpecker drumming", "Dendrocopos"],
    "barn-swallow": ["Hirundo rustica", "barn swallow"],
    "tree-sparrow": ["Passer montanus", "sparrow chirp"],
    "mute-swan": ["Cygnus olor", "swan"],
    "indian-peafowl": ["Pavo cristatus", "peacock call"],
    "common-cuckoo": ["Cuculus canorus", "cuckoo call"],
    "eurasian-magpie": ["Pica pica", "magpie"],
    "swan-goose": ["Anser cygnoides", "geese honking"],
    "blue-whale": ["blue whale", "Balaenoptera musculus"],
    "bottlenose-dolphin": ["Tursiops truncatus", "dolphin clicks"],
    "orca": ["Orcinus orca", "killer whale"],
    "beluga-whale": ["Delphinapterus leucas", "beluga whale"],
    "tree-frog": ["Hyla arborea", "tree frog"],
    "toad": ["Bufo bufo", "toad"],
    "honey-bee": ["Apis mellifera", "honeybee buzzing"],
    "cicada": ["cicada", "Cicadidae"],
    "cricket": ["Gryllus campestris", "cricket chirp"],
    "rain": ["rain falling", "rain sound"],
    "lightning-thunder": ["thunder", "thunderstorm"],
    "wind": ["wind blowing", "strong wind"],
    "ocean-tides": ["ocean waves", "sea waves"],
    "river-waterfall": ["waterfall", "river stream"],
    "heart-beat": ["heartbeat", "heart beat"],
    "fire-engine": ["fire engine siren", "fire truck siren"],
    "ambulance": ["ambulance siren", "emergency siren"],
    "high-speed-rail": ["train passing", "high speed train"],
    "helicopter": ["helicopter", "helicopter flying"],
    # P0 audio expansion — verified real animal, bird, ocean, body, nature & transport sounds
    "giant-panda": ["Giant panda twittering", "Ailuropoda melanoleuca"],
    "brown-bear": ["Grizzly Bear vocalizations", "Ursus arctos"],
    "cheetah": ["Acinonyx jubatus", "cheetah purr"],
    "sika-deer": ["Cervus nippon", "sika deer"],
    "red-squirrel": ["Grey Squirrel", "Sciurus carolinensis"],
    "bat": ["bat echolocation", "Pipistrellus"],
    "red-crowned-crane": ["Grus grus XC594758", "crane call"],
    "flamingo": ["Phoenicopterus roseus XC", "flamingo"],
    "kingfisher": ["Alcedo atthis XC", "kingfisher call"],
    "parrot": ["Scarlet macaw", "Psittacus erithacus"],
    "homing-pigeon": ["Columba livia XC", "pigeon coo"],
    "hummingbird": ["Calypte anna XC", "hummingbird"],
    "harbor-seal": ["AudioElleSeals", "Phoca vitulina"],
    "chinese-alligator": ["Alligatorhiss", "alligator hiss"],
    "chinese-edible-frog": ["Single Frog Croak", "frog croaking"],
    "volcano": ["Mount St. Helens", "volcano eruption"],
    "nose-sneeze": ["Double sneeze", "sneeze"],
    "stomach-digestion": ["Borborigmos", "stomach growl"],
    "police-car": ["American police siren", "police siren"],
    "airliner": ["Boeing 747", "jet aircraft takeoff"],
    "subway-train": ["Beijing Subway Line 4", "subway train"],
    "container-ship": ["Albatros ship horn", "foghorn"],
    "elevator": ["Elevator door closing", "elevator ride"],
}

MAX_SECONDS = 5.0

CURATED_AUDIO_FILES: dict[str, str] = {
    "lion": "File:Lionroar.wav",
    "siberian-tiger": "File:439280 schots angry-tiger.wav",
    "giant-panda": "File:Giant panda twittering.ogg",
    "hippopotamus": "File:Hippopotamus sound effect.wav",
    "brown-bear": "File:Yellowstone sound library - Grizzly Bear vocalizations - 001.mp3",
    "red-squirrel": "File:Grey Squirrel (Sciurus carolinensis) (W1CDR0001470 BD12).ogg",
    "woodpecker": "File:Great Spotted Woodpecker (Picoides major) (W1CDR0001405 BD15).ogg",
    "tree-sparrow": "File:Passer montanus.ogg",
    "common-cuckoo": "File:Cuculus canorus.ogg",
    "mute-swan": "File:Cygnus olor - Mute Swan XC434964.mp3",
    "red-crowned-crane": "File:Grus grus - Common Crane XC594758.mp3",
    "kingfisher": "File:Alcedo atthis - Common Kingfisher XC476785.mp3",
    "homing-pigeon": "File:Columba livia - Rock Dove XC539061.mp3",
    "parrot": "File:Scarlet macaw 01.wav",
    "blue-whale": "File:Blue Whale NE Pacific.ogg",
    "beluga-whale": "File:Beluga vocalizations.ogg",
    "bottlenose-dolphin": "File:161691 felixblume dolphin-screaming-underwater-in-caribbean-sea-mexico.wav",
    "harbor-seal": "File:AudioElleSeals.oga",
    "honey-bee": "File:Zumbido de abejorro.wav",
    "cicada": "File:Cicadas in Greece.ogg",
    "rain": "File:Heavy rain in Glenshaw, PA.ogg",
    "volcano": "File:Eruption of Mount St. Helens, heard from 140 miles away (filtered and amplified).wav",
    "heart-beat": "File:Heart beats sounds - Glaneur de sons.ogg",
    "nose-sneeze": "File:Double sneeze (man).ogg",
    "stomach-digestion": "File:Borborigmos.wav",
    "fire-engine": "File:Motorsirene - Feuerwehralarm.ogg",
    "high-speed-rail": "File:Train sounds from Iowa - Glaneur de sons.ogg",
    "airliner": "File:Schiphol, landen van een Boeing 747 - SoundCloud - Beeld en Geluid.ogg",
    "container-ship": "File:Cruise ship Albatros ship horn.ogg",
    "elevator": "File:Elevator door closing.ogg",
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


def api_get_json(url: str, retries: int = 3) -> dict:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except NET_ERRORS as exc:
            last_err = exc
            time.sleep(0.7 * (attempt + 1))
    raise RuntimeError(f"API GET failed: {last_err}")


def fetch_bytes(url: str, retries: int = 3) -> bytes:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=25) as resp:
                return resp.read()
        except NET_ERRORS as exc:
            last_err = exc
            time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"Download failed: {last_err}")


def query_audio_info(file_title: str) -> dict | None:
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": file_title,
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "format": "json",
            "redirects": "1",
        }
    )
    data = api_get_json(f"https://commons.wikimedia.org/w/api.php?{params}")
    for page in data.get("query", {}).get("pages", {}).values():
        infos = page.get("imageinfo")
        if not infos:
            continue
        info = infos[0]
        mime = info.get("mime", "")
        size = int(info.get("size", 0) or 0)
        # Skip huge raw multi-minute files (> 12 MB) to keep downloads fast
        if size <= 1000 or size > 12_000_000:
            continue
        if not (mime.startswith("audio/") or mime in ("application/ogg", "video/ogg")):
            continue
        meta = info.get("extmetadata", {})
        lic = clean_html(meta.get("LicenseShortName", {}).get("value", ""))
        terms = clean_html(meta.get("UsageTerms", {}).get("value", ""))
        if not is_open_license(lic, terms):
            continue
        artist = (
            clean_html(meta.get("Artist", {}).get("value", ""))
            or "Wikimedia Commons contributor"
        )
        if len(artist) > 120:
            artist = artist[:117] + "..."
        return {
            "file_title": page.get("title", file_title),
            "download_url": info.get("url"),
            "source_url": info.get("descriptionurl")
            or f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(file_title)}",
            "license": lic or terms,
            "author": artist,
        }
    return None


def search_commons_audio(queries: list[str]) -> dict | None:
    for q in queries:
        params = urllib.parse.urlencode(
            {
                "action": "query",
                "list": "search",
                "srsearch": f"filetype:audio {q}",
                "srnamespace": "6",
                "srlimit": "8",
                "format": "json",
            }
        )
        try:
            data = api_get_json(f"https://commons.wikimedia.org/w/api.php?{params}")
        except NET_ERRORS:
            continue
        for hit in data.get("query", {}).get("search", []):
            title = hit.get("title", "")
            low = title.lower()
            # Avoid spoken Wikipedia pronunciations (De-, En-, Fr-, Zh-, pronunciation)
            if any(
                bad in low
                for bad in (
                    "en-us-",
                    "en-uk-",
                    "en-au-",
                    "en-ca-",
                    "en-gb-",
                    "de-",
                    "fr-",
                    "nl-",
                    "zh-",
                    "ru-",
                    "pl-",
                    "it-",
                    "es-",
                    "sv-",
                    "ja-",
                    "uk-",
                    "cs-",
                    "hu-",
                    "be-",
                    "hy-",
                    "ar-",
                    "pt-",
                    "pronunciation",
                    "pron_",
                    "spoken",
                    "ll-q",
                    "wikipedia",
                )
            ):
                continue
            if not low.endswith((".ogg", ".oga", ".mp3", ".wav", ".flac", ".opus")):
                continue
            try:
                cand = query_audio_info(title)
            except NET_ERRORS:
                cand = None
            if cand:
                return cand
    return None


def transcode_to_short_mp3(raw: bytes, dest: Path) -> float:
    import av

    in_buf = io.BytesIO(raw)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with av.open(in_buf) as in_c:
        in_stream = next((s for s in in_c.streams if s.type == "audio"), None)
        if in_stream is None:
            raise ValueError("No audio stream in file")
        with av.open(str(dest), mode="w", format="mp3") as out_c:
            out_stream = out_c.add_stream("libmp3lame", rate=22050)
            out_stream.layout = "mono"
            out_stream.bit_rate = 48000
            resampler = av.audio.resampler.AudioResampler(
                format="s16p", layout="mono", rate=22050
            )
            written_samples = 0
            max_samples = int(MAX_SECONDS * 22050)
            for frame in in_c.decode(in_stream):
                for rf in resampler.resample(frame):
                    if written_samples >= max_samples:
                        break
                    rf.pts = None
                    for pkt in out_stream.encode(rf):
                        out_c.mux(pkt)
                    written_samples += rf.samples
                if written_samples >= max_samples:
                    break
            for pkt in out_stream.encode(None):
                out_c.mux(pkt)
            return round(min(MAX_SECONDS, written_samples / 22050.0), 2)


def process_one(
    eid: str, queries: list[str], force: bool = False
) -> tuple[str, dict | None, str]:
    dest = AUDIO_DIR / f"{eid}.mp3"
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
            pass

    cand = None
    curated = CURATED_AUDIO_FILES.get(eid)
    if curated:
        try:
            cand = query_audio_info(curated)
        except NET_ERRORS:
            cand = None
    if not cand:
        cand = search_commons_audio(queries)
    if not cand:
        return eid, None, f"NOT FOUND ({queries})"
    try:
        raw = fetch_bytes(cand["download_url"])
        dur = transcode_to_short_mp3(raw, dest)
    except (NET_ERRORS, Exception) as exc:  # noqa: BLE001
        if dest.exists():
            dest.unlink()
        return eid, None, f"TRANSCODE ERR ({exc})"

    if dur < 0.4 or dest.stat().st_size < 1000:
        dest.unlink(missing_ok=True)
        return eid, None, f"TOO SHORT ({dur}s)"

    rec = {
        "id": eid,
        "file": f"book/assets/audio/{eid}.mp3",
        "duration_s": dur,
        "bytes": dest.stat().st_size,
        "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
        "commons_file": cand["file_title"],
        "source_url": cand["source_url"],
        "author": cand["author"],
        "license": cand["license"],
    }
    return eid, rec, f"ok ({dur}s, {rec['bytes'] // 1024}KB)"


def check_audio() -> int:
    if not MANIFEST_PATH.exists():
        print("FAIL: data/audio_manifest.json missing")
        return 1
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    entries = {e["id"] for e in json.loads(ENTRIES_PATH.read_text(encoding="utf-8"))}
    errors: list[str] = []
    for eid, rec in manifest.items():
        if eid not in entries:
            errors.append(f"audio entry not in entries.json: {eid}")
            continue
        p = ROOT / rec["file"]
        if not p.exists():
            errors.append(f"missing audio file: {rec['file']}")
            continue
        if hashlib.sha256(p.read_bytes()).hexdigest() != rec.get("sha256"):
            errors.append(f"sha256 mismatch: {rec['file']}")
        if not is_open_license(rec.get("license", "")):
            errors.append(f"non-open audio license ({rec.get('license')}): {eid}")
    if len(manifest) < 25:
        errors.append(
            f"expected at least 25 verified audio clips, found {len(manifest)}"
        )
    if errors:
        for e in errors[:20]:
            print(f"FAIL: {e}")
        return 1
    total_kb = sum((ROOT / r["file"]).stat().st_size for r in manifest.values()) / 1024
    print(
        f"OK: {len(manifest)} open-licensed MP3 audio clips verified ({total_kb:.0f} KB total)."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    if args.check:
        return check_audio()

    manifest: dict[str, dict] = {}
    if MANIFEST_PATH.exists():
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {
            pool.submit(process_one, eid, qs, args.force): eid
            for eid, qs in AUDIO_TARGETS.items()
        }
        for done, fut in enumerate(as_completed(futs), 1):
            eid, rec, status = fut.result()
            if rec:
                manifest[eid] = rec
            print(f"[{done}/{len(AUDIO_TARGETS)}] {eid}: {status}", flush=True)

    ordered = {k: manifest[k] for k in AUDIO_TARGETS if k in manifest}
    MANIFEST_PATH.write_text(
        json.dumps(ordered, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return check_audio()


if __name__ == "__main__":
    sys.exit(main())
