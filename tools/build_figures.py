#!/usr/bin/env python3
"""Hand-drawn warm-paper pure-SVG science infographic engine for 想想的 3–6 岁自然万物大百科.

Zero third-party dependencies — stdlib only, deterministic SHA-256 wobble, warm cream dot-grid
paper (#FCFBF7), light/dark-mode safe, zero <foreignObject>/<script>, and built-in geometric
text-overlap & clipping validation.

Generates 19 storybook science infographics under book/assets/svg/:
  - 00-overview-map.svg              (6 volumes + dual-track museum overview)
  - 01-how-to-read-3to6.svg          (3yo / 4yo / 5-6yo tiered reading ladder)
  - 02-nature-safety-shields.svg     (4 nature safety redline shields)
  - 03-mammals-size-ruler.svg        (Height/length ruler comparing animals with 1m Xiangxiang)
  - 04-birds-beaks-wings.svg         (Bird adaptations: penguin, flamingo, owl, woodpecker, hummingbird)
  - 05-ocean-zones.svg               (Ocean depth zones from sunlit coral to deep blue)
  - 06-reptile-vs-amphibian.svg      (Scale vs moist skin comparison card)
  - 07-butterfly-lifecycle.svg       (4-stage metamorphosis cycle + spider 8-legs vs insect 6-legs)
  - 08-dinosaur-scale-and-ptero.svg  (Dinosaur timeline & Pteranodon != Dinosaur banner)
  - 09-tree-leaf-shapes.svg          (Common park leaves: ginkgo fan, maple palm, willow ribbon, pine needle)
  - 10-market-plant-parts.svg        (Root/Stem/Leaf/Flower/Fruit/Seed market anatomy chart)
  - 11-weird-plants-crops.svg        (Carnivorous plants, water-saving cactus, rice vs wheat)
  - 12-fungi-not-plants.svg          (Fungi kingdom vs plants + wild mushroom redline)
  - 13-water-cycle-weather.svg       (Sun -> evaporation -> cloud -> rain/snow/dew cycle)
  - 14-solar-system-parade.svg       (Sun + 8 planets parade + Moon reflection note)
  - 15-body-little-factory.svg       (Human body little factory stations + 20-20-20 eye care)
  - 16-machines-helpers.svg          (Emergency 119/120/110 + blind spot safety + rail/air/sea)
  - 17-lookalikes-cheatsheet.svg     (Top 6 easily confused pairs 1-second visual tricks)
  - 18-field-trip-passport.svg       (6 real-world field trip scenes + A4 print kit loop)

Usage:
  python3 tools/build_figures.py
  python3 tools/build_figures.py --check
"""

from __future__ import annotations

import argparse
import hashlib
import random
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
SVG_DIR = ROOT / "book" / "assets" / "svg"

PAPER_BG = "#FCFBF7"
PAPER_BORDER = "#DFD8C8"
PAPER_DOT = "#E7E1D3"
SHADOW = "#E4DEC9"
INK = "#2B2D42"
MUTED = "#5C6378"

FONT_HAND = (
    "'HanziPen SC', 'Kaiti SC', 'STKaiti', 'LXGW WenKai', "
    "'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', 'Noto Sans CJK SC', sans-serif"
)
FONT_UI = (
    "'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', "
    "'Noto Sans CJK SC', -apple-system, BlinkMacSystemFont, sans-serif"
)

TONES = {
    "green": {
        "stroke": "#1F6E4A",
        "fill": "#DCFCE7",
        "text": "#14532D",
        "accent": "#22C55E",
    },
    "coral": {
        "stroke": "#C85A32",
        "fill": "#FCEAE3",
        "text": "#7C2D12",
        "accent": "#E07A5F",
    },
    "blue": {
        "stroke": "#2563EB",
        "fill": "#DBEAFE",
        "text": "#1E3A8A",
        "accent": "#60A5FA",
    },
    "amber": {
        "stroke": "#B45309",
        "fill": "#FEF3C7",
        "text": "#78350F",
        "accent": "#F59E0B",
    },
    "purple": {
        "stroke": "#6D28D9",
        "fill": "#EDE9FE",
        "text": "#4C1D95",
        "accent": "#A78BFA",
    },
    "teal": {
        "stroke": "#0F766E",
        "fill": "#CCFBF1",
        "text": "#134E4A",
        "accent": "#2DD4BF",
    },
    "rose": {
        "stroke": "#BE185D",
        "fill": "#FCE7F3",
        "text": "#831843",
        "accent": "#F472B6",
    },
    "red": {
        "stroke": "#DC2626",
        "fill": "#FEE2E2",
        "text": "#991B1B",
        "accent": "#F87171",
    },
}


def _rng(seed: str) -> random.Random:
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def _text_width(text: str, font_size: float) -> float:
    width = 0.0
    for ch in text:
        if unicodedata.east_asian_width(ch) in ("W", "F"):
            width += font_size * 1.0
        elif ch.isupper():
            width += font_size * 0.66
        else:
            width += font_size * 0.56
    return width


def _wrap_cn(text: str, max_px: float, font_size: float) -> list[str]:
    lines: list[str] = []
    cur = ""
    for ch in text:
        if ch == "\n":
            if cur:
                lines.append(cur)
                cur = ""
            continue
        if cur and _text_width(cur + ch, font_size) > max_px:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


