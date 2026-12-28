## Why
<!-- 简述为什么做这次改动，如有对应 Issue 请写 Closes zyaochen/xiangxiang#xxx 或 Closes #xxx -->

## What
<!-- 列出主要改动的数据条目、脚本或页面变化 -->

## How tested
<!-- 列出本地通过的检查命令（见 CONTRIBUTING.md）与浏览器实测结果 -->
- [ ] `ruff check tools docs-site && ruff format --check tools docs-site`
- [ ] `python3 -m unittest discover -s tools && python3 -m unittest discover -s docs-site`
- [ ] `node --check` 校验修改到的 `playground/*.js`
- [ ] `python3 tools/build_figures.py --check && python3 tools/sync_data.py --check && python3 tools/check_book.py --all`
- [ ] 对应 `fetch_*.py --check`（如本仓含图片/音频校验）与 `mkdocs build --strict`
- [ ] 已在浏览器实机预览（涉及画面/插画/名画/排版改动请附 Before/After 截图）

## Risk & Rollback
<!-- 说明影响范围（如是否涉及离线缓存刷新）与回滚方式 -->

## Checklist
- [ ] 通过修改 `data/*.json` / `tools/` 并运行生成脚本同步产物，未直接手改 `book/*.md` 或 `playground/data.js`
- [ ] 内容符合 3–6 岁儿童视角（画面明亮清晰、无吓人/成人向/焦虑文案）
- [ ] 新增或替换的外部图片/音频均为原创、CC0、Public Domain 或兼容开放许可，并已更新 `data/media_manifest.json` 与 `CREDITS.md`
- [ ] 无广告、无第三方统计脚本、无本机路径或私密链接泄露
- [ ] 若更新了静态缓存资源，已同步递增 `playground/sw.js` 缓存版本
