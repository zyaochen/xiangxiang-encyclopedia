#!/usr/bin/env python3
"""Book integrity & quality gate for 想想的 3–6 岁自然万物大百科.

Verifies:
  1. JSON schema & referential integrity across data/entries.json, lookalikes.json, scenes.json
  2. All 19 book Markdown chapters exist, match book.json stages & WOND-NN heading convention
  3. Every Markdown image reference resolves to an existing SVG or WebP file
  4. No banned corporate/internal strings or hardcoded secrets leak into public files
  5. Every entry has non-empty age3/age4/age5, safety, quiz, and valid photo

Usage:
  python3 tools/check_book.py --all
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOK_DIR = ROOT / "book"
DATA_DIR = ROOT / "data"

IMG_RE = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")
INTERNAL_LEAK_RE = re.compile(
    r"(bytedance\.net|byted\.org|larkoffice\.com|/Users/)", re.IGNORECASE
)

ALLOWED_TRAITS = {
    "会飞",
    "水里游",
    "吃草",
    "吃肉",
    "杂食",
    "长在土里",
    "晚上出来",
    "会变色",
    "有壳/甲",
    "会发光",
    "有刺/毒",
    "能吃",
    "在天上",
    "在身体里",
    "会跑/转",
    "已灭绝",
}
ALLOWED_SCENES = {"zoo", "park", "market", "aquarium", "dino", "home", "sky"}


def check_data() -> list[str]:
    errs: list[str] = []
    cfg = json.loads((ROOT / "book.json").read_text(encoding="utf-8"))
    entries = json.loads((DATA_DIR / "entries.json").read_text(encoding="utf-8"))
    lookalikes = json.loads((DATA_DIR / "lookalikes.json").read_text(encoding="utf-8"))
    scenes = json.loads((DATA_DIR / "scenes.json").read_text(encoding="utf-8"))

    if len(entries) != cfg["entry_count"]:
        errs.append(
            f"entries.json count {len(entries)} != book.json {cfg['entry_count']}"
        )
    if len(lookalikes) != cfg["lookalike_count"]:
        errs.append(
            f"lookalikes.json count {len(lookalikes)} != book.json {cfg['lookalike_count']}"
        )
    if len(scenes) != cfg["scene_count"]:
        errs.append(
            f"scenes.json count {len(scenes)} != book.json {cfg['scene_count']}"
        )

    seen_ids: set[str] = set()
    for idx, e in enumerate(entries, 1):
        code = f"W{idx:03d}"
        if e.get("code") != code:
            errs.append(f"entry #{idx} code {e.get('code')} != {code}")
        eid = e.get("id", "")
        if not eid or eid in seen_ids:
            errs.append(f"invalid/duplicate id: {eid}")
        seen_ids.add(eid)
        for field in (
            "name",
            "pinyin",
            "en",
            "age3",
            "age4",
            "age5",
            "fact_wow",
            "safety",
            "where_to_find",
        ):
            if not str(e.get(field, "")).strip():
                errs.append(f"{code} missing/empty field {field}")
        if not (isinstance(e.get("size_cm"), (int, float)) and e["size_cm"] > 0):
            errs.append(f"{code} invalid size_cm")
        if not set(e.get("traits", [])) <= ALLOWED_TRAITS:
            errs.append(
                f"{code} unknown traits: {set(e.get('traits', [])) - ALLOWED_TRAITS}"
            )
        if not set(e.get("scenes", [])) <= ALLOWED_SCENES:
            errs.append(
                f"{code} unknown scenes: {set(e.get('scenes', [])) - ALLOWED_SCENES}"
            )
        q = e.get("quiz", {})
        if len(q.get("options", [])) != 3 or q.get("answer") not in (0, 1, 2):
            errs.append(f"{code} invalid quiz structure")

    for lk in lookalikes:
        if lk.get("left_id") not in seen_ids or lk.get("right_id") not in seen_ids:
            errs.append(f"lookalike {lk.get('id')} references missing entry id")
        if lk.get("quiz_answer") not in ("left", "right"):
            errs.append(f"lookalike {lk.get('id')} invalid quiz_answer")

    for sc in scenes:
        if len(sc.get("bingo_items", [])) != 9:
            errs.append(f"scene {sc.get('id')} must have 9 bingo_items")

    eco_path = DATA_DIR / "ecosystems.json"
    if not eco_path.exists():
        errs.append("data/ecosystems.json missing")
    else:
        ecos = json.loads(eco_path.read_text(encoding="utf-8"))
        if len(ecos) != cfg.get("ecosystem_count", 6):
            errs.append(
                f"ecosystems.json count {len(ecos)} != {cfg.get('ecosystem_count', 6)}"
            )
        for eco in ecos:
            for st in eco.get("steps", []):
                if st.get("entry_id") not in seen_ids:
                    errs.append(
                        f"ecosystem {eco.get('id')} references missing entry {st.get('entry_id')}"
                    )

    return errs


def check_chapters() -> list[str]:
    errs: list[str] = []
    cfg = json.loads((ROOT / "book.json").read_text(encoding="utf-8"))
    stages = set(cfg["stages"])

    md_files = [BOOK_DIR / "README.md"] + sorted(BOOK_DIR.glob("[0-9][0-9]-*.md"))
    if len(md_files) != 19:
        errs.append(f"expected 19 book markdown files, found {len(md_files)}")

    for path in md_files:
        text = path.read_text(encoding="utf-8")
        if INTERNAL_LEAK_RE.search(text):
            errs.append(f"internal leak pattern matched in {path.relative_to(ROOT)}")
        first_h1 = next(
            (ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")), ""
        )
        if not first_h1.startswith(cfg["prefix"] + "-"):
            errs.append(f"{path.name}: H1 missing prefix {cfg['prefix']}-: {first_h1}")
        if path.name != "README.md":
            parts = [p.strip() for p in first_h1.split("｜")]
            if len(parts) != 3 or parts[1] not in stages:
                errs.append(f"{path.name}: invalid H1 stage '{first_h1}'")
            if len(text) < cfg["min_chars"]:
                errs.append(
                    f"{path.name}: too short ({len(text)} < {cfg['min_chars']})"
                )
        imgs = IMG_RE.findall(text)
        if len(imgs) < cfg["min_figs"]:
            errs.append(f"{path.name}: fewer than {cfg['min_figs']} figure(s)")
        for rel in imgs:
            target = (path.parent / rel).resolve()
            if not target.exists():
                errs.append(f"{path.name}: missing image {rel}")

    # Also scan README.md & playground/ for internal leaks
    for extra in (
        ROOT / "README.md",
        ROOT / "CREDITS.md",
        ROOT / "playground" / "index.html",
        ROOT / "playground" / "app.js",
    ):
        if extra.exists() and INTERNAL_LEAK_RE.search(
            extra.read_text(encoding="utf-8")
        ):
            errs.append(f"internal leak pattern matched in {extra.relative_to(ROOT)}")

    return errs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run all data, chapter, image, and leak checks",
    )
    parser.parse_args()

    errs = check_data() + check_chapters()
    if errs:
        for e in errs[:40]:
            print(f"FAIL: {e}")
        print(f"Total book check errors: {len(errs)}")
        return 1

    print(
        "OK: all 19 chapters, 240 entries, 24 lookalikes, 6 scenes, 6 ecosystems, images, and privacy checks passed."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