class SketchCanvas:
    """Deterministic warm-paper SVG builder with automatic text-bbox tracking."""

    def __init__(
        self,
        fig_id: str,
        width: int = 860,
        height: int = 480,
        title: str = "",
        subtitle: str = "",
    ):
        self.fig_id = fig_id
        self.w = width
        self.h = height
        self.rng = _rng(fig_id)
        self.elems: list[str] = []
        self.text_boxes: list[tuple[float, float, float, float, str]] = []
        self._init_paper(title, subtitle)

    def _wobble_rect_path(
        self, x: float, y: float, w: float, h: float, r: float = 12
    ) -> str:
        j = lambda s=1.1: self.rng.uniform(-s, s)
        r = min(r, w / 2, h / 2)
        return (
            f"M {x + r + j(0.6):.1f},{y + j(0.6):.1f} "
            f"Q {x + w * 0.5:.1f},{y + j(1.0):.1f} {x + w - r + j(0.6):.1f},{y + j(0.6):.1f} "
            f"Q {x + w:.1f},{y:.1f} {x + w + j(0.6):.1f},{y + r:.1f} "
            f"Q {x + w + j(1.0):.1f},{y + h * 0.5:.1f} {x + w + j(0.6):.1f},{y + h - r:.1f} "
            f"Q {x + w:.1f},{y + h:.1f} {x + w - r:.1f},{y + h + j(0.6):.1f} "
            f"Q {x + w * 0.5:.1f},{y + h + j(1.0):.1f} {x + r:.1f},{y + h + j(0.6):.1f} "
            f"Q {x:.1f},{y + h:.1f} {x + j(0.6):.1f},{y + h - r:.1f} "
            f"Q {x + j(1.0):.1f},{y + h * 0.5:.1f} {x + j(0.6):.1f},{y + r:.1f} "
            f"Q {x:.1f},{y:.1f} {x + r + j(0.6):.1f},{y + j(0.6):.1f} Z"
        )

    def _init_paper(self, title: str, subtitle: str) -> None:
        pat_id = f"dots-{hashlib.sha256(self.fig_id.encode()).hexdigest()[:8]}"
        self.elems.append(
            f'<defs><pattern id="{pat_id}" width="22" height="22" patternUnits="userSpaceOnUse">'
            f'<circle cx="11" cy="11" r="1.15" fill="{PAPER_DOT}" /></pattern></defs>'
        )
        self.elems.append(
            f'<rect x="0" y="0" width="{self.w}" height="{self.h}" rx="18" fill="{PAPER_BG}" />'
        )
        self.elems.append(
            f'<rect x="4" y="4" width="{self.w - 8}" height="{self.h - 8}" rx="15" '
            f'fill="url(#{pat_id})" stroke="{PAPER_BORDER}" stroke-width="1.8" />'
        )
        # Decorative masking tape top corners
        self.elems.append(
            '<rect x="28" y="-3" width="66" height="16" rx="3" fill="#FEF3C7" fill-opacity="0.9" '
            'stroke="#E5C98B" stroke-width="1" transform="rotate(-4 61 5)" />'
        )
        self.elems.append(
            f'<rect x="{self.w - 96}" y="-2" width="66" height="16" rx="3" fill="#DCFCE7" fill-opacity="0.88" '
            f'stroke="#86EFAC" stroke-width="1" transform="rotate(3 {self.w - 63} 6)" />'
        )
        if title:
            self.text(
                self.w / 2,
                38,
                title,
                size=22,
                weight="700",
                fill=INK,
                anchor="middle",
                hand=True,
            )
        if subtitle:
            self.text(
                self.w / 2,
                62,
                subtitle,
                size=13,
                weight="500",
                fill=MUTED,
                anchor="middle",
            )
        self.elems.append(
            f'<line x1="36" y1="76" x2="{self.w - 36}" y2="76" stroke="{PAPER_BORDER}" '
            f'stroke-width="1.5" stroke-dasharray="6,5" />'
        )

    def card(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        tone: str = "green",
        r: float = 14,
        dashed: bool = False,
        fill_override: str | None = None,
    ) -> None:
        t = TONES[tone]
        fill = fill_override or "#FFFFFF"
        self.elems.append(
            f'<rect x="{x + 3:.1f}" y="{y + 4:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" '
            f'fill="{SHADOW}" opacity="0.65" />'
        )
        dash = ' stroke-dasharray="6,4"' if dashed else ""
        path = self._wobble_rect_path(x, y, w, h, r)
        self.elems.append(
            f'<path d="{path}" fill="{fill}" stroke="{t["stroke"]}" stroke-width="1.8"{dash} />'
        )

    def pill(
        self,
        cx: float,
        cy: float,
        label: str,
        tone: str = "green",
        size: float = 12,
        pad_x: float = 12,
    ) -> None:
        t = TONES[tone]
        tw = _text_width(label, size)
        pw = max(tw + pad_x * 2, 54)
        ph = size + 10
        x = cx - pw / 2
        y = cy - ph / 2
        self.elems.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="{ph / 2:.1f}" '
            f'fill="{t["fill"]}" stroke="{t["stroke"]}" stroke-width="1.3" />'
        )
        self.text(
            cx,
            cy + size * 0.36,
            label,
            size=size,
            weight="700",
            fill=t["text"],
            anchor="middle",
        )

    def text(
        self,
        x: float,
        y: float,
        content: str,
        size: float = 13,
        weight: str = "500",
        fill: str = INK,
        anchor: str = "start",
        hand: bool = False,
    ) -> None:
        font = FONT_HAND if hand else FONT_UI
        tw = _text_width(content, size)
        if anchor == "middle":
            x0 = x - tw / 2
        elif anchor == "end":
            x0 = x - tw
        else:
            x0 = x
        y0 = y - size * 0.85
        self.text_boxes.append((x0, y0, x0 + tw, y + size * 0.2, content))
        self.elems.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="{escape(font)}" font-size="{size:.1f}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(content)}</text>'
        )

    def wrapped_text(
        self,
        x: float,
        y: float,
        content: str,
        max_w: float,
        size: float = 12.5,
        line_h: float = 19,
        fill: str = INK,
        weight: str = "400",
        anchor: str = "start",
    ) -> float:
        lines = _wrap_cn(content, max_w, size)
        cur_y = y
        for ln in lines:
            self.text(x, cur_y, ln, size=size, weight=weight, fill=fill, anchor=anchor)
            cur_y += line_h
        return cur_y

    def raw(self, svg_fragment: str) -> None:
        self.elems.append(svg_fragment)

    def footer(self, note: str) -> None:
        self.text(
            self.w / 2,
            self.h - 15,
            note,
            size=11.5,
            weight="500",
            fill=MUTED,
            anchor="middle",
        )

    def validate(self) -> list[str]:
        errs: list[str] = []
        # Boundary check
        for x0, y0, x1, y1, txt in self.text_boxes:
            if x0 < 6 or x1 > self.w - 6 or y0 < 4 or y1 > self.h - 4:
                errs.append(
                    f"{self.fig_id}: text out of bounds '{txt}' ({x0:.1f},{y0:.1f},{x1:.1f},{y1:.1f})"
                )
        # Overlap check (ignore tiny touches < 2.5px)
        n = len(self.text_boxes)
        for i in range(n):
            ax0, ay0, ax1, ay1, atxt = self.text_boxes[i]
            for j in range(i + 1, n):
                bx0, by0, bx1, by1, btxt = self.text_boxes[j]
                ox = min(ax1, bx1) - max(ax0, bx0)
                oy = min(ay1, by1) - max(ay0, by0)
                if ox > 3.0 and oy > 3.0:
                    errs.append(
                        f"{self.fig_id}: text overlap '{atxt}' vs '{btxt}' ({ox:.1f}x{oy:.1f})"
                    )
        return errs

    def to_svg(self) -> str:
        body = "\n  ".join(self.elems)
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
            f'width="{self.w}" height="{self.h}" role="img" aria-label="{escape(self.fig_id)}">\n'
            f"  {body}\n"
            f"</svg>\n"
        )
        # Parse check to guarantee valid XML
        ET.fromstring(svg)
        return svg


# ---------- 19 Hand-Drawn Storybook Science Infographics ----------


