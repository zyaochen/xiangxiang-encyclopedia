# 参与共建（自然万物大百科）

本仓库属于**想想的家庭启蒙书架**系列。完整的 7 仓分工、儿童适龄标准、素材版权红线与协作流程，请先阅读主仓共建指南：

👉 **[`zyaochen/xiangxiang/CONTRIBUTING.md`](https://github.com/zyaochen/xiangxiang/blob/main/CONTRIBUTING.md)**

---

## 本仓开发速查

1. **单一数据源（SSOT）**：请修改 `data/*.json` 与 `tools/` 下的脚本，然后运行 `python3 tools/sync_data.py`（改动插画时同时运行 `python3 tools/build_figures.py`）重新生成 `book/*.md`、`playground/data.js` 与 SVG，切勿直接手改生成文件。
2. **素材版权**：新增或替换任何外部图片/音频前，请先确保为原创、CC0、Public Domain 或兼容开放许可，并同步更新 `data/media_manifest.json` 与 `CREDITS.md`。
3. **离线缓存**：更新静态资源后请同步递增 `playground/sw.js` 缓存版本号。
4. **提交 PR 前本地必跑自检**：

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
```

> 不熟悉 Git 的家长或幼师可以直接在主仓提交 [Issue](https://github.com/zyaochen/xiangxiang/issues/new/choose) 或在 [Discussions](https://github.com/zyaochen/xiangxiang/discussions) 留言。
