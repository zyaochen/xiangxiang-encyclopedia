#!/usr/bin/env python3
"""SSOT synchronization script for 想想的 3–6 岁自然万物大百科.

Generates all 19 MkDocs Markdown book chapters (book/README.md + book/01..18.md) and
playground/data.js deterministically from data/*.json.

Usage:
  python3 tools/sync_data.py
  python3 tools/sync_data.py --check
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
BOOK_DIR = ROOT / "book"
PLAYGROUND_DATA_JS = ROOT / "playground" / "data.js"
PLAYGROUND_DATA_LITE_JS = ROOT / "playground" / "data-lite.js"
PLAYGROUND_CHUNKS_DIR = ROOT / "playground" / "chunks"
DETAIL_ONLY_KEYS = frozenset(
    {
        "age4",
        "age5",
        "lookalike_hint",
        "where_to_find",
        "safety",
        "cross_links",
        "credit",
        "source_url",
        "audio_credit",
        "restoration_credit",
        "restoration_url",
        "wiki_title",
        "commons_fallback",
    }
)

SCENE_LABELS = {
    "zoo": "🦁 动物园",
    "park": "🌳 小区公园",
    "market": "🥦 菜市场",
    "aquarium": "🐋 海洋馆",
    "dino": "🦕 恐龙与博物馆",
    "home": "🏠 家里身边",
    "sky": "🌙 抬头看天空",
}

CHAPTER_META = {
    "03-animals-mammals.md": (
        "WOND-03",
        "动物王国",
        "陆地哺乳动物（30 种）",
        "03-mammals-size-ruler.svg",
        "从黑眼圈大熊猫、高原雪豹、红毛小熊猫到 5 米高的长颈鹿，再到唯一真正会飞的哺乳动物蝙蝠——先用「想想身高尺」感受它们有多大，再挑一只模仿叫声和走路动作吧！",
    ),
    "04-animals-birds.md": (
        "WOND-04",
        "动物王国",
        "飞鸟与企鹅（19 种）",
        "04-birds-beaks-wings.svg",
        "有的鸟飞得像直升机（蜂鸟），有的鸟把翅膀变成船桨潜入南极冰海（帝企鹅），小区池塘边还有优雅的白鹭、爱报喜的喜鹊和东方宝石朱鹮！",
    ),
    "05-animals-ocean.md": (
        "WOND-05",
        "动物王国",
        "海洋与江河大冒险（18 种）",
        "05-ocean-zones.svg",
        "蓝色大海与奔腾长江里，藏着地球最大动物蓝鲸、微笑天使长江江豚、活化石中华鲟、有 3 颗心脏的章鱼，还有由爸爸挺着育儿袋生宝宝的海马！",
    ),
    "06-animals-reptiles-amphibians.md": (
        "WOND-06",
        "动物王国",
        "爬行与两栖（13 种）",
        "06-reptile-vs-amphibian.svg",
        "穿干燥鳞甲衣的是爬行动物，穿湿润滑溜衣的是两栖动物。本卷带想想安全认识扬子鳄、中华草龟、蓝舌石龙子、变色龙、树蛙与大鲵，也把野外遇蛇与蟾蜍的安全红线刻进心里。",
    ),
    "07-animals-insects.md": (
        "WOND-07",
        "动物王国",
        "昆虫与泥土小邻居（17 种）",
        "07-butterfly-lifecycle.svg",
        "蹲在小区花坛边就能看到的大自然剧场：看菜粉蝶与蚕宝宝完全变态、听夏夜蝉鸣蟋蟀唱、数清昆虫 6 条腿与蜘蛛 8 条腿、蜗牛软体、蚯蚓环节的差别！",
    ),
    "08-animals-dinosaurs.md": (
        "WOND-08",
        "动物王国",
        "恐龙与古生物（8 种）",
        "08-dinosaur-scale-and-ptero.svg",
        "每个 3–6 岁孩子几乎都会爱上恐龙！全卷 8 位远古大明星都配齐了「博物馆化石实拍 + 暖纸手绘彩色科学复原图」，还能记住迅猛龙长羽毛、无齿翼龙不是恐龙。",
    ),
    "09-plants-trees-flowers.md": (
        "WOND-09",
        "植物与菌类花园",
        "小区大树与四季常见花（26 种）",
        "09-tree-leaf-shapes.svg",
        "一年四季下楼散步就能遇见的绿色邻居：春赏玉兰樱花油菜花，夏闻荷花栀子花，秋捡金黄银杏与红枫叶，冬看梅花与水仙（同时牢记夹竹桃、水仙与紫藤豆荚有毒只看不碰）。",
    ),
    "10-plants-veggies-fruits.md": (
        "WOND-10",
        "植物与菌类花园",
        "菜市场根茎叶花果（28 种）",
        "10-market-plant-parts.svg",
        "菜市场是最好的免费植物学课堂！逛一圈就能亲手摸到植物的根（胡萝卜/白萝卜）、地下茎（土豆/莲藕）、鳞叶（洋葱）、叶（菠菜）、花蕾（西兰花）、果实与种子！",
    ),
    "11-plants-weird-and-crops.md": (
        "WOND-11",
        "植物与菌类花园",
        "奇异植物与粮食（8 种）",
        "11-weird-plants-crops.svg",
        "植物也会「捉虫吃」「在沙漠存一肚子水」「在水田和旱地喂饱人类」！一起来认识猪笼草、捕蝇草、猴面包树、红树林，以及天天上餐桌的水稻和小麦。",
    ),
    "12-plants-fungi-moss.md": (
        "WOND-12",
        "植物与菌类花园",
        "蘑菇、苔藓与蕨类（8 种）",
        "12-fungi-not-plants.svg",
        "蘑菇属于真菌界，不是植物；苔藓和蕨类不开花不结果，靠孢子繁殖。本卷最核心的一条家规：野外蘑菇无论颜色鲜艳还是朴素，一律绝不采、绝不吃！",
    ),
    "13-earth-weather-seasons.md": (
        "WOND-13",
        "地球、星空与身边科学",
        "天气、四季与地球（20 词）",
        "13-water-cycle-weather.svg",
        "为什么雨后会有七色彩虹？露水是从天上掉下来的吗？闪电和雷声谁先发生？地震来了怎么保护自己？20 个自然奇观，把抬头低头看见的地球讲透。",
    ),
    "14-space-universe.md": (
        "WOND-14",
        "地球、星空与身边科学",
        "星空与宇宙（15 词）",
        "14-solar-system-parade.svg",
        "从发光发热的太阳、借光变胖瘦的月亮，到太阳系八大行星、流星彗星，再到正在地球上方约 400 公里绕飞的中国空间站与宇航员。",
    ),
    "15-body-little-factory.md": (
        "WOND-15",
        "地球、星空与身边科学",
        "身体小工厂（15 词）",
        "15-body-little-factory.svg",
        "每天陪想想跑跳、看世界、吃香喷喷饭菜的身体里，藏着一座 24 小时开工的奇迹工厂。读懂眼睛、20 颗乳牙、心跳、便便之旅和睡眠长高，好习惯自然水到渠成。",
    ),
    "16-machines-transport.md": (
        "WOND-16",
        "地球、星空与身边科学",
        "交通与机械（15 词）",
        "16-machines-helpers.svg",
        "消防车、挖掘机、复兴号高铁、大客机、潜艇与风力发电机——把孩子对酷炫大机械的热爱，顺理成章转化为结构观察力与日常出行安全习惯。",
    ),
}


def load_data():
    entries = json.loads((DATA_DIR / "entries.json").read_text(encoding="utf-8"))
    lookalikes = json.loads((DATA_DIR / "lookalikes.json").read_text(encoding="utf-8"))
    scenes = json.loads((DATA_DIR / "scenes.json").read_text(encoding="utf-8"))
    manifest = json.loads(
        (DATA_DIR / "media_manifest.json").read_text(encoding="utf-8")
    )
    audio_path = DATA_DIR / "audio_manifest.json"
    audio_manifest = (
        json.loads(audio_path.read_text(encoding="utf-8"))
        if audio_path.exists()
        else {}
    )
    cross_path = DATA_DIR / "cross_links.json"
    cross_links = (
        json.loads(cross_path.read_text(encoding="utf-8"))
        if cross_path.exists()
        else {}
    )
    eco_path = DATA_DIR / "ecosystems.json"
    ecosystems = (
        json.loads(eco_path.read_text(encoding="utf-8")) if eco_path.exists() else []
    )
    rest_path = DATA_DIR / "restoration_manifest.json"
    rest_manifest = (
        json.loads(rest_path.read_text(encoding="utf-8")) if rest_path.exists() else {}
    )
    return (
        entries,
        lookalikes,
        scenes,
        manifest,
        audio_manifest,
        cross_links,
        ecosystems,
        rest_manifest,
    )


SEASON_CN = {
    "spring": "🌸春",
    "summer": "☀️夏",
    "autumn": "🍂秋",
    "winter": "❄️冬",
}


HIGH_RISK_SAFETY_KEYS = (
    "有毒",
    "剧毒",
    "毒蘑菇",
    "绝不采",
    "绝不吃",
    "绝不直视",
    "坐电梯",
    "窒息",
    "呛噎",
    "毒蛇",
    "胡蜂",
    "水母",
)


def render_entry_block(
    e: dict,
    rec: dict,
    audio_rec: dict | None,
    cross: dict | None,
    rest_rec: dict | None = None,
) -> str:
    scene_tags = " · ".join(SCENE_LABELS.get(s, s) for s in e["scenes"])
    trait_tags = " / ".join(e["traits"])
    season_tags = " ".join(SEASON_CN.get(s, s) for s in e.get("seasons", []))
    q = e["quiz"]
    opts_md = " ｜ ".join(f"{'ABC'[i]}. {opt}" for i, opt in enumerate(q["options"]))
    ans_letter = "ABC"[q["answer"]]
    photo_rel = f"assets/photos/{e['id']}.webp"
    credit = f"实拍图源：{rec['license']} · {rec['author']}"

    rest_md = ""
    if rest_rec:
        rest_md = (
            f"\n![{e['name']}博物馆级彩色科学复原画]({rest_rec['file']})\n"
            f"\n*彩色复原画署名：{rest_rec['license']} · {rest_rec['author']}*\n"
        )

    sound_note = (
        f"（🔊 游乐场收录 {audio_rec['duration_s']} 秒实录真声音）" if audio_rec else ""
    )
    high_risk = any(k in e["safety"] for k in HIGH_RISK_SAFETY_KEYS)
    safety_callout = f"\n> ⚠️ **安全红线**：{e['safety']}\n" if high_risk else ""

    ext_lines = [
        f"- **哇！原来如此**：{e['fact_wow']}",
        "- **放大镜 3 个特征**：",
        *[f"    - {c}" for c in e["clues"]],
        f"- **容易认混的好朋友**：{e['lookalike_hint']}",
        f"- **出门真能找到吗**：{e['where_to_find']}",
    ]
    if not high_risk:
        ext_lines.append(f"- **安全小提醒**：{e['safety']}")
    if cross:
        parts = []
        for v in cross.get("vocab", []):
            parts.append(f"英语 `{v['id']} {v['word']}`（{v['meaning']}）")
        for h in cross.get("hanzi", []):
            parts.append(f"象形字 `{h['id']}「{h['char']}」`（{h['pictograph']}）")
        if parts:
            ext_lines.append(
                f"- **姐妹馆联动**：{' ｜ '.join(parts)} → [成长手账游乐场](https://zyaochen.github.io/xiangxiang-3to6/playground/)"
            )
    ext_lines.append(f"- **标签与署名**：{season_tags} ｜ {trait_tags} ｜ *{credit}*")
    ext_body = "\n".join(f"    {line}" for line in ext_lines)

    return f"""## {e["code"]} · {e["name"]}（{e["pinyin"]}）· {e["en"]}