def fig_00_overview() -> SketchCanvas:
    c = SketchCanvas(
        "00-overview-map",
        860,
        490,
        "想想的 3–6 岁自然万物大百科 · 六大主题全景图",
        "195 个实拍 + 手绘双轨词条 · 24 对易混好朋友 · 6 大实地探险场景",
    )
    vols = [
        ("一 · 动物王国", "80 种", "哺乳 / 飞鸟 / 海洋 / 爬行 / 昆虫 / 恐龙", "coral"),
        (
            "二 · 植物与菌类",
            "50 种",
            "小区树花 / 菜场根茎叶 / 奇异植物 / 菌藓",
            "green",
        ),
        (
            "三 · 天气与地球",
            "20 词",
            "彩虹雷电 / 四季变化 / 火山地震 / 溶洞土壤",
            "blue",
        ),
        (
            "四 · 星空与宇宙",
            "15 词",
            "太阳月亮 / 八大行星 / 流星彗星 / 空间站",
            "purple",
        ),
        (
            "五 · 人体小工厂",
            "15 词",
            "护眼乳牙 / 心跳呼吸 / 消化做梦 / 睡觉长高",
            "rose",
        ),
        (
            "六 · 交通与机械",
            "15 词",
            "119/120/110 / 挖掘机高铁 / 电梯安全红线",
            "amber",
        ),
    ]
    cw, ch = 250, 140
    for idx, (title, badge, desc, tone) in enumerate(vols):
        col = idx % 3
        row = idx // 3
        x = 34 + col * 270
        y = 96 + row * 164
        c.card(x, y, cw, ch, tone=tone, fill_override="#FFFFFF")
        c.pill(x + 196, y + 26, badge, tone=tone, size=11.5, pad_x=10)
        c.text(
            x + 16,
            y + 32,
            title,
            size=15.5,
            weight="700",
            fill=TONES[tone]["text"],
            hand=True,
        )
        c.raw(
            f'<line x1="{x + 14}" y1="{y + 46}" x2="{x + cw - 14}" y2="{y + 46}" '
            f'stroke="{TONES[tone]["fill"]}" stroke-width="2" />'
        )
        c.wrapped_text(
            x + 16, y + 70, desc, max_w=cw - 32, size=12.5, line_h=20, fill=INK
        )
        c.text(
            x + 16, y + 124, "实拍 WebP + 三层分龄口播 + 小问答", size=11, fill=MUTED
        )
    c.card(34, 424, 792, 36, tone="teal", r=12, fill_override="#F0FDFA")
    c.text(
        430,
        447,
        "双轨设计：真实开放许可照片让孩子在动物园/公园一眼认出 + 暖纸手绘科普图解讲透原理，零广告离线可用",
        size=12.5,
        weight="600",
        fill="#134E4A",
        anchor="middle",
    )
    return c


def fig_01_how_to_read() -> SketchCanvas:
    c = SketchCanvas(
        "01-how-to-read-3to6",
        860,
        440,
        "同一个词条，3 岁、4 岁、5–6 岁这样讲最入迷",
        "每张百科卡自带三层爸妈口播稿：不用背百科，跟着孩子年龄点开读就行",
    )
    steps = [
        (
            "3 岁 · 指着看 + 学动作",
            "建立第一印象与拟声动作",
            "示例（长颈鹿）：脖子长长高过屋顶！来，和想想一起伸直手臂踮脚尖摘树叶吧。",
            "每次 1–2 分钟，重在指认和哈哈大笑",
            "amber",
        ),
        (
            "4 岁 · 神奇为什么",
            "用生活类比回答十万个为什么",
            "示例（长颈鹿）：它的舌头是紫黑色的，像涂了天然防晒霜，伸出来舔刺树叶不怕晒伤！",
            "善用「像……一样」搭桥到已知经验",
            "green",
        ),
        (
            "5–6 岁 · 小小科学家",
            "因果规律 + 分类辨别 + 对比观察",
            "示例（长颈鹿）：脖子虽长却和人类一样只有 7 块颈椎，只是每块都拉长了；喝水要劈叉！",
            "鼓励提假设，带去动物园/公园实地验证",
            "blue",
        ),
    ]
    cw, ch = 250, 290
    for i, (head, sub, ex, tip, tone) in enumerate(steps):
        x = 34 + i * 270
        y = 100
        c.card(x, y, cw, ch, tone=tone)
        c.pill(x + cw / 2, y + 26, head, tone=tone, size=12.5, pad_x=14)
        c.text(
            x + cw / 2, y + 60, sub, size=13, weight="700", fill=INK, anchor="middle"
        )
        c.card(
            x + 14,
            y + 76,
            cw - 28,
            146,
            tone=tone,
            r=10,
            dashed=True,
            fill_override=TONES[tone]["fill"],
        )
        c.wrapped_text(
            x + 24,
            y + 102,
            ex,
            max_w=cw - 48,
            size=12.5,
            line_h=21,
            fill=TONES[tone]["text"],
        )
        c.wrapped_text(
            x + 18, y + 248, tip, max_w=cw - 36, size=11.5, line_h=17, fill=MUTED
        )
    c.footer(
        "小贴士：每天 2 小时大户外自然光保护视力，线上翻卡 10 分钟后就带上 A4 寻宝纸卡出门吧！"
    )
    return c


def fig_02_safety_shields() -> SketchCanvas:
    c = SketchCanvas(
        "02-nature-safety-shields",
        860,
        460,
        "出门探索大自然 · 给想想的四面安全盾牌",
        "好奇心 100 分，边界感也要 100 分：记住「眼睛看、手背在身后、先问爸妈」",
    )
    shields = [
        (
            "毒植物与野蘑菇红线",
            "野外蘑菇一律不采不吃！不靠颜色鲜艳与否判断毒性。公园夹竹桃全株剧毒、银杏外皮刺激皮肤且生果仁有毒。",
            "只吃正规菜场煮熟的菇与菜",
            "red",
        ),
        (
            "野生动物与昆虫边界",
            "动物园不越栏杆、不私自投喂；小区遇流浪猫狗、刺猬、蝙蝠不伸手摸；遇胡蜂不拍打、遇蛇冷静慢退。",
            "保持安全距离，用望远镜观察",
            "amber",
        ),
        (
            "天空与天气避险口诀",
            "绝对不用肉眼、墨镜或望远镜直视太阳！打雷立刻进室内，绝不躲孤立大树下；地震牢记「伏地、遮挡、手抓牢」。",
            "恶劣天气立刻听大人安排",
            "blue",
        ),
        (
            "厨房、电梯与马路安全",
            "发芽变绿土豆含龙葵素绝不吃；花生坚果坐稳细嚼防呛噎；电梯关门禁伸手脚；马路斑马线「左—右—左」看车。",
            "牢记 119 / 120 / 110 绝不乱打",
            "purple",
        ),
    ]
    cw, ch = 382, 162
    for i, (title, body, foot, tone) in enumerate(shields):
        col = i % 2
        row = i // 2
        x = 34 + col * 410
        y = 94 + row * 176
        c.card(x, y, cw, ch, tone=tone)
        c.pill(x + 114, y + 24, title, tone=tone, size=12.5, pad_x=12)
        c.wrapped_text(
            x + 18, y + 58, body, max_w=cw - 36, size=12.5, line_h=20, fill=INK
        )
        c.text(
            x + 18,
            y + 144,
            "口诀：" + foot,
            size=12,
            weight="700",
            fill=TONES[tone]["text"],
        )
    c.footer("安全不是吓唬孩子，而是教会孩子怎样更自信、更从容地亲近真实世界")
    return c


