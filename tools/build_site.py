#!/usr/bin/env python3
"""Build the dual-layer GitHub Pages site:

site/             <- Minimalist interactive play app (from playground/)
site/assets/      <- Media & SVG assets (from book/assets/)
site/notes/       <- Mom quick-reference e-book built by MkDocs from book/
site/playground/  <- Seamless redirect to ../ (preserving ?tab=&q=&id= & #hash)
site/<NN-slug>/   <- Compatibility redirects to ../notes/<NN-slug>/
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOK_DIR = ROOT / "book"
PLAYGROUND_DIR = ROOT / "playground"
SITE_DIR = ROOT / "site"

REDIRECT_HTML = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>正在跳转…</title>
  <script>
    (function () {{
      var target = "{target}";
      location.replace(target + (location.search || "") + (location.hash || ""));
    }})();
  </script>
  <meta http-equiv="refresh" content="0;url={target}">
</head>
<body><p>正在打开 <a href="{target}">页面</a>…</p></body>
</html>
"""


def _write_redirect(dest: Path, target: str) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(REDIRECT_HTML.format(target=target), encoding="utf-8")


def _rewrite_root_paths(site_dir: Path) -> None:
    for path in site_dir.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(site_dir)
        if rel.parts and rel.parts[0] in ("notes", "assets", "playground"):
            continue
        if path.suffix not in (".html", ".js", ".json"):
            continue
        txt = path.read_text(encoding="utf-8")
        new_txt = txt.replace('"../assets/', '"./assets/').replace(
            "'../assets/", "'./assets/"
        )
        if path.name == "index.html":
            new_txt = new_txt.replace('href="../"', 'href="./notes/"')
            new_txt = new_txt.replace('href="../9', 'href="./notes/9')
            boot_tag = (
                '<script>window.XX_ROOT_MODE=true;window.XX_ASSET_BASE="./";</script>'
            )
            if "XX_ROOT_MODE" not in new_txt and "</head>" in new_txt:
                new_txt = new_txt.replace("</head>", f"  {boot_tag}\n</head>", 1)
        if new_txt != txt:
            path.write_text(new_txt, encoding="utf-8")


def build_site(site_dir: Path = SITE_DIR) -> None:
    if site_dir.exists():
        shutil.rmtree(site_dir)
    site_dir.mkdir(parents=True, exist_ok=True)

    # 1. Build MkDocs e-book into site/notes/
    notes_dir = site_dir / "notes"
    env = os.environ.copy()
    env["NO_MKDOCS_2_WARNING"] = "1"
    subprocess.run(
        [sys.executable, "-m", "mkdocs", "build", "--strict", "-d", str(notes_dir)],
        cwd=ROOT,
        env=env,
        check=True,
    )

    # Replace duplicated site/notes/playground/ with redirect to root play app
    notes_pg = notes_dir / "playground"
    if notes_pg.exists():
        shutil.rmtree(notes_pg)
    _write_redirect(notes_pg / "index.html", "../../")

    # 2. Copy playground/ to root site/ and normalize ../assets/ -> ./assets/
    for item in PLAYGROUND_DIR.iterdir():
        dst = site_dir / item.name
        if item.is_dir():
            shutil.copytree(item, dst)
        else:
            shutil.copy2(item, dst)
    _rewrite_root_paths(site_dir)

    # 3. Copy book/assets/ to site/assets/ so ./assets/... works cleanly at root /
    src_assets = BOOK_DIR / "assets"
    if src_assets.is_dir():
        shutil.copytree(src_assets, site_dir / "assets", dirs_exist_ok=True)

    # 4. Compatibility redirect from legacy /playground/ -> ../
    _write_redirect(site_dir / "playground" / "index.html", "../")

    # 5. Compatibility redirects from legacy /NN-slug/ -> ../notes/NN-slug/
    n_redir = 1
    for md in sorted(BOOK_DIR.glob("[0-9][0-9]-*.md")):
        slug = md.stem
        _write_redirect(site_dir / slug / "index.html", f"../notes/{slug}/")
        n_redir += 1

    print(f"BUILT {site_dir} (play at /, notes at /notes/, {n_redir} redirects)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site-dir", type=Path, default=SITE_DIR)
    args = parser.parse_args(argv)
    build_site(args.site_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