![{e["name"]}实拍照片（{e["en"]}）]({photo_rel})
{rest_md}
> **体型尺度**：{e["size_label"]} — {e["xiangxiang_compare"]} ｜ **去哪遇见**：{scene_tags}
{safety_callout}
- **3 岁指着看**：{e["age3"]}
- **4 岁为什么**：{e["age4"]}
- **5–6 岁小科学家**：{e["age5"]}
- **声音与模仿**：{e["sound_mimic"]}{sound_note}

??? note "📖 给妈妈的延伸 · 特征、易混与安全"
{ext_body}

??? tip "🎯 亲子小问答：{q["q"]}"
    选项：{opts_md}

    **答案**：**{ans_letter}. {q["options"][q["answer"]]}** — {q["explain"]}
"""


def build_readme(
    entries: list[dict], lookalikes: list[dict], scenes: list[dict]
) -> str:
    by_ch: dict[str, list[dict]] = {}
    for e in entries:
        by_ch.setdefault(e["chapter"], []).append(e)

    rows = [
        "| 编号 | 分卷 | 章节标题 | 词条数 | 一句话看点 |",
        "|---|---|---|---:|---|",
        "| WOND-01 | 共读指南与安全 | [3–6 岁自然大百科共读指南](01-how-to-use-with-kids.md) | 方法论 | 3/4/5–6 岁三层口播法、护眼节奏与亲子提问话术 |",
        "| WOND-02 | 共读指南与安全 | [户外探索自然安全红线手册](02-safety-nature-redlines.md) | 红线清单 | 毒植物、野蘑菇、野生动物、雷雨地震与交通乘梯底线 |",
    ]
    for ch, (code, vol, title, _svg, intro) in CHAPTER_META.items():
        cnt = len(by_ch.get(ch, []))
        short_intro = intro.split("。")[0] + "。"
        rows.append(f"| {code} | {vol} | [{title}]({ch}) | {cnt} 词 | {short_intro} |")
    rows.append(
        f"| WOND-17 | 对比、寻宝与打印 | [容易认混的 {len(lookalikes)} 对好朋友](17-lookalikes-24-pairs.md) | {len(lookalikes)} 对 | 猎豹 vs 花豹、海豹 vs 海狮、土豆 vs 红薯等 1 秒口诀 |"
    )
    rows.append(
        f"| WOND-18 | 对比、寻宝与打印 | [六大实地寻宝任务与 A4 无屏打印指南](18-field-trips-and-print-kit.md) | {len(scenes)} 场景 | 动物园/公园/菜市场 3×3 寻宝 Bingo 与闪卡打印 |"
    )
    table = "\n".join(rows)

    return f"""# WOND-00｜想想的 3–6 岁自然万物大百科