def fig_03_mammals_ruler() -> SketchCanvas:
    c = SketchCanvas(
        "03-mammals-size-ruler",
        860,
        460,
        "和 1 米高的想想比一比 · 陆地哺乳动物身高尺",
        "把 100 cm 的想想放进画面里，数字瞬间变成孩子看得懂的画面感",
    )
    items = [
        ("松鼠", 25, "约 25 cm · 像大松果", "amber"),
        ("刺猬", 28, "约 28 cm · 像小拖鞋", "coral"),
        ("想想", 100, "100 cm · 身高基准尺", "rose"),
        ("大熊猫", 150, "站高约 1.5 m · 比想想高半个头", "teal"),
        ("东北虎", 280, "体长约 2.8 m · 像小沙发", "purple"),
        ("亚洲象", 300, "肩高约 3 m · 像一层楼", "blue"),
        ("长颈鹿", 500, "身高约 5 m · 5 个想想叠罗汉", "green"),
    ]
    base_y = 390
    max_h = 260
    c.raw(
        f'<line x1="48" y1="{base_y}" x2="812" y2="{base_y}" stroke="{INK}" stroke-width="2" />'
    )
    # 100cm dashed reference line across chart
    y100 = base_y - (100 / 500) * max_h
    c.raw(
        f'<line x1="48" y1="{y100:.1f}" x2="812" y2="{y100:.1f}" '
        f'stroke="#BE185D" stroke-width="1.5" stroke-dasharray="6,4" />'
    )
    c.text(
        808,
        y100 - 6,
        "想想身高线（100 cm）",
        size=11.5,
        weight="700",
        fill="#BE185D",
        anchor="end",
    )

    bar_w = 72
    for i, (name, cm, note, tone) in enumerate(items):
        x = 68 + i * 106
        bh = max(16.0, (cm / 500.0) * max_h)
        y = base_y - bh
        t = TONES[tone]
        c.raw(
            f'<rect x="{x}" y="{y:.1f}" width="{bar_w}" height="{bh:.1f}" rx="8" '
            f'fill="{t["fill"]}" stroke="{t["stroke"]}" stroke-width="2" />'
        )
        label_val = f"{cm / 100:.1f}m" if cm >= 100 else f"{cm}cm"
        c.text(
            x + bar_w / 2,
            y - 8,
            label_val,
            size=12,
            weight="700",
            fill=t["text"],
            anchor="middle",
        )
        c.text(
            x + bar_w / 2,
            base_y + 20,
            name,
            size=13,
            weight="700",
            fill=INK,
            anchor="middle",
        )
    c.footer("在「想想的自然博物馆」游乐场里，爸妈可以按想想真实身高动态拖动比身高尺！")
    return c


def fig_04_birds_adaptations() -> SketchCanvas:
    c = SketchCanvas(
        "04-birds-beaks-wings",
        860,
        450,
        "鸟类大不同 · 看嘴巴和翅膀就知道它怎么生活",
        "虽然都有羽毛和翅膀，但有的潜水、有的倒飞、有的在树干上敲鼓",
    )
    cards = [
        (
            "帝企鹅 · 翅膀变船桨",
            "不会飞却最会潜水；企鹅爸爸把蛋放在脚背上顶着风雪孵 65 天。",
            "blue",
        ),
        (
            "火烈鸟 · 倒着筛小虾",
            "刚出生毛是灰白色的，吃进大量含类胡萝卜素的藻类和小虾才慢慢变粉红。",
            "rose",
        ),
        (
            "猫头鹰 · 静音夜行衣",
            "羽毛边缘像梳子齿一样消音，夜晚悄无声息扑向田鼠；脖子可转约 270 度。",
            "purple",
        ),
        (
            "啄木鸟 · 自带减震盔",
            "超长舌头从后脑绕过来像安全带护住大脑，每秒敲树十几下也不头晕。",
            "green",
        ),
        (
            "蜂鸟 · 空中直升机",
            "全世界最小的鸟之一，翅膀每秒扇几十次，能悬停空中甚至倒着飞！",
            "amber",
        ),
        (
            "鸵鸟 · 草原长跑王",
            "世界最大鸟类，虽然不会飞但每脚只有两趾，奔跑速度堪比汽车。",
            "coral",
        ),
    ]
    cw, ch = 250, 148
    for i, (head, desc, tone) in enumerate(cards):
        col = i % 3
        row = i // 3
        x = 34 + col * 270
        y = 96 + row * 166
        c.card(x, y, cw, ch, tone=tone)
        c.pill(x + cw / 2, y + 24, head, tone=tone, size=12, pad_x=10)
        c.wrapped_text(
            x + 16, y + 58, desc, max_w=cw - 32, size=12.2, line_h=20, fill=INK
        )
    c.footer(
        "共同特征：鸟类全身长羽毛、有角质喙（没有牙齿）、卵生；蝙蝠长毛喂奶，是哺乳动物不是鸟！"
    )
    return c


def fig_05_ocean_zones() -> SketchCanvas:
    c = SketchCanvas(
        "05-ocean-zones",
        860,
        450,
        "潜入蓝色海洋 · 从阳光珊瑚礁到深海居民",
        "记住一个大秘密：蓝鲸、海豚、虎鲸和海豹都用肺呼吸，它们是海洋哺乳动物而不是鱼！",
    )
    zones = [
        (
            "浅海海滩与礁石（0–20 米）",
            "寄居蟹（借螺壳住）、海星（腕足有吸盘）、小丑鱼（住在海葵里互帮互助）、港海豹与加州海狮",
            "#E0F2FE",
            "blue",
        ),
        (
            "阳光海面层（0–200 米）",
            "蓝鲸（地球现存最大动物）、宽吻海豚（会回声定位）、虎鲸（其实是最大海豚）、绿海龟、蝠鲼、海月水母",
            "#DBEAFE",
            "teal",
        ),
        (
            "开阔中层海域（200–1000 米）",
            "大白鲨（软骨鱼，牙齿一生不断换新）、章鱼（3 颗心脏 + 含铜蓝血 + 瞬间变色伪装大师）",
            "#EDE9FE",
            "purple",
        ),
    ]
    for i, (head, body, bg, tone) in enumerate(zones):
        y = 98 + i * 108
        c.card(36, y, 788, 92, tone=tone, fill_override=bg)
        c.pill(160, y + 26, head, tone=tone, size=12.5, pad_x=12)
        c.wrapped_text(54, y + 58, body, max_w=750, size=12.8, line_h=20, fill=INK)
    c.footer(
        "海边安全红线：搁浅的海月水母哪怕不动了，触手刺细胞仍可能蜇伤皮肤，绝对不要用手捡！"
    )
    return c


