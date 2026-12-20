# 想想的 3–6 岁自然万物大百科

> 献给**想想妈妈**和**想想**的 3–6 岁实拍 + 手绘双轨自然大百科：收录 **195 个动物、植物、菌类、天气、星空、身体与机械词条**、**24 对高频易混好朋友** 与 **6 大实地寻宝场景**，配齐 **195 张本地开放许可高清实拍 WebP 照片** + **19 幅暖纸手绘科普 SVG 图解**，以及可添加到手机 / iPad 主屏幕离线翻阅并支持 A4 无屏打印的 **想想的自然博物馆 PWA 游乐场**。

- **在线电子书（推荐收藏在手机 / iPad 随时翻阅）**：<https://zyaochen.github.io/xiangxiang-encyclopedia/>
- **想想的自然博物馆（按场景逛 · 和想想比身高 · 24 对易混翻翻卡 · 语音朗读 · 探险家护照 · A4 寻宝打印）**：<https://zyaochen.github.io/xiangxiang-encyclopedia/playground/>
- **从总览开始翻阅**：[`book/README.md`](book/README.md) ｜ **结构化书库数据**：[`data/README.md`](data/README.md) ｜ **照片署名清单**：[`CREDITS.md`](CREDITS.md)
- **姐妹馆（3–6 岁三年陪伴手账）**：[想想的 3–6 岁成长手账](https://zyaochen.github.io/xiangxiang-3to6/)

![想想的 3–6 岁自然万物大百科六大主题全景图](book/assets/svg/00-overview-map.svg)

## 这套大百科里有什么

1. **六大主题卷 + 指南与寻宝（`WOND-01` ~ `18`，共 195 个精选词条）**：
   - 卷零 `WOND-01~02` 共读指南与自然安全红线：3/4/5–6 岁分龄共读节奏 + 18 项高危安全红线速查（毒植物、野蘑菇、野生动物、太阳/雷雨/地震、电梯与马路）
   - 卷一 `WOND-03~08` 动物王国（80 种）：陆地哺乳动物 24、飞鸟与企鹅 14、海洋大冒险 14、爬行与两栖 10、昆虫与小虫子 10、恐龙与古生物 8
   - 卷二 `WOND-09~12` 植物与菌类花园（50 种）：小区大树与常见花 16、菜市场根茎叶花果 18、奇异植物与粮食 8、蘑菇苔藓与蕨类 8
   - 卷三 `WOND-13` 天气、四季与地球（20 词）：彩虹、雪花、露水、雷电、四季、火山、地震、潮汐、钟乳石溶洞与土壤下的秘密
   - 卷四 `WOND-14` 星空与宇宙（15 词）：太阳、月亮月相、八大行星、流星彗星、北斗七星、中国空间站与宇航员
   - 卷五 `WOND-15` 人体小工厂（15 词）：护眼、20 颗乳牙、舌头味蕾、心跳呼吸、胃与便便之旅、大脑做梦、指纹与睡觉长高
   - 卷六 `WOND-16` 身边的交通与机械（15 词）：119/120/110 应急车、挖掘机、塔吊、复兴号高铁、地铁、客机、潜艇、电梯与风力发电机
   - 卷七 `WOND-17~18` 对比、寻宝与无屏打印：24 对易混好朋友（猎豹 vs 花豹、海豹 vs 海狮、土豆 vs 红薯等）+ 6 大实地场景 3×3 寻宝 Bingo 卡
2. **双轨视觉设计（真实照片 + 手绘科普图解）**：
   - 全部 195 张实拍照片来自 Wikimedia Commons 开放许可（CC0 / Public Domain / CC BY / CC BY-SA 等），本地裁切压缩为 480×360 WebP（总大小约 5.8 MB，无外链裂图），逐张来源与署名见 [`CREDITS.md`](CREDITS.md)。
   - 19 幅原创暖纸手绘科普 SVG 图解（比身高尺、菜场根茎叶解剖、蝴蝶变态环、八大行星队列、自然安全盾牌等）全部由零依赖 Python 引擎确定性生成并通过文本防重叠校验。
3. **可离线收藏到手机主屏幕的「想想的自然博物馆」**：
   - 支持按 **动物园 / 小区公园 / 菜市场 / 海洋馆 / 恐龙馆 / 天空夜晚** 一键筛选；
   - 支持输入想想当前身高实时同框对比；
   - 支持离线中文语音朗读与 3 选 1 图文猜谜；
   - 探险家护照支持盖章、记童言，以及把**想想自己拍的动物园/公园照片**贴进对应词条（纯本机浏览器 `localStorage` 与 `IndexedDB` 保存，绝不上传）；
   - 内置 A4 无屏打印中心，一键打印 3×3 实地寻宝 Bingo 卡与 9 宫格科普闪卡。

## 使用边界与隐私说明

- 本书用于家庭自然启蒙与亲子共读，不替代儿保、医疗急救或专业毒理鉴定；遇到野外不认识的蘑菇、植物或野生动物，一律以「只看、不摸、不采、不吃」为底线。
- 想想的身高、探险护照印章、童言笔记与自拍纪念照片全部只存在自家本机浏览器里，支持导出 JSON 备份，不联网收集任何个人数据。

## 本地预览与校验

```bash
python3 tools/build_figures.py --check
python3 tools/fetch_media.py --check
python3 tools/sync_data.py --check
python3 tools/check_book.py --all
python3 -m unittest discover -s tools
python3 -m unittest discover -s docs-site
node --check playground/data.js && node --check playground/app.js && node --check playground/sw.js

pip install -r docs-site/requirements.txt
mkdocs serve
```

## 许可协议

代码、文本与原创 SVG 图解采用 MIT License（见 [`LICENSE`](LICENSE)）；实拍照片沿用各自 Wikimedia Commons 开放许可协议，完整署名见 [`CREDITS.md`](CREDITS.md)。