> 献给**想想妈妈**和**想想**的 3–6 岁实拍 + 手绘 + 真实声音自然科普知识库（**电子书给父母查自然科普与安全红线，游乐场给孩子直接听真声音、比身高、玩拼图**）：全书收录 **{len(entries)} 个动植物与自然万物词条**、**{len(lookalikes)} 对高频易混好朋友**、**{len(scenes)} 大实地寻宝场景**与 **6 套生态食物链拼图**，配齐 **{len(entries)} 张本地精选开放许可高清实拍 WebP 照片**、**8 幅博物馆级恐龙彩色科学复原画**、**19 幅水彩暖纸手绘科普 SVG** 与 **60 段真实动物/自然界 MP3 音效**，以及可添加到手机 / iPad 主屏幕并一键离线下载的 **[想想的自然博物馆 PWA 游乐场](playground/)**。

![想想的 3–6 岁自然万物大百科全景图](assets/svg/00-overview-map.svg)

!!! tip "🗺️ 本馆在「幼儿园 3 年学前规划」中的专属担当"
    - **小班数学与英语生活化**：用「📏 比身高」玩小班**比大小/比高矮**，240 个词条全部带标准英文名与发音，配合英语「静默期」逛公园顺口磨耳朵。
    - **语文阅读与表达（小班下→大班）**：把自然实拍变成每天 3 分钟的「小小馆长复述游戏」，同时自然偶遇山、水、日、月、虫、鱼、鸟等象形高频字。
    - **户外运动与安全红线**：搭配每周户外大放电与游泳习惯，在 `WOND-02` 讲透「不玩水、不玩火、不碰野蘑菇毒植物」安全底线。