def fig_06_reptile_amphibian() -> SketchCanvas:
    c = SketchCanvas(
        "06-reptile-vs-amphibian",
        860,
        430,
        "爬行动物 vs 两栖动物 · 摸皮肤（用眼睛看）秒区分",
        "孩子去动物园最爱问：壁虎和蝾螈长得像，到底差在哪儿？",
    )
    # Left card
    c.card(36, 98, 376, 286, tone="amber")
    c.pill(224, 126, "爬行动物（穿干燥鳞甲衣）", tone="amber", size=13.5, pad_x=14)
    left_lines = [
        "1. 皮肤：干燥有鳞片或硬甲，不怕太阳晒干",
        "2. 呼吸：一生都用肺呼吸空气",
        "3. 生宝宝：多数在陆地上产有韧壳的蛋",
        "4. 代表伙伴：扬子鳄、苏卡达陆龟、变色龙、壁虎、眼镜王蛇、科莫多巨蜥",
    ]
    y = 166
    for ln in left_lines:
        y = c.wrapped_text(54, y, ln, max_w=340, size=12.8, line_h=20, fill=INK) + 8

    # Right card
    c.card(448, 98, 376, 286, tone="green")
    c.pill(636, 126, "两栖动物（穿湿润滑溜衣）", tone="green", size=13.5, pad_x=14)
    right_lines = [
        "1. 皮肤：光溜湿润无鳞片，还能帮着辅助呼吸",
        "2. 呼吸：小时候水里用鳃（蝌蚪），长大用肺+皮肤",
        "3. 生宝宝：把透明果冻般的卵产在水里",
        "4. 代表伙伴：绿树蛙、中华大蟾蜍、大鲵（娃娃鱼）、蝾螈",
    ]
    y = 166
    for ln in right_lines:
        y = c.wrapped_text(466, y, ln, max_w=340, size=12.8, line_h=20, fill=INK) + 8

    c.footer("野外遇蛇立刻安静慢慢后退；蟾蜍与蝾螈皮肤可能分泌刺激性毒液，只看不摸！")
    return c


def fig_07_butterfly_lifecycle() -> SketchCanvas:
    c = SketchCanvas(
        "07-butterfly-lifecycle",
        860,
        450,
        "小虫子的魔法变身 · 蝴蝶完全变态四步环",
        "顺便帮想想记住：昆虫 6 条腿（蜜蜂/蚂蚁/瓢虫），蜘蛛 8 条腿不是昆虫！",
    )
    stages = [
        ("① 卵（小珍珠）", "菜粉蝶把小米粒大小的卵产在菜叶背面", "amber"),
        ("② 幼虫（毛毛虫）", "大口啃嫩叶，边吃边蜕皮慢慢长大", "green"),
        ("③ 蛹（魔法睡袋）", "挂在枝叶上安静休眠，身体在里面重组", "purple"),
        ("④ 成虫（蝴蝶）", "破蛹而出晒干翅膀，吸花蜜、帮花传粉", "rose"),
    ]
    cw, ch = 180, 178
    for i, (title, desc, tone) in enumerate(stages):
        x = 34 + i * 204
        y = 104
        c.card(x, y, cw, ch, tone=tone)
        c.pill(x + cw / 2, y + 26, title, tone=tone, size=12.5, pad_x=10)
        c.wrapped_text(
            x + 14, y + 66, desc, max_w=cw - 28, size=12.5, line_h=21, fill=INK
        )
        if i < 3:
            ax = x + cw + 4
            c.raw(
                f'<line x1="{ax}" y1="192" x2="{ax + 16}" y2="192" stroke="{INK}" stroke-width="2.2" />'
                f'<polygon points="{ax + 16},186 {ax + 23},192 {ax + 16},198" fill="{INK}" />'
            )

    c.card(34, 314, 792, 92, tone="blue", fill_override="#F8FAFC")
    c.pill(160, 338, "数腿识昆虫小秘诀", tone="blue", size=12.5, pad_x=12)
    c.wrapped_text(
        52,
        368,
        "昆虫（蜜蜂、瓢虫、蚂蚁、螳螂、蜻蜓、萤火虫、独角仙）：身体分头、胸、腹 3 段，长 6 条腿、1 对触角。  |  园蛛：身体分 2 段，长 8 条腿、无触角，属于蛛形纲不是昆虫！",
        max_w=756,
        size=12.5,
        line_h=20,
        fill=INK,
    )
    c.footer(
        "安全红线：蜜蜂刺有倒钩通常只蜇一次，胡蜂刺光滑可反复蜇人——绝不捅蜂巢、不挥手拍打！"
    )
    return c


def fig_08_dinosaur_scale() -> SketchCanvas:
    c = SketchCanvas(
        "08-dinosaur-scale-and-ptero",
        860,
        450,
        "恐龙时代明星榜 · 谁最高？谁有甲？谁不是恐龙？",
        "恐龙曾统治陆地一亿多年；鸟类其实就是活到今天的恐龙后代！",
    )
    dinos = [
        ("腕龙 · 长颈高塔", "体长约 22 米，吃树冠嫩叶", "green"),
        ("霸王龙 · 巨口猎手", "体长约 12 米，咬合力极强", "red"),
        ("三角龙 · 三角盾牌", "头盾+三根角防卫，吃草", "amber"),
        ("剑龙 · 背板尾刺", "背上骨板散热炫耀，尾有 4 刺", "blue"),
        ("甲龙 · 坦克尾锤", "全身硬骨甲+尾巴大骨锤", "teal"),
        ("副栉龙 · 头上小号", "中空头冠能像喇叭一样共鸣", "purple"),
        ("迅猛龙 · 羽毛快跑", "真实仅火鸡大小且长满羽毛！", "coral"),
        ("无齿翼龙 · 注意！", "会飞的爬行动物，不是恐龙！", "rose"),
    ]
    cw, ch = 186, 134
    for i, (head, desc, tone) in enumerate(dinos):
        col = i % 4
        row = i // 4
        x = 34 + col * 202
        y = 98 + row * 156
        c.card(x, y, cw, ch, tone=tone, dashed=(i == 7))
        c.pill(x + cw / 2, y + 24, head, tone=tone, size=11.5, pad_x=8)
        c.wrapped_text(
            x + 14, y + 60, desc, max_w=cw - 28, size=12.2, line_h=20, fill=INK
        )
    c.footer(
        "在自然博物馆看化石时，记得帮想想找找：迅猛龙手臂骨上的「羽茎瘤」证明它长羽毛哦！"
    )
    return c


