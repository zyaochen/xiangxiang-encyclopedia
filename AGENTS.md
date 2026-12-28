# AGENTS.md — `xiangxiang-encyclopedia`

Part of the **Xiangxiang** static, zero-ad, offline-first family learning series (3–6y nature encyclopedia: 240 species/entries, 60 real nature sounds, color dinosaur restorations). Full cross-repo guide: `https://github.com/zyaochen/xiangxiang/blob/main/CONTRIBUTING.md`.

## Hard Rules
- **Workflow**: Work on a feature branch (or fork) and open a PR to `main`. Never push directly to `main`, force-push, or self-merge.
- **SSOT pipeline**: Never hand-edit generated `book/*.md`, `playground/data.js`, or generated SVGs. Edit `data/*.json` and `tools/`, then run `python3 tools/sync_data.py` (and `python3 tools/build_figures.py` when changing illustrations).
- **Child-appropriate (ages 3–6)**: Warm, concise, anxiety-free Chinese copy; bright, clear full-bleed visuals; no scary or adult content.
- **Media licensing**: External images/audio must be original, `CC0`, `Public Domain`, or compatible open license (`CC BY` / `CC BY-SA`), stored locally in-repo (no hotlinked CDNs), with `source_url`, `license`, `author`, and `sha256` recorded. Verify every photo, restoration, and nature sound in `data/media_manifest.json` and `CREDITS.md`.
- **Offline cache & privacy**: Bump cache version in `playground/sw.js` when static assets change. Zero analytics, ads, accounts, or local path leaks.
- **Clean commits**: Conventional Commits (English); minimal scoped diffs.

## Required Checks Before Opening a PR
```bash
ruff check tools docs-site && ruff format --check tools docs-site
python3 -m unittest discover -s tools
python3 -m unittest discover -s docs-site
node --check playground/data.js && node --check playground/app.js && node --check playground/sw.js
python3 tools/build_figures.py --check
python3 tools/fetch_media.py --check
python3 tools/fetch_restorations.py --check
python3 tools/fetch_audio.py --check
python3 tools/sync_data.py --check
python3 tools/check_book.py --all
mkdocs build --strict
```

## PR Delivery
- Fill out `.github/pull_request_template.md` completely.
- For visual/UI/media changes, preview in a browser (desktop + tablet/mobile) and attach Before/After screenshots.
- Stop and ask if requirements, age-appropriateness, or media licensing are unclear.