## 怎么用这套大百科最省心

1. **出门带手机/iPad 逛「[想想的自然博物馆](playground/)」**：出门前在家里 Wi-Fi 点一下顶部「📥 下载离线包（9MB）」，240 张实拍图 + 60 段真声音 + 恐龙复原画全部存进本机，进了地下海洋馆或信号弱的动物园也能秒开！按「当季自然雷达」「动物园 / 公园 / 菜市场」一键逛，亲眼见到就盖章并贴上想想自己拍的照片。
2. **晚上护眼听「睡前熄屏电台」**：选一个主题自动温和慢速连播 3–5 个词条，关掉屏幕放枕边就能安心听科普。
3. **在家无屏玩「[A4 寻宝与纪念墙打印中心](playground/#print)」**：10 秒打出 3×3 寻宝 Bingo 卡、9 宫格实拍闪卡、树叶拓印收集页，或者把想想自己拍的动物园照片排成 A4 拍立得纪念墙贴在卧室墙上！
4. **和姐妹馆打通陪伴**：203 个词条已自动关联姐妹馆 [《想想的 3–6 岁成长手账》](https://zyaochen.github.io/xiangxiang-3to6/) 的英语 600 词与 200 象形汉字；还需要手机拍照转分龄故事时，直接复制 [`ai/`](../ai/README.md) 里的 4 套妈妈自然伴读提示词。

## 全书目录（18 篇 · {len(entries)} 词条 · {len(lookalikes)} 对易混）

{table}

## 科学严谨与隐私承诺

- **图片与音效版权清白**：全部 {len(entries)} 张实拍照片、8 幅古生物科学复原画与 60 段动物/自然音效均取自 Wikimedia Commons 的开放许可（CC0 / Public Domain / CC BY / CC BY-SA 等），经本地裁切压缩后静态打包（总大小约 9 MB，无外链裂图），逐条作者与许可证清单见根目录 [`CREDITS.md`](../CREDITS.md)。
- **零广告零追踪**：所有交互与探险家护照记录（包括想想自己拍的动物园照片）仅保存在家里本机浏览器的 `localStorage` 与 `IndexedDB`，支持随时导出 JSON 留作纪念，绝不上传任何公开仓库。
- **温和科普边界**：本书用于家庭自然启蒙与亲子共读，不替代儿保、医疗急救或专业植物毒理鉴定；所有涉及野生蘑菇、有毒植物、雷雨地震与交通乘梯的词条均标明明确儿童安全红线。
"""


def build_ch01() -> str:
    return """# WOND-01｜共读指南与安全｜3–6 岁自然大百科共读指南

> 最好的幼儿科普，不是把孩子教成「会背拉丁名的小背书机」，而是保护她蹲在花坛边盯一只蚂蚁看五分钟的专注与惊奇。

![3 岁、4 岁、5–6 岁三层口播共读法](assets/svg/01-how-to-read-3to6.svg)

## 一、同一个词条，小班 / 中班 / 大班三个阶段怎么讲

全书 240 个词条都按阶段写好了三段现成口播稿，爸妈完全不用提前做功课：

1. **🌱 小班（3–4 岁 · 指着看 + 比大小）**：重点是建立真实世界画面感与身体模仿，顺手在游乐场「📏 比身高」里练**比大小、比高矮**。看到大象就甩手臂当鼻子，每次只看 1–2 个词条、2 分钟就够。
2. **🌼 中班（4–5 岁 · 神奇为什么 + 复述表达）**：这个阶段孩子进入“十万个为什么”高峰期。词条里准备了生活化类比，读完请孩子用 2 句话复述给爸爸听，自然练出表达力。
3. **🚀 大班（5–6 岁 · 小小科学家 + 分类推理）**：开始建立分类、因果、食物链和证据意识。玩「易混 24 对」和「6 套生态拼图」，带着问题去动物园、公园或菜市场实地验证，记忆力会翻倍。

## 二、每天 5 分钟的护眼零压力节奏

| 场景 | 建议时长 | 怎么玩 |
|---|---:|---|
| 早餐 / 菜市场前 | 1 分钟 | 挑 1 种今天要买的菜（如莲藕或西兰花），猜猜我们吃的是根、茎、叶、花还是果 |
| 下午 2 小时大户外 | 离线无屏 | 带上打印的 A4 寻宝 Bingo 卡或小放大镜，在小区找银杏叶、蚂蚁、麻雀、云朵 |
| 回家复盘 / 盖章 | 3 分钟 | 打开「想想的自然博物馆」，在探险护照里点亮今天见到的物种，拍一张照片贴进去 |
| 睡前抽卡 | 2 分钟 | 点「睡前随机抽 1 张」，关灯前用温和声音念 1 个词条 + 1 道 3 选 1 趣味小问答 |

## 三、四个让孩子越问越聪明的话术模板

- **当孩子问住爸妈时**：「这个问题太棒了，爸爸妈妈也拿不准！我们一起在百科里查一查，或者周末去动物园亲眼数一数吧。」
- **用「想想尺」替代抽象数字**：与其背“高 5 米”，不如问“哇，5 个想想叠罗汉才能摸到它的下巴！”
- **把「对不对」换成「你发现了什么」**：看两张对比图（比如猎豹和花豹）时，先让孩子用手指找出 2 处不同，再念 1 秒辨认口诀。
- **把安全变成探险家的酷规则**：不说“脏死了不许碰”，而是说“自然探险家有一条帅气守则：遇到野蘑菇和小刺猬，只用眼睛拍照，小手背在身后！”

## 四、把大百科和日常启蒙自然串起来

这套大百科在设计之初就和姐妹馆 [《想想的 3–6 岁成长手账》](https://zyaochen.github.io/xiangxiang-3to6/) 的四大启蒙主线打通，爸妈不需要额外买教具：

- **顺便磨耳朵（英语）**：全书 195 个词条都标了标准英文名（Giraffe、Sunflower、Submarine…）。去动物园或逛超市时，指着实物顺口说一句“Look, a giraffe! Its neck is so tall!”，比干背单词卡深刻十倍。
- **顺便练数感（新加坡 CPA 数学）**：用「和想想比身高」尺子玩倍数和比较（“长颈鹿 5 米，相当于几个 1 米高的想想？”），在公园数昆虫 6 条腿和蜘蛛 8 条腿的差值，在菜市场把果蔬按根、茎、叶、花、果、种子分类统计。
- **顺便认汉字（象形字）**：山、水、日、月、木、林、虫、鱼、鸟、雨、雪——这批最经典的象形汉字正好全部藏在本书 195 个自然实拍词条里，看一眼真月亮再看「月」字，孩子秒懂造字逻辑。
- **顺便练表达（睡前小主播）**：每隔一周，请想想挑一张自己最喜欢的实拍卡，反过来当「小馆长」讲给爸爸妈妈听；哪怕只复述出一条冷知识（比如“海马是爸爸生宝宝的！”），都是极佳的逻辑输出与自信心积累。

## 五、给爸妈的三条减压底线

1. **绝不背诵打卡**：195 个词条够陪孩子从 3 岁翻到 6 岁，今天想连续看五遍霸王龙就看五遍，孩子重复就是大脑在扎根。
2. **保护好奇心胜过纠错**：如果孩子把蝙蝠叫“小黑鸟”，先肯定她观察到了“会飞的翅膀”，再温柔补充“它其实长着软毛喝妈妈奶，是会飞的哺乳动物哦”。
3. **屏幕只是钥匙，户外才是教室**：游乐场支持离线缓存与一键 A4 打印，推荐在家查资料、出门带纸卡、回家盖印章贴照片，让大百科真正长在阳光和泥土里。
"""


def build_ch02(entries: list[dict]) -> str:
    # Highlight entries with toxic/sharp/high-risk safety notes
    risk_ids = [
        "fly-agaric",
        "oleander",
        "narcissus",
        "wisteria",
        "ginkgo",
        "wood-ear",
        "potato",
        "peanut",
        "grape",
        "king-cobra",
        "hornet",
        "moon-jellyfish",
        "toad",
        "bat",
        "sun",
        "lightning-thunder",
        "earthquake",
        "elevator",
        "traffic-light",
        "excavator",
        "fire-engine",
    ]
    by_id = {e["id"]: e for e in entries}
    rows = [
        "| 词条 | 所属分类 | 给想想和爸妈的核心安全红线 |",
        "|---|---|---|",
    ]
    for rid in risk_ids:
        e = by_id[rid]
        safe = e["safety"].replace("|", "／")
        rows.append(f"| **{e['name']}**（{e['code']}） | {e['category']} | {safe} |")
    table = "\n".join(rows)

    return f"""# WOND-02｜共读指南与安全｜户外探索自然安全红线手册

> 带 3–6 岁孩子亲近大自然，**好奇心放开到 100 分，安全底线也守牢到 100 分**。本页把全书 195 个词条中所有高风险安全红线单独汇总，方便爸妈出门前 30 秒速查。

![出门探索大自然 · 给想想的四面安全盾牌](assets/svg/02-nature-safety-shields.svg)

## 一、四条让孩子张口就能背的「探险家家规」

1. **嘴巴红线（野果野菇零容忍）**：小区和野外的任何蘑菇、果子、花瓣、银杏白果、夹竹桃枝叶，一律**绝不采摘、绝不放嘴里**；不凭“颜色鲜不鲜艳”或“小虫吃不吃”判断有没有毒。
2. **小手红线（活物保持一臂以上）**：动物园不越栏杆、不私自投喂；野生刺猬、蝙蝠、流浪动物、搁浅水母、蟾蜍、蛇和胡蜂巢一律**只用眼睛看、绝不伸手摸或拍打**。
3. **抬头与天气红线**：任何时候**绝不直视太阳**（肉眼、墨镜、望远镜都不行）；听见雷声立刻进室内，绝不躲孤立大树下；地震牢记**「伏地、遮挡、手抓牢」**，绝不坐电梯。
4. **马路、电梯与厨房红线**：斑马线牵大人手「左—右—左」看车，远离工程车与大车盲区；乘电梯不伸手脚挡门；发芽变绿土豆绝不吃；花生坚果和脆水果坐稳细嚼防呛噎。

## 二、全书 {len(risk_ids)} 项高危词条安全红线速查表

{table}

## 三、外出探险小背包常备清单

- **观察工具**：圆角塑料放大镜、儿童双筒望远镜（叮嘱绝不对准太阳）、打印的 A4 寻宝 Bingo 卡与一支圆头蜡笔。
- **防护与清洁**：防晒帽、温水壶、免洗洗手液与湿巾（接触泥土、树皮、公共护栏后先洗手再吃东西）、创可贴若干。
- **紧急求助演练**：平时用角色扮演让想想记住爸爸妈妈的手机号，以及 **119（火警）、120（急救）、110（报警）** 三个号码的用途，并约定“只在真正有危险时请大人帮忙拨打，绝不恶作剧”。
"""


def build_volume_chapter(
    ch: str,
    ch_entries: list[dict],
    manifest: dict,
    audio_manifest: dict,
    cross_links: dict,
    rest_manifest: dict,
) -> str:
    code, stage, title, svg_name, intro = CHAPTER_META[ch]
    toc_rows = [
        "| 编号 | 词条 | 英文 | 尺度 | 出现场景 |",
        "|---|---|---|---|---|",
    ]
    for e in ch_entries:
        sc = " / ".join(SCENE_LABELS.get(s, s) for s in e["scenes"])
        toc_rows.append(
            f"| {e['code']} | **{e['name']}**（{e['pinyin']}） | {e['en']} | {e['size_label']} | {sc} |"
        )
    toc_md = "\n".join(f"    {row}" for row in toc_rows)

    blocks = "\n\n---\n\n".join(
        render_entry_block(
            e,
            manifest[e["id"]],
            audio_manifest.get(e["id"]),
            cross_links.get(e["id"]),
            rest_manifest.get(e["id"]),
        )
        for e in ch_entries
    )
    return f"""# {code}｜{stage}｜{title}

> {intro}

![{title}手绘科普图解](assets/svg/{svg_name})

??? info "📋 本卷词条速查表（共 {len(ch_entries)} 词，点此展开）"

{toc_md}

---

{blocks}
"""


def build_ch17(lookalikes: list[dict], entries: list[dict]) -> str:
    by_id = {e["id"]: e for e in entries}
    sections: list[str] = []
    for lk in lookalikes:
        left_e = by_id[lk["left_id"]]
        right_e = by_id[lk["right_id"]]
        l_clues = "；".join(lk["left_clues"])
        r_clues = "；".join(lk["right_clues"])
        ans_name = lk["left_name"] if lk["quiz_answer"] == "left" else lk["right_name"]
        sections.append(
            f"""## {lk["id"]} · {lk["title"]}（{lk["category"]}）

> **一秒辨认口诀**：{lk["one_second_trick"]}

| 对比维度 | 左边：{lk["left_name"]}（{left_e["en"]}） | 右边：{lk["right_name"]}（{right_e["en"]}） |
|---|---|---|
| 实拍对照 | ![{lk["left_name"]}](assets/photos/{lk["left_id"]}.webp) | ![{lk["right_name"]}](assets/photos/{lk["right_id"]}.webp) |
| 放大镜特征 | {l_clues} | {r_clues} |
| 尺度 | {left_e["size_label"]} | {right_e["size_label"]} |

- **实地亲子对话**：{lk["kid_dialogue"]}

??? tip "考考想想：{lk["quiz_q"]}"
    **答案**：**{ans_name}** — {lk["quiz_explain"]}
"""
        )

    body = "\n\n---\n\n".join(sections)
    return f"""# WOND-17｜对比、寻宝与打印｜容易认混的 {len(lookalikes)} 对好朋友

> 孩子最擅长通过「对比」记住世界！与其背一长段定义，不如把两张真照片摆在一起，让想想当小侦探找出 3 处不同。

![高频易混好朋友一秒辨认口诀图](assets/svg/17-lookalikes-cheatsheet.svg)

{body}
"""


def build_ch18(scenes: list[dict], entries: list[dict]) -> str:
    sections: list[str] = []
    for sc in scenes:
        matched = [e for e in entries if sc["id"] in e["scenes"]]
        sample_names = "、".join(e["name"] for e in matched[:14])
        if len(matched) > 14:
            sample_names += f" 等共 {len(matched)} 个词条"
        pack = " · ".join(sc["packing_list"])
        b = sc["bingo_items"]
        bingo_tbl = (
            "| 第 1 列 | 第 2 列 | 第 3 列 |\n"
            "|---|---|---|\n"
            f"| □ {b[0]} | □ {b[1]} | □ {b[2]} |\n"
            f"| □ {b[3]} | □ {b[4]} | □ {b[5]} |\n"
            f"| □ {b[6]} | □ {b[7]} | □ {b[8]} |"
        )
        sections.append(
            f"""## {sc["emoji"]} {sc["title"]} — {sc["subtitle"]}

- **本场景可遇见**：{sample_names}
- **分龄玩法**：{sc["age_tip"]}
- **出门小背包**：{pack}
- **爸妈启发金句**：{sc["parent_prompt"]}
- **安全提醒**：{sc["safety_tip"]}

### 3×3 寻宝 Bingo 观察卡（可在游乐场一键 A4 打印）

{bingo_tbl}
"""
        )
    body = "\n\n---\n\n".join(sections)
    return f"""# WOND-18｜对比、寻宝与打印｜六大实地寻宝任务与 A4 无屏打印指南

> 把大百科从屏幕搬进真实世界！每次出门前打开「[想想的自然博物馆 · A4 寻宝打印中心](../playground/#print)」，10 秒打出一张单页 3×3 寻宝 Bingo 卡或 9 宫格实拍闪卡，全程无屏保护视力。

![六大实地寻宝场景与无屏打印闭环](assets/svg/18-field-trip-passport.svg)

{body}
"""


def build_playground_bundles(
    entries: list[dict],
    lookalikes: list[dict],
    scenes: list[dict],
    manifest: dict,
    audio_manifest: dict,
    cross_links: dict,
    ecosystems: list[dict],
    rest_manifest: dict,
) -> tuple[str, str, dict[Path, str]]:
    slim_entries = []
    svg_files = sorted(
        f"../assets/svg/{p.name}"
        for p in (ROOT / "book" / "assets" / "svg").glob("*.svg")
    )
    restoration_files = sorted(f"../{r['file']}" for r in rest_manifest.values())
    vol_to_slug: dict[str, str] = {}
    chunks: dict[str, dict[str, dict]] = {}
    lite_entries = []

    for e in entries:
        rec = manifest[e["id"]]
        arec = audio_manifest.get(e["id"])
        rrec = rest_manifest.get(e["id"])
        vol = e.get("volume", "misc")
        if vol not in vol_to_slug:
            vol_to_slug[vol] = f"vol-{len(vol_to_slug) + 1}.json"
        chunk_file = vol_to_slug[vol]
        full_entry = {
            **e,
            "photo": f"../assets/photos/{e['id']}.webp",
            "credit": f"{rec['license']} · {rec['author']}",
            "source_url": rec["source_url"],
            "audio": f"../assets/audio/{e['id']}.mp3" if arec else None,
            "audio_credit": f"{arec['license']} · {arec['author']}" if arec else None,
            "restoration_img": f"../{rrec['file']}" if rrec else None,
            "restoration_credit": f"{rrec['license']} · {rrec['author']}"
            if rrec
            else None,
            "restoration_url": rrec["source_url"] if rrec else None,
            "cross_links": cross_links.get(e["id"], None),
            "chunk": chunk_file,
        }
        slim_entries.append(full_entry)
        lite_entry = {k: v for k, v in full_entry.items() if k not in DETAIL_ONLY_KEYS}
        detail_entry = {k: v for k, v in full_entry.items() if k in DETAIL_ONLY_KEYS}
        lite_entries.append(lite_entry)
        chunks.setdefault(chunk_file, {})[e["id"]] = detail_entry

    chunk_files = sorted(chunks.keys())
    base_payload = {
        "lookalikes": lookalikes,
        "scenes": scenes,
        "ecosystems": ecosystems,
        "sceneLabels": SCENE_LABELS,
        "svgAssets": svg_files,
        "restorationAssets": restoration_files,
        "audioCount": len(audio_manifest),
        "chunkFiles": [f"./chunks/{f}" for f in chunk_files],
    }
    full_encoded = json.dumps(
        {"entries": slim_entries, **base_payload},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    lite_encoded = json.dumps(
        {"entries": lite_entries, **base_payload},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    header = "// Auto-generated from data/*.json by tools/sync_data.py — DO NOT edit by hand.\n"
    chunk_targets = {
        PLAYGROUND_CHUNKS_DIR / fname: json.dumps(
            payload, ensure_ascii=False, separators=(",", ":")
        )
        + "\n"
        for fname, payload in sorted(chunks.items())
    }
    return (
        f"{header}window.ENCYCLOPEDIA_DATA = {full_encoded};\n",
        f"{header}window.ENCYCLOPEDIA_DATA = {lite_encoded};\n",
        chunk_targets,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify generated book & playground files have zero drift",
    )
    args = parser.parse_args()

    (
        entries,
        lookalikes,
        scenes,
        manifest,
        audio_manifest,
        cross_links,
        ecosystems,
        rest_manifest,
    ) = load_data()
    by_ch: dict[str, list[dict]] = {}
    for e in entries:
        by_ch.setdefault(e["chapter"], []).append(e)

    full_js, lite_js, chunk_targets = build_playground_bundles(
        entries,
        lookalikes,
        scenes,
        manifest,
        audio_manifest,
        cross_links,
        ecosystems,
        rest_manifest,
    )
    targets: dict[Path, str] = {
        BOOK_DIR / "README.md": build_readme(entries, lookalikes, scenes),
        BOOK_DIR / "01-how-to-use-with-kids.md": build_ch01(),
        BOOK_DIR / "02-safety-nature-redlines.md": build_ch02(entries),
        BOOK_DIR / "17-lookalikes-24-pairs.md": build_ch17(lookalikes, entries),
        BOOK_DIR / "18-field-trips-and-print-kit.md": build_ch18(scenes, entries),
        PLAYGROUND_DATA_JS: full_js,
        PLAYGROUND_DATA_LITE_JS: lite_js,
        **chunk_targets,
    }
    for ch in CHAPTER_META:
        targets[BOOK_DIR / ch] = build_volume_chapter(
            ch, by_ch.get(ch, []), manifest, audio_manifest, cross_links, rest_manifest
        )

    drift: list[str] = []
    for path, content in targets.items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                drift.append(str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    if drift:
        for d in drift:
            print(f"DRIFT FAIL: {d} is out of date; run python3 tools/sync_data.py")
        return 1

    print(
        f"OK: synced {len(targets) - 1} book chapters + playground/data.js "
        f"({len(entries)} entries, {len(lookalikes)} lookalikes, {len(scenes)} scenes)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