def fig_09_tree_leaves() -> SketchCanvas:
    c = SketchCanvas(
        "09-tree-leaf-shapes",
        860,
        440,
        "小区公园捡落叶 · 四片最容易认的树叶名片",
        "只捡掉在地上的落叶做拓印书签，不采摘树枝；夹竹桃全株剧毒只看不碰！",
    )
    leaves = [
        (
            "银杏 · 小扇子",
            "秋天变金黄，叶脉平行像折扇；地球活化石，注意落果外皮刺激皮肤勿徒手剥。",
            "amber",
        ),
        (
            "枫树 · 小手掌",
            "叶片 3–7 裂像张开的小手掌，深秋花青素让叶子红彤彤；翅果会像直升机旋转下落。",
            "coral",
        ),
        (
            "垂柳 · 细眉毛",
            "细长披针形垂在风里，春天飘白色柳絮帮种子乘风去远方安家。",
            "green",
        ),
        (
            "松树 · 绿绣花针",
            "针状叶裹着蜡质减少水分蒸发，四季常青，木质松果里藏着小松子。",
            "teal",
        ),
    ]
    cw, ch = 382, 148
    for i, (head, desc, tone) in enumerate(leaves):
        col = i % 2
        row = i // 2
        x = 34 + col * 410
        y = 96 + row * 164
        c.card(x, y, cw, ch, tone=tone)
        c.pill(x + 104, y + 24, head, tone=tone, size=13, pad_x=12)
        c.wrapped_text(
            x + 18, y + 58, desc, max_w=cw - 36, size=12.5, line_h=20, fill=INK
        )
    c.footer("顺便问问想想：竹子长得比大树还高，但它其实是禾本科的巨型「大草」哦！")
    return c


def fig_10_market_plant_parts() -> SketchCanvas:
    c = SketchCanvas(
        "10-market-plant-parts",
        860,
        460,
        "逛菜市场学植物解剖 · 我们每天吃的到底是哪一部分？",
        "下次买菜让想想当「小小植物学家」，按根、茎、叶、花、果、种子分拣菜篮子！",
    )
    parts = [
        ("吃「根」", "胡萝卜（直根）\n红薯（块根）", "埋在土里吸水存养分", "coral"),
        (
            "吃「茎」",
            "马铃薯（块茎）\n莲藕（地下茎）",
            "注意：长芽眼的是茎不是根！",
            "amber",
        ),
        ("吃「叶」", "菠菜 · 大白菜", "绿叶晒太阳做光合作用", "green"),
        ("吃「花」", "西兰花（花蕾）", "一朵朵还没张开的小花苞", "teal"),
        (
            "吃「果实」",
            "番茄 · 黄瓜 · 西瓜\n橙子 · 猕猴桃 · 香蕉",
            "保护种子的甜甜果肉",
            "rose",
        ),
        ("吃「种子」", "豌豆 · 花生 · 玉米", "藏着长出新宝宝的能量", "purple"),
    ]
    cw, ch = 250, 148
    for i, (head, items, note, tone) in enumerate(parts):
        col = i % 3
        row = i // 3
        x = 34 + col * 270
        y = 96 + row * 164
        c.card(x, y, cw, ch, tone=tone)
        c.pill(x + cw / 2, y + 24, head, tone=tone, size=13, pad_x=14)
        c.wrapped_text(
            x + 18,
            y + 58,
            items,
            max_w=cw - 36,
            size=13,
            line_h=20,
            fill=INK,
            weight="600",
        )
        c.wrapped_text(
            x + 18, y + 114, note, max_w=cw - 36, size=11.5, line_h=16, fill=MUTED
        )
    c.footer(
        "冷知识彩蛋：草莓红色多汁部分是膨大花托，表面一颗颗芝麻小点才是它真正的果实（瘦果）！"
    )
    return c


def fig_11_weird_plants() -> SketchCanvas:
    c = SketchCanvas(
        "11-weird-plants-crops",
        860,
        440,
        "植物的生存绝招 · 吃虫子、存大水、喂饱全人类",
        "植物虽然不能迈腿跑路，但演化出了比童话更奇妙的生存工具箱",
    )
    cards = [
        (
            "捕虫双侠 · 猪笼草 & 捕蝇草",
            "长在贫瘠湿地里缺氮肥，靠香甜蜜汁或触发绒毛捉住小虫，消化补充营养。",
            "purple",
        ),
        (
            "旱地水塔 · 仙人掌 & 猴面包树",
            "仙人掌把叶子变成刺防蒸发；猴面包树粗壮树干能在雨季储存大量水分。",
            "amber",
        ),
        (
            "海岸卫士 · 红树林",
            "长在咸海水中，气生呼吸根伸出淤泥透气，还能过滤盐分、守护海岸线。",
            "teal",
        ),
        (
            "粮食姐妹 · 水稻 vs 小麦",
            "水稻泡在水田里结稻谷（煮米饭）；小麦长在旱地里结麦穗（磨面粉做馒头）。",
            "green",
        ),
    ]
    cw, ch = 382, 148
    for i, (head, desc, tone) in enumerate(cards):
        col = i % 2
        row = i // 2
        x = 34 + col * 410
        y = 96 + row * 164
        c.card(x, y, cw, ch, tone=tone)
        c.pill(x + 148, y + 24, head, tone=tone, size=12.5, pad_x=12)
        c.wrapped_text(
            x + 18, y + 58, desc, max_w=cw - 36, size=12.5, line_h=20, fill=INK
        )
    c.footer("小惊喜：棉花白白软软不是花瓣，而是棉桃裂开后包裹在种子外面的纤维绒毛！")
    return c


def fig_12_fungi_not_plants() -> SketchCanvas:
    c = SketchCanvas(
        "12-fungi-not-plants",
        860,
        440,
        "蘑菇不是植物！认识真菌界与苔藓蕨类",
        "蘑菇没有叶绿素不会光合作用，它们和大自然里的分解者一起把落叶变肥土",
    )
    cols = [
        (
            "真菌界（蘑菇/木耳/灵芝）",
            "无根茎叶、无叶绿素；地下藏着庞大的菌丝网，靠微小孢子繁殖。菜场香菇、平菇、金针菇要彻底煮熟吃。",
            "amber",
        ),
        (
            "苔藓与蕨类（不开花的植物）",
            "苔藓矮小像绿绒毯、无真根；蕨类有真根茎叶，嫩芽像小提琴头一样卷曲，叶背藏着棕色孢子囊群。",
            "green",
        ),
        (
            "野蘑菇绝对安全红线",
            "红白斑点的毒蝇伞有毒，长得朴素灰白的野蘑菇也可能剧毒致命！野外蘑菇一律「只拍照、不采摘、绝不吃」。",
            "red",
        ),
    ]
    cw, ch = 250, 286
    for i, (head, desc, tone) in enumerate(cols):
        x = 34 + i * 270
        y = 100
        c.card(x, y, cw, ch, tone=tone, dashed=(i == 2))
        c.pill(x + cw / 2, y + 26, head, tone=tone, size=12, pad_x=10)
        c.wrapped_text(
            x + 16, y + 66, desc, max_w=cw - 32, size=12.8, line_h=22, fill=INK
        )
    c.footer("厨房安全提醒：黑木耳现泡现吃，绝不在温暖室温下隔夜长时间泡发！")
    return c


