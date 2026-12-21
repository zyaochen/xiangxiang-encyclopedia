# 结构化书库真源（`data/`）

本目录是《想想的 3–6 岁自然万物大百科》的唯一数据真源（SSOT）。改动这里的 JSON 后，运行 `python3 tools/sync_data.py` 即可一次性同步更新 `book/*.md` 与 `playground/data.js`。

## 文件清单

| 文件 | 说明 | 条目数 |
|---|---|---:|
| `entries.json` | 动物、植物与菌类、天气与地球、星空与宇宙、人体小工厂、交通与机械 6 大卷词条（含拼音、英文、3/4/5–6 岁三层口播稿、想想比身高尺、四季物候、安全红线与 3 选 1 小问答） | 240 |
| `lookalikes.json` | 高频「容易认混的好朋友」对比卡（1 秒辨认口诀、左右特征对照、亲子对话与小问答） | 24 |
| `scenes.json` | 六大实地探索场景卡（动物园、小区公园、菜市场、海洋馆、恐龙馆、天空夜晚，每卡含 3×3 A4 打印寻宝 Bingo） | 6 |
| `ecosystems.json` | 六套「谁吃谁 & 住在哪」生态食物链/水循环/变态发育/行星/植物器官排序小游戏 | 6 |
| `cross_links.json` | 与姐妹馆 `xiangxiang-3to6` 的 600 英语核心词与 200 象形汉字的自动精准映射表 | 203 |
| `media_manifest.json` | 240 张本地 480×360 WebP 实拍照片的 Wikimedia Commons 来源、开放许可证、作者署名与 SHA-256 校验值 | 240 |
| `audio_manifest.json` | 34 段真实动物与自然界开放许可 MP3 短音效（48 kbps 单声道 ≤5s）的来源、许可与 SHA-256 校验值 | 34 |
| `profile_schema.json` | 「小小探险家护照」本机浏览器数据结构定义（仅存 `localStorage` 与 `IndexedDB`，绝不上传） | 1 |