def fig_13_water_cycle() -> SketchCanvas:
    c = SketchCanvas(
        "13-water-cycle-weather",
        860,
        440,
        "一滴小水珠的大旅行 · 云、雨、雪、彩虹与露水",
        "地球上的水已经循环了几十亿年——想想今天喝的水，恐龙时代可能下过雨！",
    )
    nodes = [
        ("① 太阳晒暖蒸发", "海面和湖水变成看不见的水蒸气飞上天", "amber"),
        ("② 高空遇冷凝成云", "亿万颗微小水滴和冰晶聚在一起变白云", "blue"),
        ("③ 变重落下成雨雪", "天暖下小雨滴，天冷结成六角对称雪花", "teal"),
        ("④ 汇成江河回大海", "穿过土壤、溶洞、瀑布，再次回到海洋", "green"),
    ]
    cw, ch = 180, 174
    for i, (title, desc, tone) in enumerate(nodes):
        x = 34 + i * 204
        y = 100
        c.card(x, y, cw, ch, tone=tone)
        c.pill(x + cw / 2, y + 26, title, tone=tone, size=12, pad_x=8)
        c.wrapped_text(
            x + 14, y + 64, desc, max_w=cw - 28, size=12.2, line_h=20, fill=INK
        )
        if i < 3:
            ax = x + cw + 4
            c.raw(
                f'<line x1="{ax}" y1="186" x2="{ax + 16}" y2="186" stroke="{INK}" stroke-width="2.2" />'
                f'<polygon points="{ax + 16},180 {ax + 23},186 {ax + 16},192" fill="{INK}" />'
            )
    c.card(34, 304, 792, 96, tone="coral", fill_override="#FFFDF5")
    c.wrapped_text(
        52,
        332,
        "两个高频小秘密：① 露水和霜不是从云里掉下来的，而是近地面水蒸气在清凉叶片上直接凝结！\n② 闪电和雷声其实同时发生，因为光跑得比声音快得多，所以我们总是先看见闪电再听见雷声。",
        max_w=756,
        size=12.6,
        line_h=23,
        fill=INK,
    )
    c.footer(
        "雷雨安全：立刻进屋，绝不躲孤立大树下；地震安全：伏地、遮挡、手抓牢，不乘电梯！"
    )
    return c


def fig_14_solar_system() -> SketchCanvas:
    c = SketchCanvas(
        "14-solar-system-parade",
        860,
        450,
        "太阳系八大行星排队游行 · 地球是我们的蓝色家园",
        "离太阳由近到远：水、金、地、火、木、土、天、海（月亮自己不发光，它反射太阳光！）",
    )
    # Sun arc on left
    c.raw(
        '<circle cx="52" cy="215" r="56" fill="#FDE68A" stroke="#D97706" stroke-width="2.2" />'
    )
    c.text(
        58,
        220,
        "太阳",
        size=14,
        weight="700",
        fill="#92400E",
        anchor="middle",
        hand=True,
    )

    planets = [
        ("水星", 10, "#9CA3AF", "最小最近"),
        ("金星", 15, "#F59E0B", "最热最亮"),
        ("地球", 16, "#2563EB", "生命蓝球"),
        ("火星", 12, "#DC2626", "红锈沙漠"),
        ("木星", 30, "#D97706", "最大带斑"),
        ("土星", 25, "#EAB308", "冰岩光环"),
        ("天王星", 19, "#06B6D4", "躺着自转"),
        ("海王星", 19, "#1D4ED8", "深蓝风暴"),
    ]
    xs = [148, 212, 282, 350, 444, 558, 668, 766]
    for (name, r, col, note), x in zip(planets, xs):
        if name == "土星":
            c.raw(
                f'<ellipse cx="{x}" cy="215" rx="44" ry="12" fill="none" stroke="#B45309" stroke-width="3" '
                f'transform="rotate(-14 {x} 215)" />'
            )
        c.raw(
            f'<circle cx="{x}" cy="215" r="{r}" fill="{col}" stroke="{INK}" stroke-width="1.5" />'
        )
        c.text(x, 268, name, size=13, weight="700", fill=INK, anchor="middle")
        c.text(x, 288, note, size=11, fill=MUTED, anchor="middle")

    c.card(36, 322, 788, 86, tone="purple", fill_override="#F5F3FF")
    c.wrapped_text(
        54,
        348,
        "小科普区分：① 金星比水星更热，因为金星厚厚的二氧化碳大气锁住了热量。\n② 流星是小石块闯进大气层一秒烧光；彗星是远方拖长尾的「脏雪球」；中国空间站就在地球上方约 400 公里绕飞！",
        max_w=752,
        size=12.4,
        line_h=22,
        fill=INK,
    )
    c.footer("最高级别护眼红线：任何时候都绝不用肉眼、墨镜或望远镜直接看太阳！")
    return c


def fig_15_body_factory() -> SketchCanvas:
    c = SketchCanvas(
        "15-body-little-factory",
        860,
        450,
        "想想的人体小工厂 · 每天 24 小时默默开工的好帮手",
        "了解自己的身体，才会更爱刷牙、护眼、好好吃饭、按时睡觉！",
    )
    stations = [
        (
            "眼睛 · 照相机",
            "每天 2 小时户外自然光护眼，近看 20 分钟远眺 20 秒。",
            "blue",
        ),
        (
            "乳牙 · 20 颗小白兵",
            "早晚用豌豆大小含氟牙膏认真刷，6 岁左右开始换恒牙。",
            "teal",
        ),
        (
            "舌头 · 全能尝味员",
            "整个舌头都能尝酸甜苦咸鲜（没有死板的味觉分区图）。",
            "rose",
        ),
        (
            "心脏与肺 · 泵和风箱",
            "心脏一天跳动约十万次；肺吸进新鲜氧气、呼出二氧化碳。",
            "red",
        ),
        (
            "胃与肠 · 营养滑梯",
            "食物磨碎吸收能量，剩下的残渣加上水分变成便便排出。",
            "amber",
        ),
        (
            "大脑与睡眠 · 夜间维修",
            "睡熟时大脑整理白天记忆，身体悄悄分泌生长激素帮想想长高！",
            "purple",
        ),
    ]
    cw, ch = 250, 148
    for i, (head, desc, tone) in enumerate(stations):
        col = i % 3
        row = i // 3
        x = 34 + col * 270
        y = 96 + row * 164
        c.card(x, y, cw, ch, tone=tone)
        c.pill(x + cw / 2, y + 24, head, tone=tone, size=12, pad_x=10)
        c.wrapped_text(
            x + 16, y + 58, desc, max_w=cw - 32, size=12.3, line_h=20, fill=INK
        )
    c.footer(
        "神奇彩蛋：伤口结痂是血小板织的创可贴，忍住不抠就能长出平滑新皮肤；每个人的指纹都独一无二！"
    )
    return c


def fig_16_machines_helpers() -> SketchCanvas:
    c = SketchCanvas(
        "16-machines-helpers",
        860,
        450,
        "身边的交通与工程好帮手 · 认识它们也守好安全线",
        "孩子超迷挖掘机和消防车：把热爱变成观察结构与安全意识的最佳课堂",
    )
    groups = [
        (
            "应急救援三剑客",
            "消防车（119 · 灭火救援带云梯）\n救护车（120 · 移动小医院）\n警车（110 · 守护治安与交通）\n记住号码，绝不恶作剧拨打！",
            "red",
        ),
        (
            "工地大力士",
            "挖掘机（液压手臂挖土）\n塔吊（高空吊起沉重建材）\n垃圾压缩车（把垃圾压紧运走）\n远离施工围挡与大车视觉盲区！",
            "amber",
        ),
        (
            "海陆空出行网",
            "高铁/地铁（电力驱动准点环保）\n客机/直升机（机翼升力与旋翼）\n集装箱船/潜艇（浮力与压载水舱）\n风力发电机（把风变成清洁电）",
            "blue",
        ),
    ]
    cw, ch = 250, 286
    for i, (head, desc, tone) in enumerate(groups):
        x = 34 + i * 270
        y = 100
        c.card(x, y, cw, ch, tone=tone)
        c.pill(x + cw / 2, y + 26, head, tone=tone, size=13, pad_x=12)
        c.wrapped_text(
            x + 16, y + 66, desc, max_w=cw - 32, size=12.6, line_h=23, fill=INK
        )
    c.footer("乘电梯不伸手挡门、不跳蹦；过斑马线牵紧大人手「左看—右看—再左看」！")
    return c


def fig_17_lookalikes() -> SketchCanvas:
    c = SketchCanvas(
        "17-lookalikes-cheatsheet",
        860,
        460,
        "高频易混好朋友 · 一秒钟认出来的小口诀",
        "全书收录 24 对易混对照卡，这里是动物园和菜市场最常考倒大人的 6 对！",
    )
    pairs = [
        (
            "猎豹 vs 花豹",
            "脸上两条黑泪痕、实心小圆点是猎豹；无泪痕、空心玫瑰斑会上树是花豹。",
            "amber",
        ),
        (
            "海豹 vs 海狮",
            "没外耳廓、肚皮蠕动爬是海豹；有小耳朵、前鳍撑地走还会顶球是海狮。",
            "blue",
        ),
        (
            "海龟 vs 陆龟",
            "前肢像船桨一生海里游是海龟；四腿像小象柱子背高穹顶是陆龟。",
            "teal",
        ),
        (
            "蜜蜂 vs 胡蜂",
            "毛茸茸胖嘟嘟采花蜜是蜜蜂；细腰光滑黄黑条纹易发脾气是胡蜂。",
            "coral",
        ),
        (
            "土豆 vs 红薯",
            "长芽眼的是地下块茎（土豆）；光滑长须根的是地下块根（红薯）。",
            "green",
        ),
        (
            "翼龙 vs 恐龙",
            "恐龙在陆地上直立行走；会飞的翼龙是独立亲戚，不是恐龙！",
            "purple",
        ),
    ]
    cw, ch = 382, 100
    for i, (head, desc, tone) in enumerate(pairs):
        col = i % 2
        row = i // 2
        x = 34 + col * 410
        y = 94 + row * 114
        c.card(x, y, cw, ch, tone=tone)
        c.pill(x + 92, y + 24, head, tone=tone, size=12, pad_x=10)
        c.wrapped_text(
            x + 16, y + 54, desc, max_w=cw - 32, size=12, line_h=18, fill=INK
        )
    c.footer("在游乐场「易混翻翻卡」标签页里，24 对都能点图对照、玩猜一猜！")
    return c


def fig_18_field_trip() -> SketchCanvas:
    c = SketchCanvas(
        "18-field-trip-passport",
        860,
        450,
        "把大百科带出门 · 六大实地寻宝场景与无屏打印",
        "先在家打印一张 A4 寻宝 Bingo，出门亲眼找到就盖章，回家再翻图鉴讲为什么！",
    )
    scenes = [
        ("🦁 动物园", "找长颈鹿舌头、看斑马条纹", "coral"),
        ("🌳 小区公园", "捡银杏叶、找蚂蚁搬家队伍", "green"),
        ("🥦 菜市场", "凑齐根/茎/叶/花/果/种子六样菜", "amber"),
        ("🐋 海洋馆", "数海狮小耳朵、找小丑鱼躲海葵", "blue"),
        ("🦕 自然博物馆", "比一比霸王龙脚印和想想鞋码", "purple"),
        ("🌙 阳台夜空", "记录一整个月的月亮胖瘦变化", "teal"),
    ]
    cw, ch = 250, 128
    for i, (head, desc, tone) in enumerate(scenes):
        col = i % 3
        row = i // 3
        x = 34 + col * 270
        y = 96 + row * 146
        c.card(x, y, cw, ch, tone=tone)
        c.pill(x + cw / 2, y + 24, head, tone=tone, size=13, pad_x=12)
        c.wrapped_text(
            x + 16, y + 60, desc, max_w=cw - 32, size=12.4, line_h=20, fill=INK
        )
    c.card(34, 392, 792, 34, tone="rose", r=10, fill_override="#FFF1F2")
    c.text(
        430,
        414,
        "小小探险家护照：还能在自家手机浏览器把想想拍的动物园照片贴进图鉴（纯本机保存，绝不上传）！",
        size=12.2,
        weight="700",
        fill="#881337",
        anchor="middle",
    )
    return c


BUILDERS = [
    fig_00_overview,
    fig_01_how_to_read,
    fig_02_safety_shields,
    fig_03_mammals_ruler,
    fig_04_birds_adaptations,
    fig_05_ocean_zones,
    fig_06_reptile_amphibian,
    fig_07_butterfly_lifecycle,
    fig_08_dinosaur_scale,
    fig_09_tree_leaves,
    fig_10_market_plant_parts,
    fig_11_weird_plants,
    fig_12_fungi_not_plants,
    fig_13_water_cycle,
    fig_14_solar_system,
    fig_15_body_factory,
    fig_16_machines_helpers,
    fig_17_lookalikes,
    fig_18_field_trip,
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify all SVGs match deterministic build and pass lint",
    )
    args = parser.parse_args()

    SVG_DIR.mkdir(parents=True, exist_ok=True)
    lint_errors: list[str] = []
    drift: list[str] = []

    for fn in BUILDERS:
        canvas = fn()
        lint_errors.extend(canvas.validate())
        svg = canvas.to_svg()
        path = SVG_DIR / f"{canvas.fig_id}.svg"
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != svg:
                drift.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(svg, encoding="utf-8")

    if lint_errors:
        for e in lint_errors:
            print(f"LINT FAIL: {e}")
        return 1
    if drift:
        for d in drift:
            print(f"DRIFT FAIL: {d} is out of date; run python3 tools/build_figures.py")
        return 1

    print(
        f"OK: {len(BUILDERS)} hand-drawn science SVGs {'verified' if args.check else 'built'} with 0 lint issues."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
