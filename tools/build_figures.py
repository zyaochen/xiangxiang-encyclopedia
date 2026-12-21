#!/usr/bin/env python3
"""Storybook-grade warm-paper pure-SVG science illustration engine for 想想的 3–6 岁自然万物大百科.

Zero third-party dependencies — stdlib only, deterministic SHA-256 hand-drawn wobble,
watercolor gradient & soft-shadow <defs>, rich concrete hand-drawn science illustrations
(animals, butterflies, leaves, planets, water cycle, body factory, emergency vehicles),
warm cream dot-grid paper (#FCFBF7), light/dark-mode safe, zero <foreignObject>/<script>,
and built-in geometric text-overlap & clipping validation.

Generates 19 storybook science illustrations under book/assets/svg/.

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
SHADOW = "#DFD7C4"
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
        "soft": "#F2FCF6",
        "text": "#14532D",
        "accent": "#34D399",
    },
    "coral": {
        "stroke": "#C85A32",
        "fill": "#FCEAE3",
        "soft": "#FFF7F3",
        "text": "#7C2D12",
        "accent": "#F08A68",
    },
    "blue": {
        "stroke": "#2563EB",
        "fill": "#DBEAFE",
        "soft": "#F3F8FF",
        "text": "#1E3A8A",
        "accent": "#60A5FA",
    },
    "amber": {
        "stroke": "#B45309",
        "fill": "#FEF3C7",
        "soft": "#FFFBF0",
        "text": "#78350F",
        "accent": "#FBBF24",
    },
    "purple": {
        "stroke": "#6D28D9",
        "fill": "#EDE9FE",
        "soft": "#F8F5FF",
        "text": "#4C1D95",
        "accent": "#A78BFA",
    },
    "teal": {
        "stroke": "#0F766E",
        "fill": "#CCFBF1",
        "soft": "#F0FDFA",
        "text": "#134E4A",
        "accent": "#2DD4BF",
    },
    "rose": {
        "stroke": "#BE185D",
        "fill": "#FCE7F3",
        "soft": "#FFF5FA",
        "text": "#831843",
        "accent": "#F472B6",
    },
    "red": {
        "stroke": "#DC2626",
        "fill": "#FEE2E2",
        "soft": "#FFF5F5",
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
    """Deterministic watercolor-storybook SVG builder with text-bbox linter."""

    def __init__(
        self,
        fig_id: str,
        width: int = 860,
        height: int = 480,
        title: str = "",
        subtitle: str = "",
        dark_stage: bool = False,
    ):
        self.fig_id = fig_id
        self.w = width
        self.h = height
        self.dark_stage = dark_stage
        self.rng = _rng(fig_id)
        self.uid = hashlib.sha256(fig_id.encode("utf-8")).hexdigest()[:8]
        self.defs: list[str] = []
        self.elems: list[str] = []
        self.text_boxes: list[tuple[float, float, float, float, str]] = []
        self._init_paper(title, subtitle)

    def _wobble_rect_path(
        self, x: float, y: float, w: float, h: float, r: float = 14
    ) -> str:
        def j(s: float = 0.9) -> float:
            return self.rng.uniform(-s, s)

        r = min(r, w / 2, h / 2)
        return (
            f"M {x + r + j(0.5):.1f},{y + j(0.5):.1f} "
            f"Q {x + w * 0.5:.1f},{y + j(0.8):.1f} {x + w - r + j(0.5):.1f},{y + j(0.5):.1f} "
            f"Q {x + w:.1f},{y:.1f} {x + w + j(0.5):.1f},{y + r:.1f} "
            f"Q {x + w + j(0.8):.1f},{y + h * 0.5:.1f} {x + w + j(0.5):.1f},{y + h - r:.1f} "
            f"Q {x + w:.1f},{y + h:.1f} {x + w - r:.1f},{y + h + j(0.5):.1f} "
            f"Q {x + w * 0.5:.1f},{y + h + j(0.8):.1f} {x + r:.1f},{y + h + j(0.5):.1f} "
            f"Q {x:.1f},{y + h:.1f} {x + j(0.5):.1f},{y + h - r:.1f} "
            f"Q {x + j(0.8):.1f},{y + h * 0.5:.1f} {x + j(0.5):.1f},{y + r:.1f} "
            f"Q {x:.1f},{y:.1f} {x + r + j(0.5):.1f},{y + j(0.5):.1f} Z"
        )

    def add_def(self, fragment: str) -> None:
        self.defs.append(fragment)

    def _init_paper(self, title: str, subtitle: str) -> None:
        uid = self.uid
        self.defs.extend(
            [
                (
                    f'<pattern id="dots-{uid}" width="22" height="22" patternUnits="userSpaceOnUse">'
                    f'<circle cx="11" cy="11" r="1.05" fill="{PAPER_DOT}" /></pattern>'
                ),
                (
                    f'<radialGradient id="wash-mint-{uid}" cx="50%" cy="50%" r="50%">'
                    f'<stop offset="0%" stop-color="#A7F3D0" stop-opacity="0.34" />'
                    f'<stop offset="100%" stop-color="#A7F3D0" stop-opacity="0" /></radialGradient>'
                ),
                (
                    f'<radialGradient id="wash-peach-{uid}" cx="50%" cy="50%" r="50%">'
                    f'<stop offset="0%" stop-color="#FDE68A" stop-opacity="0.34" />'
                    f'<stop offset="100%" stop-color="#FDE68A" stop-opacity="0" /></radialGradient>'
                ),
                (
                    f'<radialGradient id="wash-sky-{uid}" cx="50%" cy="50%" r="50%">'
                    f'<stop offset="0%" stop-color="#BAE6FD" stop-opacity="0.30" />'
                    f'<stop offset="100%" stop-color="#BAE6FD" stop-opacity="0" /></radialGradient>'
                ),
                (
                    f'<linearGradient id="sky-{uid}" x1="0" y1="0" x2="0" y2="1">'
                    f'<stop offset="0%" stop-color="#E0F2FE" />'
                    f'<stop offset="100%" stop-color="#FEF9E7" /></linearGradient>'
                ),
                (
                    f'<linearGradient id="meadow-{uid}" x1="0" y1="0" x2="0" y2="1">'
                    f'<stop offset="0%" stop-color="#BBF7D0" />'
                    f'<stop offset="100%" stop-color="#86EFAC" /></linearGradient>'
                ),
                (
                    f'<linearGradient id="space-{uid}" x1="0" y1="0" x2="1" y2="1">'
                    f'<stop offset="0%" stop-color="#0F172A" />'
                    f'<stop offset="55%" stop-color="#1E1B4B" />'
                    f'<stop offset="100%" stop-color="#172554" /></linearGradient>'
                ),
                (
                    f'<radialGradient id="sun-glow-{uid}" cx="50%" cy="50%" r="50%">'
                    f'<stop offset="0%" stop-color="#FEF08A" />'
                    f'<stop offset="65%" stop-color="#F59E0B" />'
                    f'<stop offset="100%" stop-color="#EA580C" stop-opacity="0.15" /></radialGradient>'
                ),
            ]
        )
        for name, t in TONES.items():
            self.defs.append(
                f'<linearGradient id="cg-{name}-{uid}" x1="0" y1="0" x2="0" y2="1">'
                f'<stop offset="0%" stop-color="#FFFFFF" />'
                f'<stop offset="100%" stop-color="{t["soft"]}" /></linearGradient>'
            )

        self.elems.append(
            f'<rect x="0" y="0" width="{self.w}" height="{self.h}" rx="18" fill="{PAPER_BG}" />'
        )
        self.elems.append(
            f'<rect x="4" y="4" width="{self.w - 8}" height="{self.h - 8}" rx="15" '
            f'fill="url(#dots-{uid})" stroke="{PAPER_BORDER}" stroke-width="1.8" />'
        )
        # Soft watercolor corner washes
        self.elems.append(
            f'<circle cx="95" cy="80" r="110" fill="url(#wash-peach-{uid})" />'
            f'<circle cx="{self.w - 95}" cy="90" r="120" fill="url(#wash-mint-{uid})" />'
            f'<circle cx="{self.w * 0.5:.0f}" cy="{self.h - 50}" r="140" fill="url(#wash-sky-{uid})" />'
        )
        # Decorative masking tapes
        self.elems.append(
            '<rect x="30" y="-3" width="68" height="16" rx="3" fill="#FDE68A" fill-opacity="0.88" '
            'stroke="#D9B462" stroke-width="1" transform="rotate(-4 64 5)" />'
            f'<rect x="{self.w - 98}" y="-2" width="68" height="16" rx="3" fill="#BBF7D0" fill-opacity="0.88" '
            f'stroke="#6EE7B7" stroke-width="1" transform="rotate(3 {self.w - 64} 6)" />'
        )
        if title:
            tw = min(self.w - 140, _text_width(title, 22) + 28)
            self.elems.append(
                f'<rect x="{(self.w - tw) / 2:.1f}" y="27" width="{tw:.1f}" height="15" rx="7.5" '
                f'fill="#FEF08A" fill-opacity="0.62" />'
            )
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
                61,
                subtitle,
                size=12.8,
                weight="500",
                fill=MUTED,
                anchor="middle",
            )
        self.elems.append(
            f'<line x1="36" y1="74" x2="{self.w - 36}" y2="74" stroke="{PAPER_BORDER}" '
            f'stroke-width="1.5" stroke-dasharray="6,5" />'
        )

    def card(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        tone: str = "green",
        r: float = 15,
        dashed: bool = False,
        fill_override: str | None = None,
    ) -> None:
        t = TONES[tone]
        fill = fill_override or f"url(#cg-{tone}-{self.uid})"
        self.elems.append(
            f'<rect x="{x + 3:.1f}" y="{y + 4:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" '
            f'fill="{SHADOW}" opacity="0.58" />'
        )
        dash = ' stroke-dasharray="6,4"' if dashed else ""
        path = self._wobble_rect_path(x, y, w, h, r)
        self.elems.append(
            f'<path d="{path}" fill="{fill}" stroke="{t["stroke"]}" stroke-width="1.75"{dash} />'
        )

    def pill(
        self,
        cx: float,
        cy: float,
        label: str,
        tone: str = "green",
        size: float = 12,
        pad_x: float = 11,
    ) -> None:
        t = TONES[tone]
        tw = _text_width(label, size)
        pw = max(tw + pad_x * 2, 52)
        ph = size + 10
        x = cx - pw / 2
        y = cy - ph / 2
        self.elems.append(
            f'<rect x="{x + 1:.1f}" y="{y + 1.5:.1f}" width="{pw:.1f}" height="{ph:.1f}" '
            f'rx="{ph / 2:.1f}" fill="{SHADOW}" opacity="0.45" />'
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="{ph / 2:.1f}" '
            f'fill="{t["fill"]}" stroke="{t["stroke"]}" stroke-width="1.35" />'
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
        size: float = 12.2,
        line_h: float = 18.5,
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
            self.h - 14,
            note,
            size=11.4,
            weight="500",
            fill=MUTED,
            anchor="middle",
        )

    def validate(self) -> list[str]:
        errs: list[str] = []
        for x0, y0, x1, y1, txt in self.text_boxes:
            if x0 < 8 or x1 > self.w - 8 or y0 < 6 or y1 > self.h - 4:
                errs.append(
                    f"{self.fig_id}: text out of bounds '{txt}' ({x0:.1f},{y0:.1f},{x1:.1f},{y1:.1f})"
                )
        n = len(self.text_boxes)
        for i in range(n):
            ax0, ay0, ax1, ay1, at = self.text_boxes[i]
            for j in range(i + 1, n):
                bx0, by0, bx1, by1, bt = self.text_boxes[j]
                if ax0 + 2 < bx1 and bx0 + 2 < ax1 and ay0 + 2 < by1 and by0 + 2 < ay1:
                    errs.append(f"{self.fig_id}: text overlap '{at}' <-> '{bt}'")
        return errs

    def to_svg(self) -> str:
        defs_block = "<defs>" + "".join(self.defs) + "</defs>"
        body = "\n  ".join([defs_block, *self.elems])
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
            f'width="{self.w}" height="{self.h}" role="img" aria-label="{escape(self.fig_id)}">\n'
            f"  {body}\n"
            f"</svg>\n"
        )
        ET.fromstring(svg)
        return svg


# ============================================================================
# Reusable Storybook Illustration Primitives (Cute, Layered, Highlighted)
# ============================================================================


def _draw_xiangxiang(
    cx: float, cy: float, scale: float = 1.0, prop: str = "star"
) -> str:
    """Q-version storybook Xiangxiang with double buns, soft bangs, sparkling eyes & blush."""
    prop_svg = ""
    if prop == "star":
        prop_svg = (
            '<line x1="14" y1="8" x2="29" y2="-10" stroke="#B45309" stroke-width="2.2" stroke-linecap="round" />'
            '<polygon points="31,-19 33.5,-12.5 40.5,-12.5 34.8,-8.4 37,-2 31,-6 25,-2 27.2,-8.4 21.5,-12.5 28.5,-12.5" '
            'fill="#FDE047" stroke="#B45309" stroke-width="1.3" stroke-linejoin="round" />'
        )
    elif prop == "magnifier":
        prop_svg = (
            '<line x1="14" y1="10" x2="24" y2="1" stroke="#78350F" stroke-width="3" stroke-linecap="round" />'
            '<circle cx="30" cy="-5" r="8.5" fill="#DBEAFE" fill-opacity="0.85" stroke="#1F6E4A" stroke-width="2.2" />'
            '<path d="M26,-8 Q29,-11 33,-8" fill="none" stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round" />'
        )
    elif prop == "question":
        prop_svg = (
            '<circle cx="28" cy="-16" r="11" fill="#FEF3C7" stroke="#B45309" stroke-width="1.5" />'
            '<path d="M25,-19 Q28,-24 31,-19 Q31,-16 28,-15 L28,-12" fill="none" stroke="#B45309" stroke-width="2.2" stroke-linecap="round" />'
            '<circle cx="28" cy="-9" r="1.4" fill="#B45309" />'
        )
    elif prop == "flower":
        prop_svg = (
            '<line x1="15" y1="10" x2="26" y2="-4" stroke="#15803D" stroke-width="2" stroke-linecap="round" />'
            '<circle cx="27" cy="-9" r="3.6" fill="#F472B6" /><circle cx="31" cy="-5" r="3.6" fill="#F472B6" />'
            '<circle cx="23" cy="-5" r="3.6" fill="#F472B6" /><circle cx="27" cy="-1" r="3.6" fill="#F472B6" />'
            '<circle cx="27" cy="-5" r="3.2" fill="#FDE047" />'
        )
    return (
        f'<g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.2f})">'
        # Soft ground shadow
        '<ellipse cx="0" cy="34" rx="17" ry="4.5" fill="#CBD5E1" opacity="0.55" />'
        # Little shoes & legs
        '<rect x="-9" y="25" width="6" height="8" rx="3" fill="#7C2D12" />'
        '<rect x="3" y="25" width="6" height="8" rx="3" fill="#7C2D12" />'
        # Layered dress
        '<path d="M-12,4 Q0,1 12,4 L18,26 Q0,30 -18,26 Z" fill="#FBCFE8" stroke="#BE185D" stroke-width="1.8" stroke-linejoin="round" />'
        '<path d="M-9,5 L9,5 L12,17 L-12,17 Z" fill="#FCE7F3" />'
        '<circle cx="0" cy="14" r="3.2" fill="#FDE047" stroke="#D97706" stroke-width="1" />'
        # Arms
        '<path d="M-12,8 Q-20,12 -17,18" fill="none" stroke="#FDBA74" stroke-width="4" stroke-linecap="round" />'
        '<path d="M12,8 Q19,6 18,2" fill="none" stroke="#FDBA74" stroke-width="4" stroke-linecap="round" />'
        # Hair buns + ribbons
        '<circle cx="-15" cy="-19" r="7.5" fill="#3B2F2F" stroke="#2B2D42" stroke-width="1.4" />'
        '<circle cx="15" cy="-19" r="7.5" fill="#3B2F2F" stroke="#2B2D42" stroke-width="1.4" />'
        '<circle cx="-13" cy="-13" r="3" fill="#F472B6" />'
        '<circle cx="13" cy="-13" r="3" fill="#F472B6" />'
        # Head + bangs
        '<circle cx="0" cy="-10" r="15" fill="#FFEDD5" stroke="#9A3412" stroke-width="1.6" />'
        '<path d="M-14,-14 Q-7,-26 0,-25 Q8,-26 14,-14 Q6,-18 0,-15 Q-7,-18 -14,-14 Z" fill="#3B2F2F" />'
        # Sparkling eyes + blush + smile
        '<circle cx="-5.5" cy="-9.5" r="2.3" fill="#2B2D42" /><circle cx="-6.3" cy="-10.3" r="0.85" fill="#FFFFFF" />'
        '<circle cx="5.5" cy="-9.5" r="2.3" fill="#2B2D42" /><circle cx="4.7" cy="-10.3" r="0.85" fill="#FFFFFF" />'
        '<ellipse cx="-9.5" cy="-6" rx="3" ry="1.8" fill="#FDA4AF" opacity="0.7" />'
        '<ellipse cx="9.5" cy="-6" rx="3" ry="1.8" fill="#FDA4AF" opacity="0.7" />'
        '<path d="M-4,-5 Q0,-1.5 4,-5" fill="none" stroke="#9A3412" stroke-width="1.6" stroke-linecap="round" />'
        f"{prop_svg}</g>"
    )


def _draw_panda(cx: float, cy: float, scale: float = 1.0) -> str:
    return (
        f'<g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.2f})">'
        '<circle cx="-13" cy="-15" r="6.5" fill="#2B2D42" />'
        '<circle cx="13" cy="-15" r="6.5" fill="#2B2D42" />'
        '<ellipse cx="0" cy="0" rx="18" ry="16" fill="#FFFFFF" stroke="#2B2D42" stroke-width="1.8" />'
        '<ellipse cx="-7" cy="-2" rx="5.2" ry="6.2" fill="#2B2D42" transform="rotate(-14 -7 -2)" />'
        '<ellipse cx="7" cy="-2" rx="5.2" ry="6.2" fill="#2B2D42" transform="rotate(14 7 -2)" />'
        '<circle cx="-6.5" cy="-3" r="1.8" fill="#FFFFFF" /><circle cx="6.5" cy="-3" r="1.8" fill="#FFFFFF" />'
        '<ellipse cx="0" cy="3.5" rx="3.2" ry="2.1" fill="#2B2D42" />'
        '<path d="M-3,6.5 Q0,9.5 3,6.5" fill="none" stroke="#2B2D42" stroke-width="1.5" stroke-linecap="round" />'
        '<ellipse cx="-11.5" cy="4.5" rx="3" ry="1.8" fill="#FDA4AF" opacity="0.6" />'
        '<ellipse cx="11.5" cy="4.5" rx="3" ry="1.8" fill="#FDA4AF" opacity="0.6" />'
        "</g>"
    )


def _draw_giraffe(cx: float, cy: float, scale: float = 1.0) -> str:
    return (
        f'<g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.2f})">'
        '<line x1="-6" y1="-14" x2="-8" y2="-23" stroke="#92400E" stroke-width="2.4" stroke-linecap="round" />'
        '<line x1="6" y1="-14" x2="8" y2="-23" stroke="#92400E" stroke-width="2.4" stroke-linecap="round" />'
        '<circle cx="-8" cy="-24" r="3.2" fill="#92400E" /><circle cx="8" cy="-24" r="3.2" fill="#92400E" />'
        '<ellipse cx="-14" cy="-10" rx="5.5" ry="3" fill="#FCD34D" stroke="#92400E" stroke-width="1.4" transform="rotate(-25 -14 -10)" />'
        '<ellipse cx="14" cy="-10" rx="5.5" ry="3" fill="#FCD34D" stroke="#92400E" stroke-width="1.4" transform="rotate(25 14 -10)" />'
        '<ellipse cx="0" cy="-2" rx="13" ry="15" fill="#FDE68A" stroke="#92400E" stroke-width="1.7" />'
        '<circle cx="-6" cy="-11" r="2.8" fill="#D97706" opacity="0.7" />'
        '<circle cx="7" cy="-9" r="2.3" fill="#D97706" opacity="0.7" />'
        '<ellipse cx="0" cy="6" rx="10" ry="6.5" fill="#FEF3C7" stroke="#92400E" stroke-width="1.3" />'
        '<circle cx="-5" cy="-4" r="2.2" fill="#2B2D42" /><circle cx="-5.6" cy="-4.7" r="0.8" fill="#FFFFFF" />'
        '<circle cx="5" cy="-4" r="2.2" fill="#2B2D42" /><circle cx="4.4" cy="-4.7" r="0.8" fill="#FFFFFF" />'
        '<circle cx="-3" cy="5" r="1.2" fill="#92400E" /><circle cx="3" cy="5" r="1.2" fill="#92400E" />'
        '<path d="M-3,8.5 Q0,11 3,8.5" fill="none" stroke="#92400E" stroke-width="1.3" stroke-linecap="round" />'
        "</g>"
    )


def _draw_elephant(cx: float, cy: float, scale: float = 1.0) -> str:
    return (
        f'<g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.2f})">'
        '<ellipse cx="-17" cy="-2" rx="11" ry="14" fill="#CBD5E1" stroke="#475569" stroke-width="1.6" />'
        '<ellipse cx="17" cy="-2" rx="11" ry="14" fill="#CBD5E1" stroke="#475569" stroke-width="1.6" />'
        '<ellipse cx="-16" cy="-1" rx="6.5" ry="9" fill="#FBCFE8" opacity="0.65" />'
        '<ellipse cx="16" cy="-1" rx="6.5" ry="9" fill="#FBCFE8" opacity="0.65" />'
        '<circle cx="0" cy="-2" r="15" fill="#E2E8F0" stroke="#475569" stroke-width="1.7" />'
        '<circle cx="-5.5" cy="-5" r="2.1" fill="#2B2D42" /><circle cx="-6.1" cy="-5.7" r="0.75" fill="#FFFFFF" />'
        '<circle cx="5.5" cy="-5" r="2.1" fill="#2B2D42" /><circle cx="4.9" cy="-5.7" r="0.75" fill="#FFFFFF" />'
        '<path d="M-3,1 Q-3,15 6,16 Q9,16 9,12" fill="none" stroke="#94A3B8" stroke-width="6.5" stroke-linecap="round" />'
        '<path d="M-3,1 Q-3,15 6,16 Q9,16 9,12" fill="none" stroke="#475569" stroke-width="1.6" stroke-linecap="round" />'
        "</g>"
    )


def _draw_tiger(cx: float, cy: float, scale: float = 1.0) -> str:
    return (
        f'<g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.2f})">'
        '<circle cx="-13" cy="-12" r="5.5" fill="#FB923C" stroke="#9A3412" stroke-width="1.5" />'
        '<circle cx="13" cy="-12" r="5.5" fill="#FB923C" stroke="#9A3412" stroke-width="1.5" />'
        '<circle cx="0" cy="0" r="16" fill="#FDBA74" stroke="#9A3412" stroke-width="1.7" />'
        # Forehead "王" stripes
        '<path d="M-4,-11 L4,-11 M-3,-8 L3,-8 M0,-12 L0,-6" stroke="#7C2D12" stroke-width="1.8" stroke-linecap="round" />'
        '<path d="M-15,-2 L-10,-1 M-14,3 L-9,3 M15,-2 L10,-1 M14,3 L9,3" stroke="#7C2D12" stroke-width="1.8" stroke-linecap="round" />'
        '<ellipse cx="0" cy="6" rx="9" ry="6" fill="#FFF7ED" />'
        '<circle cx="-5.5" cy="-2" r="2.2" fill="#2B2D42" /><circle cx="-6.1" cy="-2.7" r="0.8" fill="#FFFFFF" />'
        '<circle cx="5.5" cy="-2" r="2.2" fill="#2B2D42" /><circle cx="4.9" cy="-2.7" r="0.8" fill="#FFFFFF" />'
        '<polygon points="-3,2 3,2 0,5.5" fill="#EA580C" />'
        '<path d="M-3,7 Q0,10 3,7" fill="none" stroke="#7C2D12" stroke-width="1.4" stroke-linecap="round" />'
        "</g>"
    )


def _draw_squirrel(cx: float, cy: float, scale: float = 1.0) -> str:
    return (
        f'<g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.2f})">'
        '<path d="M6,10 Q24,-4 15,-20 Q5,-24 4,-10" fill="#D97706" stroke="#78350F" stroke-width="1.6" />'
        '<ellipse cx="-2" cy="3" rx="11" ry="12" fill="#F59E0B" stroke="#78350F" stroke-width="1.6" />'
        '<ellipse cx="-5" cy="6" rx="5.5" ry="7" fill="#FEF3C7" />'
        '<circle cx="-7" cy="-12" r="4" fill="#F59E0B" stroke="#78350F" stroke-width="1.4" />'
        '<circle cx="2" cy="-12" r="4" fill="#F59E0B" stroke="#78350F" stroke-width="1.4" />'
        '<circle cx="-3" cy="-5" r="9" fill="#FBBF24" stroke="#78350F" stroke-width="1.6" />'
        '<circle cx="-6" cy="-6" r="1.8" fill="#2B2D42" /><circle cx="0" cy="-6" r="1.8" fill="#2B2D42" />'
        '<circle cx="-3" cy="-2" r="1.4" fill="#78350F" />'
        "</g>"
    )


def _draw_hedgehog(cx: float, cy: float, scale: float = 1.0) -> str:
    return (
        f'<g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.2f})">'
        '<path d="M-18,8 Q-19,-12 0,-15 Q19,-12 18,8 Z" fill="#92400E" stroke="#451A03" stroke-width="1.6" />'
        '<path d="M-14,-6 L-18,-12 M-7,-12 L-9,-18 M2,-13 L4,-19 M11,-9 L16,-14" stroke="#78350F" stroke-width="2" stroke-linecap="round" />'
        '<ellipse cx="6" cy="5" rx="12" ry="9" fill="#FDE68A" stroke="#78350F" stroke-width="1.5" />'
        '<circle cx="10" cy="2" r="1.9" fill="#2B2D42" /><circle cx="9.4" cy="1.4" r="0.7" fill="#FFFFFF" />'
        '<circle cx="18" cy="5" r="2.2" fill="#2B2D42" />'
        "</g>"
    )


def _draw_sunflower(cx: float, cy: float, scale: float = 1.0) -> str:
    petals = []
    for deg in range(0, 360, 30):
        petals.append(
            f'<ellipse cx="0" cy="-14" rx="4.2" ry="8.5" fill="#FACC15" stroke="#B45309" stroke-width="1.1" transform="rotate({deg})" />'
        )
    return (
        f'<g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.2f})">'
        + "".join(petals)
        + '<circle cx="0" cy="0" r="9.5" fill="#92400E" stroke="#451A03" stroke-width="1.5" />'
        '<circle cx="-3" cy="-2" r="1.3" fill="#FFFFFF" /><circle cx="3" cy="-2" r="1.3" fill="#FFFFFF" />'
        '<path d="M-3,3 Q0,6 3,3" fill="none" stroke="#FEF08A" stroke-width="1.4" stroke-linecap="round" />'
        "</g>"
    )


def _draw_cloud_sun(cx: float, cy: float, scale: float = 1.0) -> str:
    return (
        f'<g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.2f})">'
        '<circle cx="10" cy="-10" r="10" fill="#FDE047" stroke="#D97706" stroke-width="1.5" />'
        '<path d="M-16,10 Q-22,10 -22,4 Q-22,-3 -14,-3 Q-11,-11 -2,-11 Q8,-11 10,-2 Q18,-2 18,4 Q18,10 12,10 Z" '
        'fill="#FFFFFF" stroke="#2563EB" stroke-width="1.6" />'
        "</g>"
    )


def _draw_saturn(cx: float, cy: float, scale: float = 1.0) -> str:
    return (
        f'<g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.2f})">'
        '<ellipse cx="0" cy="0" rx="24" ry="7" fill="none" stroke="#F59E0B" stroke-width="3.5" transform="rotate(-18)" />'
        '<circle cx="0" cy="0" r="12" fill="#FDE68A" stroke="#B45309" stroke-width="1.6" />'
        '<path d="M-11,-2 Q0,1 11,-2 M-10,4 Q0,6 10,4" fill="none" stroke="#D97706" stroke-width="1.3" opacity="0.7" />'
        '<path d="M-21,6 Q0,13 22,-5" fill="none" stroke="#FBBF24" stroke-width="3.2" stroke-linecap="round" />'
        "</g>"
    )


def _draw_heart_badge(cx: float, cy: float, scale: float = 1.0) -> str:
    return (
        f'<g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.2f})">'
        '<path d="M0,14 C-18,2 -20,-13 -9,-15 C-3,-16 0,-10 0,-8 C0,-10 3,-16 9,-15 C20,-13 18,2 0,14 Z" '
        'fill="#FB7185" stroke="#BE185D" stroke-width="1.7" />'
        '<circle cx="-5" cy="-4" r="1.8" fill="#2B2D42" /><circle cx="5" cy="-4" r="1.8" fill="#2B2D42" />'
        '<path d="M-3,1 Q0,4 3,1" fill="none" stroke="#881337" stroke-width="1.5" stroke-linecap="round" />'
        "</g>"
    )


def _draw_mini_train(cx: float, cy: float, scale: float = 1.0) -> str:
    return (
        f'<g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.2f})">'
        '<path d="M-20,8 L-20,-8 Q-20,-12 -14,-12 L8,-12 Q18,-12 23,2 L23,8 Z" fill="#FFFFFF" stroke="#0F766E" stroke-width="1.7" />'
        '<path d="M-20,2 L22,2" stroke="#EF4444" stroke-width="3" />'
        '<rect x="-15" y="-8" width="8" height="6" rx="1.5" fill="#BAE6FD" stroke="#0284C7" stroke-width="1" />'
        '<rect x="-4" y="-8" width="8" height="6" rx="1.5" fill="#BAE6FD" stroke="#0284C7" stroke-width="1" />'
        '<path d="M7,-8 L15,-8 L18,-2 L7,-2 Z" fill="#38BDF8" />'
        '<circle cx="-11" cy="10" r="3" fill="#334155" /><circle cx="9" cy="10" r="3" fill="#334155" />'
        "</g>"
    )


# ============================================================================
# 19 Storybook Science Illustrations
# ============================================================================


def fig_00_overview() -> SketchCanvas:
    c = SketchCanvas(
        "00-overview-map",
        860,
        510,
        "想想的 3–6 岁自然万物大百科 · 全景藏宝图",
        "240 实拍 + 34 真音效 + 8 博物馆恐龙复原 + 19 绘本图解 · 零广告离线陪伴",
    )
    vols = [
        ("一、动物王国", "105 词 · 陆/飞/海/爬/虫/恐龙", "coral", _draw_panda),
        ("二、植物与菌类", "70 词 · 花木/果蔬/粮食/蘑菇", "green", _draw_sunflower),
        ("三、天气与地球", "20 词 · 风雨雷电/四季/山川", "blue", _draw_cloud_sun),
        ("四、星空与宇宙", "15 词 · 太阳/月亮/8 大行星", "purple", _draw_saturn),
        ("五、人体小工厂", "15 词 · 感官/心跳/牙齿/睡眠", "rose", _draw_heart_badge),
        ("六、交通与机械", "15 词 · 高铁/消防车/电梯", "teal", _draw_mini_train),
    ]
    cw, ch = 250, 128
    for idx, (title, desc, tone, icon_fn) in enumerate(vols):
        col = idx % 3
        row = idx // 3
        x = 34 + col * 271
        y = 92 + row * 144
        c.card(x, y, cw, ch, tone=tone)
        c.raw(icon_fn(x + 42, y + 64, 1.0))
        c.pill(x + 152, y + 36, title, tone=tone, size=12.5, pad_x=11)
        c.wrapped_text(x + 84, y + 72, desc, max_w=154, size=11.8, line_h=18, fill=INK)

    # Bottom dual-track storybook banner
    c.card(34, 384, 792, 92, tone="amber", dashed=True)
    c.raw(_draw_xiangxiang(78, 434, 0.92, prop="magnifier"))
    c.pill(216, 408, "多感官自然博物馆体系", tone="amber", size=12, pad_x=10)
    c.wrapped_text(
        124,
        436,
        "240 张公版实拍认识真模样 + 34 段真实动物自然声音 + 8 幅博物馆级恐龙复原 + 19 幅水彩绘本图解 + A4 无屏寻宝打印！",
        max_w=686,
        size=12.2,
        line_h=18.5,
        fill=INK,
    )
    c.footer("6 大分卷 · 240 万物词条 · 24 对易混好朋友 · 6 大实地寻宝与 6 套生态拼图")
    return c


def fig_01_how_to_read() -> SketchCanvas:
    c = SketchCanvas(
        "01-how-to-read-3to6",
        860,
        470,
        "同一张自然图鉴，陪想想从 3 岁读到 6 岁",
        "三阶成长云梯：不背定义，只顺着孩子的好奇心层层点亮",
    )
    steps = [
        (
            "3 岁 · 指着看 + 学动作",
            "看照片认轮廓、学叫声与模仿动作，每次 1–2 分钟就收手",
            "妈妈示范：看！大象鼻子像小水管，我们甩手臂学它喝水！",
            "coral",
            "flower",
            220,
        ),
        (
            "4 岁 · 神奇为什么",
            "用 1 句因果聊「为什么长这样」，再翻易混卡练小侦探眼神",
            "妈妈示范：长颈鹿脖子这么长，就能吃到最高处的嫩树叶呀！",
            "amber",
            "question",
            162,
        ),
        (
            "5–6 岁 · 小小科学家",
            "分类归纳（哺乳/昆虫/根茎叶）+ 生态食物链 + 出门打卡护照",
            "妈妈示范：鲸鱼用肺呼吸还要喝奶，所以它不是鱼而是哺乳动物！",
            "green",
            "magnifier",
            104,
        ),
    ]
    for idx, (tag, body, quote, tone, prop, top_y) in enumerate(steps):
        x = 34 + idx * 270
        h = 418 - top_y
        c.card(x, top_y, 250, h, tone=tone)
        c.raw(_draw_xiangxiang(x + 42, top_y + 42, 0.85, prop=prop))
        c.pill(x + 152, top_y + 30, tag, tone=tone, size=11.4, pad_x=8)
        next_y = c.wrapped_text(
            x + 16, top_y + 84, body, max_w=218, size=12, line_h=18, fill=INK
        )
        c.wrapped_text(
            x + 16,
            max(next_y + 6, top_y + h - 54),
            quote,
            max_w=218,
            size=11.2,
            line_h=16.5,
            fill=TONES[tone]["text"],
            weight="600",
        )
        if idx < 2:
            ax = x + 253
            ay = top_y + 22
            c.raw(
                f'<path d="M{ax},{ay} Q{ax + 8},{ay - 18} {ax + 15},{ay - 30}" '
                f'fill="none" stroke="#1F6E4A" stroke-width="2.2" stroke-dasharray="4,3" />'
                f'<polygon points="{ax + 17},{ay - 34} {ax + 10},{ay - 28} {ax + 18},{ay - 25}" fill="#1F6E4A" />'
            )

    c.footer(
        "护眼黄金节奏：单次看屏 ≤ 10 分钟；更多时候印 A4 寻宝卡带去公园和动物园找真家伙！"
    )
    return c


def fig_02_safety_shields() -> SketchCanvas:
    c = SketchCanvas(
        "02-nature-safety-shields",
        860,
        490,
        "户外探索四大自然安全盾牌",
        "记住这 4 条安全红线，把好奇心稳稳装进安全铠甲里",
    )
    items = [
        (
            "红线 1 · 不采不吃野生花果菌",
            "野蘑菇、夹竹桃、水仙鳞茎、紫藤种子都可能有毒！只用眼睛看和相机拍，绝不放嘴里。",
            "red",
            # Mushroom + forbidden ring icon
            (
                '<g transform="translate(88,162)">'
                '<path d="M-20,2 Q0,-26 20,2 Z" fill="#EF4444" stroke="#991B1B" stroke-width="1.8" />'
                '<circle cx="-8" cy="-8" r="3.2" fill="#FFFFFF" /><circle cx="6" cy="-11" r="2.6" fill="#FFFFFF" />'
                '<circle cx="11" cy="-3" r="2.2" fill="#FFFFFF" />'
                '<rect x="-6" y="2" width="12" height="16" rx="4" fill="#FEF3C7" stroke="#92400E" stroke-width="1.5" />'
                '<circle cx="0" cy="-2" r="24" fill="none" stroke="#DC2626" stroke-width="3" />'
                '<line x1="-17" y1="-19" x2="17" y2="15" stroke="#DC2626" stroke-width="3" /></g>'
            ),
        ),
        (
            "红线 2 · 文明观兽不伸手投喂",
            "不翻护栏、不拍打玻璃、不乱喂自带零食，不捅蜂巢，遇到流浪猫狗保持 2 米距离。",
            "coral",
            # Cute paw + fence shield
            (
                '<g transform="translate(494,162)">'
                '<rect x="-22" y="-12" width="44" height="28" rx="6" fill="#FCEAE3" stroke="#C85A32" stroke-width="1.8" />'
                '<line x1="-10" y1="-12" x2="-10" y2="16" stroke="#C85A32" stroke-width="2" />'
                '<line x1="0" y1="-12" x2="0" y2="16" stroke="#C85A32" stroke-width="2" />'
                '<line x1="10" y1="-12" x2="10" y2="16" stroke="#C85A32" stroke-width="2" />'
                '<circle cx="0" cy="2" r="7" fill="#EA580C" /><circle cx="-9" cy="-6" r="3.5" fill="#EA580C" />'
                '<circle cx="9" cy="-6" r="3.5" fill="#EA580C" /></g>'
            ),
        ),
        (
            "红线 3 · 雷雨地震与直视太阳",
            "绝不直视太阳或用望远镜对准太阳；打雷不躲大树下；地震先护头蹲桌下，绝不坐电梯。",
            "blue",
            # Storm cloud + lightning
            (
                '<g transform="translate(88,334)">'
                '<path d="M-20,2 Q-26,2 -26,-4 Q-26,-12 -16,-12 Q-12,-20 -2,-20 Q10,-20 12,-10 Q22,-10 22,-3 Q22,2 16,2 Z" '
                'fill="#93C5FD" stroke="#1E3A8A" stroke-width="1.8" />'
                '<polygon points="0,2 -8,14 -1,14 -5,24 10,9 2,9 6,2" fill="#FACC15" stroke="#B45309" stroke-width="1.3" /></g>'
            ),
        ),
        (
            "红线 4 · 交通盲区与三大急救号",
            "远离大货车/大巴车前后与右侧盲区；过马路牵紧大人；牢记火警 119、急救 120、报警 110。",
            "amber",
            # Warning triangle + 119
            (
                '<g transform="translate(494,334)">'
                '<polygon points="0,-22 24,18 -24,18" fill="#FEF08A" stroke="#B45309" stroke-width="2.2" stroke-linejoin="round" />'
                '<line x1="0" y1="-9" x2="0" y2="5" stroke="#B45309" stroke-width="3.4" stroke-linecap="round" />'
                '<circle cx="0" cy="12" r="2.2" fill="#B45309" /></g>'
            ),
        ),
    ]
    for idx, (title, body, tone, icon_svg) in enumerate(items):
        col = idx % 2
        row = idx // 2
        x = 34 + col * 406
        y = 94 + row * 172
        c.card(x, y, 386, 152, tone=tone)
        c.raw(icon_svg)
        c.pill(x + 228, y + 36, title, tone=tone, size=12, pad_x=10)
        c.wrapped_text(
            x + 100, y + 72, body, max_w=270, size=12.4, line_h=19.5, fill=INK
        )

    c.footer(
        "摸完泥土、落叶和公共护栏后先洗手再吃东西；遇到危险第一时间大声喊爸爸妈妈！"
    )
    return c


def fig_03_mammals_ruler() -> SketchCanvas:
    """Height ruler with cute animal portraits on top of every bar and zero label collision."""
    c = SketchCanvas(
        "03-mammals-size-ruler",
        860,
        490,
        "和 1 米高的想想比一比 · 陆地哺乳动物身高尺",
        "把 100 cm 的想想请进草原里，数字立刻变成看得懂的画面感",
    )
    # Soft scenic meadow & sky backdrop inside stage
    c.raw(
        f'<rect x="34" y="88" width="792" height="348" rx="16" fill="url(#sky-{c.uid})" stroke="#DFD8C8" stroke-width="1.5" />'
        f'<path d="M34,378 Q240,362 460,378 Q660,392 826,374 L826,420 Q826,436 810,436 L50,436 Q34,436 34,420 Z" fill="url(#meadow-{c.uid})" opacity="0.82" />'
        '<circle cx="90" cy="126" r="22" fill="#FEF08A" stroke="#F59E0B" stroke-width="1.8" />'
    )
    bars = [
        ("松鼠", 25, "25cm", "amber", _draw_squirrel),
        ("刺猬", 28, "28cm", "coral", _draw_hedgehog),
        (
            "想想",
            100,
            "1.0m",
            "rose",
            lambda cx, cy, s: _draw_xiangxiang(cx, cy - 4, s * 0.72, "star"),
        ),
        ("大熊猫", 150, "1.5m", "teal", _draw_panda),
        ("东北虎", 280, "2.8m", "purple", _draw_tiger),
        ("亚洲象", 300, "3.0m", "blue", _draw_elephant),
        ("长颈鹿", 500, "5.0m", "green", _draw_giraffe),
    ]
    base_y = 394
    max_h = 205
    # 1m dashed line placed cleanly BEFORE bars, badge pinned on clear far-left above squirrel/hedgehog
    y_1m = base_y - (100 / 500) * max_h
    c.raw(
        f'<line x1="48" y1="{y_1m:.1f}" x2="812" y2="{y_1m:.1f}" stroke="#BE185D" stroke-width="1.6" stroke-dasharray="6,4" />'
    )
    c.pill(145, y_1m - 82, "粉色虚线 = 想想身高 100 cm", tone="rose", size=11, pad_x=9)

    for idx, (name, cm, lbl, tone, draw_fn) in enumerate(bars):
        t = TONES[tone]
        bx = 70 + idx * 106
        bw = 68
        bh = max(14, (cm / 500) * max_h)
        by = base_y - bh
        c.raw(
            f'<rect x="{bx + 3:.1f}" y="{by + 3:.1f}" width="{bw}" height="{bh:.1f}" rx="10" fill="{SHADOW}" opacity="0.55" />'
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw}" height="{bh:.1f}" rx="10" '
            f'fill="{t["fill"]}" stroke="{t["stroke"]}" stroke-width="1.9" />'
        )
        # Cute portrait perched above bar
        cx = bx + bw / 2
        c.raw(draw_fn(cx, by - 22, 0.85))
        c.text(
            cx, by - 54, lbl, size=11.5, weight="700", fill=t["text"], anchor="middle"
        )
        c.text(
            cx, base_y + 22, name, size=12.6, weight="700", fill=INK, anchor="middle"
        )

    c.raw(
        f'<line x1="48" y1="{base_y}" x2="812" y2="{base_y}" stroke="#14532D" stroke-width="2.2" stroke-linecap="round" />'
    )
    c.footer("在「想想的自然博物馆」游乐场里，输入想想真实身高即可动态拖动比身高尺！")
    return c


def fig_04_birds_adaptations() -> SketchCanvas:
    c = SketchCanvas(
        "04-birds-beaks-wings",
        860,
        480,
        "鸟类嘴巴与翅膀的神奇百宝箱",
        "看一眼嘴巴形状，就能猜出这只鸟爱吃什么、住在哪里",
    )
    birds = [
        (
            "帝企鹅",
            "流线鳍状翅",
            "不飞上天，专门在水里像鱼雷一样潜水抓鱼",
            "blue",
            (
                '<g transform="translate(106,178)">'
                '<ellipse cx="0" cy="6" rx="16" ry="22" fill="#1E293B" />'
                '<ellipse cx="0" cy="9" rx="10" ry="16" fill="#FFFFFF" />'
                '<ellipse cx="0" cy="-14" rx="12" ry="11" fill="#1E293B" />'
                '<ellipse cx="-4" cy="-11" rx="3.5" ry="5" fill="#FDE047" />'
                '<polygon points="8,-15 21,-12 9,-9" fill="#F97316" />'
                '<circle cx="4" cy="-16" r="2" fill="#FFFFFF" /><circle cx="4.5" cy="-16" r="1" fill="#0F172A" />'
                '<ellipse cx="-16" cy="6" rx="4.5" ry="13" fill="#1E293B" transform="rotate(14 -16 6)" />'
                '<ellipse cx="16" cy="6" rx="4.5" ry="13" fill="#1E293B" transform="rotate(-14 16 6)" /></g>'
            ),
        ),
        (
            "火烈鸟",
            "下弯滤网嘴",
            "把头倒扣在水里左右过滤小虾，越吃越粉红",
            "rose",
            (
                '<g transform="translate(268,178)">'
                '<line x1="-2" y1="12" x2="-2" y2="30" stroke="#F472B6" stroke-width="2.4" />'
                '<path d="M2,12 L10,20 L0,22" fill="none" stroke="#F472B6" stroke-width="2.2" />'
                '<ellipse cx="0" cy="4" rx="17" ry="11" fill="#F9A8D4" stroke="#BE185D" stroke-width="1.6" />'
                '<path d="M12,0 Q20,-16 8,-22 Q0,-24 0,-18" fill="none" stroke="#F472B6" stroke-width="5" stroke-linecap="round" />'
                '<circle cx="2" cy="-20" r="6" fill="#F9A8D4" stroke="#BE185D" stroke-width="1.4" />'
                '<path d="M-3,-20 Q-12,-20 -13,-12" fill="none" stroke="#1E293B" stroke-width="3.2" stroke-linecap="round" />'
                '<circle cx="1" cy="-21" r="1.4" fill="#1E293B" /></g>'
            ),
        ),
        (
            "猫头鹰",
            "消音大翅膀",
            "大圆脸收集声音，锯齿羽毛夜里飞行零噪音",
            "amber",
            (
                '<g transform="translate(430,178)">'
                '<ellipse cx="0" cy="5" rx="18" ry="21" fill="#B45309" stroke="#78350F" stroke-width="1.7" />'
                '<ellipse cx="0" cy="11" rx="11" ry="12" fill="#FEF3C7" />'
                '<polygon points="-14,-14 -7,-8 -15,-4" fill="#92400E" />'
                '<polygon points="14,-14 7,-8 15,-4" fill="#92400E" />'
                '<circle cx="-7" cy="-5" r="7.5" fill="#FEF9C3" stroke="#78350F" stroke-width="1.5" />'
                '<circle cx="7" cy="-5" r="7.5" fill="#FEF9C3" stroke="#78350F" stroke-width="1.5" />'
                '<circle cx="-7" cy="-5" r="3.4" fill="#1E293B" /><circle cx="-8" cy="-6" r="1.1" fill="#FFFFFF" />'
                '<circle cx="7" cy="-5" r="3.4" fill="#1E293B" /><circle cx="6" cy="-6" r="1.1" fill="#FFFFFF" />'
                '<polygon points="-3,0 3,0 0,5" fill="#F59E0B" /></g>'
            ),
        ),
        (
            "啄木鸟",
            "凿子硬直嘴",
            "抓牢树干咚咚咚啄树皮，用超长舌头钩虫吃",
            "green",
            (
                '<g transform="translate(592,178)">'
                '<rect x="14" y="-22" width="12" height="52" rx="3" fill="#B45309" stroke="#78350F" stroke-width="1.4" />'
                '<ellipse cx="-4" cy="4" rx="11" ry="16" fill="#1E293B" stroke="#0F172A" stroke-width="1.5" transform="rotate(14 -4 4)" />'
                '<ellipse cx="-2" cy="6" rx="6" ry="11" fill="#FFFFFF" transform="rotate(14 -2 6)" />'
                '<circle cx="1" cy="-12" r="8" fill="#FFFFFF" stroke="#1E293B" stroke-width="1.5" />'
                '<path d="M-6,-17 Q2,-24 8,-15 Z" fill="#EF4444" />'
                '<polygon points="8,-14 21,-12 8,-9" fill="#475569" />'
                '<circle cx="3" cy="-13" r="1.7" fill="#0F172A" /></g>'
            ),
        ),
        (
            "蜂鸟",
            "吸管细长嘴",
            "每秒拍翅几十次，能像直升机一样悬停吸花蜜",
            "teal",
            (
                '<g transform="translate(754,178)">'
                '<ellipse cx="-4" cy="4" rx="13" ry="8" fill="#10B981" stroke="#065F46" stroke-width="1.5" transform="rotate(-18 -4 4)" />'
                '<path d="M-6,-2 Q-18,-22 -2,-20 Q4,-10 -2,-2 Z" fill="#6EE7B7" fill-opacity="0.8" stroke="#0F766E" stroke-width="1.2" />'
                '<path d="M-2,-2 Q-8,-24 8,-18 Q10,-8 2,-2 Z" fill="#A7F3D0" fill-opacity="0.8" stroke="#0F766E" stroke-width="1.2" />'
                '<circle cx="6" cy="-4" r="6" fill="#059669" />'
                '<line x1="11" y1="-4" x2="26" y2="-2" stroke="#1E293B" stroke-width="2" stroke-linecap="round" />'
                '<circle cx="8" cy="-5" r="1.3" fill="#FFFFFF" /></g>'
            ),
        ),
    ]
    cw = 152
    for idx, (name, beak, desc, tone, art) in enumerate(birds):
        x = 30 + idx * 162
        c.card(x, 94, cw, 340, tone=tone)
        c.pill(x + cw / 2, 122, name, tone=tone, size=13, pad_x=10)
        c.raw(art)
        c.pill(x + cw / 2, 240, beak, tone=tone, size=11, pad_x=8)
        c.wrapped_text(
            x + 12, 272, desc, max_w=cw - 24, size=11.8, line_h=18.5, fill=INK
        )

    c.footer(
        "鸟类共同特征：全身长羽毛、有翅膀和喙、生蛋孵宝宝；蝙蝠没羽毛且喝奶，是哺乳动物！"
    )
    return c


def fig_05_ocean_zones() -> SketchCanvas:
    c = SketchCanvas(
        "05-ocean-zones",
        860,
        490,
        "潜入大海 · 从阳光浅海到发光深海",
        "海水越深越暗、越凉，住着截然不同的海洋好朋友",
    )
    uid = c.uid
    c.add_def(
        f'<linearGradient id="ocean-depth-{uid}" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#BAE6FD" />'
        '<stop offset="35%" stop-color="#38BDF8" />'
        '<stop offset="70%" stop-color="#1D4ED8" />'
        '<stop offset="100%" stop-color="#0F172A" /></linearGradient>'
    )
    # Scenic ocean container
    c.raw(
        f'<rect x="34" y="88" width="792" height="356" rx="16" fill="url(#ocean-depth-{uid})" stroke="#1E3A8A" stroke-width="1.8" />'
        # Sunbeams penetrating top zone
        '<polygon points="110,88 180,88 140,210 60,210" fill="#FEF08A" opacity="0.22" />'
        '<polygon points="240,88 310,88 260,210 190,210" fill="#FEF08A" opacity="0.16" />'
        # Wave crest + depth dividers
        '<path d="M34,104 Q74,94 114,104 T194,104 T274,104 T354,104 T434,104 T514,104 T594,104 T674,104 T754,104 T826,104" '
        'fill="none" stroke="#FFFFFF" stroke-width="2.5" opacity="0.7" />'
        '<line x1="48" y1="206" x2="812" y2="206" stroke="#FFFFFF" stroke-width="1.3" stroke-dasharray="6,5" opacity="0.55" />'
        '<line x1="48" y1="324" x2="812" y2="324" stroke="#93C5FD" stroke-width="1.3" stroke-dasharray="6,5" opacity="0.5" />'
    )
    # Layer 1 illustrations: Coral + Clownfish + Sea Turtle
    c.raw(
        # Coral
        '<path d="M76,204 L76,174 M76,188 L64,174 M76,182 L88,168" stroke="#FB7185" stroke-width="6" stroke-linecap="round" />'
        # Clownfish
        '<g transform="translate(150,152)"><ellipse cx="0" cy="0" rx="16" ry="10" fill="#FB923C" stroke="#9A3412" stroke-width="1.5" />'
        '<polygon points="-15,0 -25,-8 -25,8" fill="#FB923C" stroke="#9A3412" stroke-width="1.4" />'
        '<rect x="-5" y="-9.5" width="4" height="19" fill="#FFFFFF" /><rect x="5" y="-8.5" width="3.5" height="17" fill="#FFFFFF" />'
        '<circle cx="10" cy="-2" r="2" fill="#0F172A" /></g>'
        # Sea turtle
        '<g transform="translate(242,158)"><ellipse cx="0" cy="0" rx="22" ry="13" fill="#15803D" stroke="#052E16" stroke-width="1.6" />'
        '<circle cx="24" cy="-2" r="7" fill="#4ADE80" stroke="#052E16" stroke-width="1.4" />'
        '<ellipse cx="-4" cy="14" rx="10" ry="4" fill="#4ADE80" transform="rotate(-22 -4 14)" />'
        '<circle cx="26" cy="-4" r="1.6" fill="#0F172A" /></g>'
    )
    # Layer 2 illustrations: Blue Whale + Jellyfish
    c.raw(
        '<g transform="translate(152,266)">'
        '<path d="M-54,6 Q-30,-22 22,-18 Q54,-14 60,4 Q48,18 -14,16 Q-40,16 -54,6 Z" fill="#1E3A8A" stroke="#DBEAFE" stroke-width="1.6" />'
        '<path d="M-52,6 L-72,-6 L-64,6 L-72,18 Z" fill="#1E3A8A" stroke="#DBEAFE" stroke-width="1.4" />'
        '<path d="M-10,16 Q22,18 54,8 Q24,10 -10,10 Z" fill="#93C5FD" />'
        '<circle cx="42" cy="-2" r="2.2" fill="#FFFFFF" /></g>'
        '<g transform="translate(254,264)">'
        '<path d="M-14,0 Q0,-22 14,0 Z" fill="#F472B6" fill-opacity="0.85" stroke="#FDF2F8" stroke-width="1.4" />'
        '<path d="M-8,0 Q-11,14 -6,22 M0,0 Q3,14 -1,24 M8,0 Q11,14 6,22" fill="none" stroke="#FBCFE8" stroke-width="1.8" stroke-linecap="round" /></g>'
    )
    # Layer 3 illustrations: Glowing Anglerfish + Octopus
    c.raw(
        '<g transform="translate(148,384)">'
        '<ellipse cx="0" cy="4" rx="22" ry="15" fill="#312E81" stroke="#A5B4FC" stroke-width="1.5" />'
        '<path d="M8,-8 Q22,-26 32,-10" fill="none" stroke="#A5B4FC" stroke-width="1.6" />'
        '<circle cx="34" cy="-8" r="6" fill="#FEF08A" /><circle cx="34" cy="-8" r="11" fill="#FEF08A" opacity="0.32" />'
        '<circle cx="10" cy="-1" r="2.2" fill="#FFFFFF" /></g>'
        '<g transform="translate(248,386)">'
        '<circle cx="0" cy="-6" r="14" fill="#A855F7" stroke="#F3E8FF" stroke-width="1.4" />'
        '<path d="M-12,4 Q-18,16 -10,20 M-4,6 Q-6,18 0,21 M4,6 Q6,18 12,20 M12,4 Q18,14 16,20" fill="none" stroke="#C084FC" stroke-width="3" stroke-linecap="round" />'
        '<circle cx="-5" cy="-6" r="2" fill="#FFFFFF" /><circle cx="5" cy="-6" r="2" fill="#FFFFFF" /></g>'
    )

    # Right-side readable frosted cards for the 3 zones
    zones = [
        (
            106,
            "浅海阳光带（0–200 米）",
            "阳光照进海水，海草珊瑚长得茂盛：小丑鱼、绿海龟、海星、螃蟹住在这里！",
            "teal",
        ),
        (
            222,
            "中层蔚蓝海（200–1000 米）",
            "海水变暗变凉：蓝鲸、虎鲸、宽吻海豚（上浮换气）与发光水母在这里巡游。",
            "blue",
        ),
        (
            340,
            "深海午夜带（1000 米以下）",
            "终年漆黑寒冷：章鱼、大王乌贼和自带小灯笼的深海鱼用微光交流。",
            "purple",
        ),
    ]
    for y, title, body, tone in zones:
        c.card(312, y, 496, 86, tone=tone, fill_override="#FCFBF7")
        c.pill(428, y + 24, title, tone=tone, size=11.8, pad_x=10)
        c.wrapped_text(328, y + 54, body, max_w=464, size=12, line_h=17.5, fill=INK)

    c.footer(
        "科学小提醒：鲸鱼、海豚、海豹、海狮都用肺呼吸且喂奶，是海洋哺乳动物，不是鱼！"
    )
    return c


def fig_06_reptile_amphibian() -> SketchCanvas:
    c = SketchCanvas(
        "06-reptile-vs-amphibian",
        860,
        470,
        "爬行动物 vs 两栖动物 · 摸皮肤一秒分辨",
        "一个穿干爽鳞甲晒太阳，一个穿湿润薄衣爱池塘",
    )
    # Left card: Reptile (Turtle + warm sun)
    c.card(34, 94, 374, 332, tone="amber")
    c.pill(
        221, 122, "爬行动物（龟 / 鳄 / 蛇 / 蜥蜴）", tone="amber", size=12.4, pad_x=10
    )
    c.raw(
        '<rect x="54" y="144" width="334" height="114" rx="12" fill="#FEF3C7" stroke="#F59E0B" stroke-width="1.2" />'
        '<circle cx="90" cy="172" r="14" fill="#FDE047" stroke="#D97706" stroke-width="1.5" />'
        '<path d="M54,234 Q180,224 388,236 L388,258 L54,258 Z" fill="#FDE68A" />'
        # Cute turtle with patterned shell
        '<g transform="translate(215,216)">'
        '<ellipse cx="-24" cy="12" rx="10" ry="6" fill="#4ADE80" stroke="#14532D" stroke-width="1.5" />'
        '<ellipse cx="22" cy="12" rx="10" ry="6" fill="#4ADE80" stroke="#14532D" stroke-width="1.5" />'
        '<path d="M-36,10 Q-34,-24 0,-24 Q34,-24 36,10 Z" fill="#15803D" stroke="#052E16" stroke-width="2" />'
        '<polygon points="-14,-8 0,-18 14,-8 10,6 -10,6" fill="#22C55E" stroke="#052E16" stroke-width="1.3" />'
        '<circle cx="44" cy="-2" r="11" fill="#86EFAC" stroke="#14532D" stroke-width="1.7" />'
        '<circle cx="47" cy="-4" r="2.2" fill="#0F172A" /><circle cx="46.3" cy="-4.7" r="0.8" fill="#FFFFFF" />'
        '<path d="M44,2 Q48,5 52,2" fill="none" stroke="#14532D" stroke-width="1.5" stroke-linecap="round" /></g>'
    )
    c.wrapped_text(
        56,
        282,
        "• 皮肤干燥，披着硬鳞片或坚硬龟甲\n• 出生就是缩小版成体，全程用肺呼吸\n• 蛋有革质软壳或硬壳，产在沙土或陆地上\n• 爱晒暖暖的太阳帮身体升温",
        max_w=330,
        size=12.4,
        line_h=24,
        fill=INK,
    )

    # Center VS badge
    c.raw(
        '<circle cx="430" cy="256" r="24" fill="#FFFFFF" stroke="#C85A32" stroke-width="2.4" />'
    )
    c.text(430, 263, "VS", size=16, weight="800", fill="#C85A32", anchor="middle")

    # Right card: Amphibian (Cute green frog on lotus leaf + tadpole)
    c.card(452, 94, 374, 332, tone="teal")
    c.pill(639, 122, "两栖动物（青蛙 / 树蛙 / 蟾蜍）", tone="teal", size=12.4, pad_x=10)
    c.raw(
        '<rect x="472" y="144" width="334" height="114" rx="12" fill="#E0F2FE" stroke="#0F766E" stroke-width="1.2" />'
        '<path d="M472,222 Q560,214 640,222 T806,222 L806,258 L472,258 Z" fill="#7DD3FC" opacity="0.65" />'
        '<ellipse cx="628" cy="228" rx="56" ry="13" fill="#4ADE80" stroke="#15803D" stroke-width="1.6" />'
        # Cute frog
        '<g transform="translate(624,204)">'
        '<ellipse cx="0" cy="8" rx="22" ry="15" fill="#22C55E" stroke="#14532D" stroke-width="1.8" />'
        '<ellipse cx="0" cy="11" rx="14" ry="9" fill="#DCFCE7" />'
        '<circle cx="-11" cy="-8" r="8" fill="#22C55E" stroke="#14532D" stroke-width="1.6" />'
        '<circle cx="11" cy="-8" r="8" fill="#22C55E" stroke="#14532D" stroke-width="1.6" />'
        '<circle cx="-11" cy="-8" r="4.5" fill="#FFFFFF" /><circle cx="11" cy="-8" r="4.5" fill="#FFFFFF" />'
        '<circle cx="-10.5" cy="-8" r="2.2" fill="#0F172A" /><circle cx="11.5" cy="-8" r="2.2" fill="#0F172A" />'
        '<path d="M-8,4 Q0,10 8,4" fill="none" stroke="#14532D" stroke-width="1.7" stroke-linecap="round" /></g>'
        # Little tadpole swimming
        '<ellipse cx="732" cy="240" rx="8" ry="5" fill="#1E293B" />'
        '<path d="M740,240 Q750,235 758,242" fill="none" stroke="#1E293B" stroke-width="2.4" stroke-linecap="round" />'
    )
    c.wrapped_text(
        474,
        282,
        "• 皮肤光溜溜、湿润无鳞片（还能辅助呼吸！）\n• 小时候是水里的小蝌蚪（用鳃呼吸）\n• 长大后变身跳上岸，用肺和皮肤呼吸\n• 蛋像果冻一样透明，产在池塘水草里",
        max_w=330,
        size=12.4,
        line_h=24,
        fill=INK,
    )

    c.footer("文明观察：绝不抓青蛙、不捏壁虎尾巴，远远看清蟾蜍耳后腺绝不徒手摸！")
    return c


def fig_07_butterfly_lifecycle() -> SketchCanvas:
    """Richly illustrated 4-stage butterfly metamorphosis + 6-leg bee vs 8-leg spider."""
    c = SketchCanvas(
        "07-butterfly-lifecycle",
        860,
        500,
        "小虫子的魔法变身 · 蝴蝶完全变态四步环",
        "每个阶段画给你看，顺便数腿分清「6 条腿昆虫」与「8 条腿蜘蛛」",
    )
    stages = [
        (
            "① 卵（小珍珠）",
            "菜粉蝶把小米粒大小的卵产在菜叶背面",
            "amber",
            # Green leaf with gleaming pearl eggs
            (
                '<g transform="translate(122,188)">'
                '<path d="M-56,12 Q-18,-26 52,-12 Q24,30 -56,12 Z" fill="#86EFAC" stroke="#15803D" stroke-width="1.8" />'
                '<path d="M-52,11 Q0,-2 48,-11" fill="none" stroke="#15803D" stroke-width="1.4" />'
                '<circle cx="-12" cy="-2" r="5.5" fill="#FEF08A" stroke="#B45309" stroke-width="1.3" />'
                '<circle cx="4" cy="-6" r="5.5" fill="#FEF08A" stroke="#B45309" stroke-width="1.3" />'
                '<circle cx="14" cy="4" r="5" fill="#FEF08A" stroke="#B45309" stroke-width="1.3" />'
                '<circle cx="-14" cy="-4" r="1.5" fill="#FFFFFF" /><circle cx="2" cy="-8" r="1.5" fill="#FFFFFF" /></g>'
            ),
        ),
        (
            "② 幼虫（毛毛虫）",
            "大口啃嫩叶，边吃边蜕皮慢慢长大",
            "green",
            # Plump smiling segmented green caterpillar
            (
                '<g transform="translate(326,192)">'
                '<circle cx="-38" cy="6" r="10" fill="#86EFAC" stroke="#15803D" stroke-width="1.6" />'
                '<circle cx="-22" cy="2" r="11" fill="#4ADE80" stroke="#15803D" stroke-width="1.6" />'
                '<circle cx="-4" cy="6" r="11" fill="#86EFAC" stroke="#15803D" stroke-width="1.6" />'
                '<circle cx="14" cy="1" r="11.5" fill="#4ADE80" stroke="#15803D" stroke-width="1.6" />'
                '<circle cx="32" cy="-2" r="13" fill="#22C55E" stroke="#14532D" stroke-width="1.8" />'
                '<path d="M28,-14 Q24,-24 20,-24 M36,-14 Q40,-24 44,-24" fill="none" stroke="#14532D" stroke-width="1.6" stroke-linecap="round" />'
                '<circle cx="28" cy="-4" r="2" fill="#0F172A" /><circle cx="37" cy="-4" r="2" fill="#0F172A" />'
                '<path d="M29,2 Q33,6 37,2" fill="none" stroke="#14532D" stroke-width="1.5" stroke-linecap="round" /></g>'
            ),
        ),
        (
            "③ 蛹（魔法睡袋）",
            "挂在枝叶上安静休眠，身体在里面重组",
            "purple",
            # Branch + jade-green chrysalis with gold dots
            (
                '<g transform="translate(532,188)">'
                '<path d="M-56,-22 Q0,-30 56,-18" fill="none" stroke="#78350F" stroke-width="4.5" stroke-linecap="round" />'
                '<line x1="0" y1="-24" x2="0" y2="-10" stroke="#6D28D9" stroke-width="2" />'
                '<path d="M0,-12 Q18,-4 14,18 Q6,34 0,36 Q-6,34 -14,18 Q-18,-4 0,-12 Z" fill="#A7F3D0" stroke="#0F766E" stroke-width="1.9" />'
                '<path d="M-12,4 Q0,9 12,4 M-10,16 Q0,20 10,16" fill="none" stroke="#0F766E" stroke-width="1.2" opacity="0.6" />'
                '<circle cx="-5" cy="1" r="2.2" fill="#F59E0B" /><circle cx="5" cy="1" r="2.2" fill="#F59E0B" /><circle cx="0" cy="10" r="2.2" fill="#F59E0B" /></g>'
            ),
        ),
        (
            "④ 成虫（彩蝴蝶）",
            "破蛹而出晒干翅膀，吸花蜜、帮花传粉",
            "rose",
            # Colorful twin-wing butterfly
            (
                '<g transform="translate(736,190)">'
                '<path d="M-3,-2 Q-38,-34 -44,-6 Q-44,12 -6,6 Z" fill="#F472B6" stroke="#831843" stroke-width="1.8" />'
                '<path d="M3,-2 Q38,-34 44,-6 Q44,12 6,6 Z" fill="#F472B6" stroke="#831843" stroke-width="1.8" />'
                '<path d="M-3,6 Q-32,12 -26,28 Q-12,34 -3,16 Z" fill="#FDE047" stroke="#831843" stroke-width="1.6" />'
                '<path d="M3,6 Q32,12 26,28 Q12,34 3,16 Z" fill="#FDE047" stroke="#831843" stroke-width="1.6" />'
                '<circle cx="-24" cy="-8" r="5" fill="#FEF08A" /><circle cx="24" cy="-8" r="5" fill="#FEF08A" />'
                '<ellipse cx="0" cy="6" rx="4" ry="18" fill="#2B2D42" />'
                '<path d="M-2,-11 Q-10,-26 -16,-24 M2,-11 Q10,-26 16,-24" fill="none" stroke="#2B2D42" stroke-width="1.5" stroke-linecap="round" /></g>'
            ),
        ),
    ]
    cw = 186
    for idx, (tag, desc, tone, art) in enumerate(stages):
        x = 30 + idx * 204
        c.card(x, 92, cw, 232, tone=tone)
        c.pill(x + cw / 2, 118, tag, tone=tone, size=11.8, pad_x=9)
        c.raw(art)
        c.wrapped_text(x + 14, 260, desc, max_w=cw - 28, size=11.8, line_h=18, fill=INK)
        if idx < 3:
            ax = x + cw + 3
            c.raw(
                f'<line x1="{ax}" y1="204" x2="{ax + 12}" y2="204" stroke="#1F6E4A" stroke-width="2.4" />'
                f'<polygon points="{ax + 15},204 {ax + 9},199 {ax + 9},209" fill="#1F6E4A" />'
            )

    # Bottom 6-leg insect vs 8-leg spider visual comparison
    c.card(30, 344, 800, 118, tone="blue")
    c.pill(144, 368, "数腿识昆虫小秘诀", tone="blue", size=12, pad_x=10)
    # 6-leg bee icon on left
    c.raw(
        '<g transform="translate(88,422)">'
        '<ellipse cx="-4" cy="-14" rx="10" ry="6" fill="#E0F2FE" stroke="#2563EB" stroke-width="1.2" transform="rotate(-20 -4 -14)" />'
        '<ellipse cx="6" cy="-14" rx="10" ry="6" fill="#E0F2FE" stroke="#2563EB" stroke-width="1.2" transform="rotate(20 6 -14)" />'
        '<ellipse cx="0" cy="0" rx="18" ry="11" fill="#FACC15" stroke="#78350F" stroke-width="1.6" />'
        '<line x1="-5" y1="-10" x2="-5" y2="10" stroke="#1E293B" stroke-width="3.2" />'
        '<line x1="5" y1="-10" x2="5" y2="10" stroke="#1E293B" stroke-width="3.2" />'
        '<path d="M-10,10 L-13,18 M0,11 L0,19 M10,10 L13,18" stroke="#1E293B" stroke-width="1.6" stroke-linecap="round" /></g>'
    )
    c.wrapped_text(
        128,
        396,
        "昆虫（蜜蜂/蝴蝶/瓢虫/蚂蚁/螳螂）：\n身体分头胸腹 3 段 · 6 条腿 + 1 对触角 ✓",
        max_w=278,
        size=12,
        line_h=20,
        fill=INK,
    )
    # 8-leg spider icon on right
    c.raw(
        '<g transform="translate(466,418)">'
        '<circle cx="0" cy="4" r="11" fill="#475569" stroke="#0F172A" stroke-width="1.5" />'
        '<circle cx="0" cy="-9" r="7" fill="#334155" stroke="#0F172A" stroke-width="1.5" />'
        '<path d="M-7,-8 L-22,-16 M-8,-2 L-24,-4 M-8,4 L-24,8 M-7,10 L-20,18 '
        'M7,-8 L22,-16 M8,-2 L24,-4 M8,4 L24,8 M7,10 L20,18" '
        'fill="none" stroke="#0F172A" stroke-width="1.6" stroke-linecap="round" /></g>'
    )
    c.wrapped_text(
        504,
        396,
        "蜘蛛（园蛛）：身体只分 2 段、\n长 8 条腿、无触角 → 蛛形纲，不是昆虫！",
        max_w=310,
        size=12,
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
        476,
        "恐龙时代时间轴 & 谁才算真正的恐龙？",
        "中生代横跨约 1.86 亿年 · 记住：天空飞的翼龙与海里游的沧龙都不是恐龙！",
    )
    # Prehistoric scenic timeline ribbon
    c.card(34, 92, 792, 168, tone="green")
    c.raw(
        '<path d="M48,224 Q200,204 420,222 Q640,238 812,216 L812,250 L48,250 Z" fill="#DCFCE7" opacity="0.85" />'
        # Little volcano in far distance
        '<polygon points="710,218 746,158 782,218" fill="#A8A29E" stroke="#57534E" stroke-width="1.6" />'
        '<path d="M740,168 L746,158 L752,168 Q746,174 740,168 Z" fill="#FB923C" />'
        '<circle cx="752" cy="144" r="9" fill="#E2E8F0" /><circle cx="766" cy="134" r="11" fill="#E2E8F0" />'
    )
    eras = [
        (
            "三叠纪（约 2.5–2.0 亿年前）",
            "第一批早期恐龙登场，体型还比较苗条轻巧",
            "amber",
            54,
        ),
        (
            "侏罗纪（约 2.0–1.45 亿年前）",
            "腕龙、剑龙等巨型草食恐龙称霸茂密蕨类森林",
            "green",
            286,
        ),
        (
            "白垩纪（约 1.45–0.66 亿年前）",
            "霸王龙、三角龙、甲龙、副栉龙与羽毛迅猛龙全明星时代",
            "coral",
            518,
        ),
    ]
    for title, desc, tone, x in eras:
        c.pill(x + 106, 122, title, tone=tone, size=11, pad_x=8)
        c.wrapped_text(x + 6, 152, desc, max_w=204, size=11.8, line_h=18, fill=INK)
        if x < 500:
            c.raw(
                f'<line x1="{x + 216}" y1="122" x2="{x + 228}" y2="122" stroke="#1F6E4A" stroke-width="2" />'
                f'<polygon points="{x + 231},122 {x + 225},118 {x + 225},126" fill="#1F6E4A" />'
            )

    # Bottom split: True Dinosaurs vs Pterosaurs
    c.card(34, 278, 386, 158, tone="amber")
    c.pill(160, 304, "✓ 真正的恐龙（陆地直立行走）", tone="amber", size=12, pad_x=10)
    c.wrapped_text(
        52,
        336,
        "• 四肢像柱子一样笔直撑在身体正下方\n• 全部生活在陆地上（霸王龙/三角龙/剑龙/腕龙/甲龙/副栉龙/迅猛龙）\n• 今天的鸟类就是小型羽毛恐龙的后代！",
        max_w=352,
        size=12,
        line_h=20,
        fill=INK,
    )

    c.card(440, 278, 386, 158, tone="red")
    c.pill(586, 304, "✗ 翼龙不是恐龙！（飞行爬行动物）", tone="red", size=12, pad_x=10)
    c.wrapped_text(
        458,
        336,
        "• 无齿翼龙属于「翼龙目」，靠超长第 4 根手指撑起皮膜滑翔\n• 沧龙、蛇颈龙则是海生爬行动物，同样不是恐龙\n• 在博物馆详情卡可一键查看 8 幅博物馆级彩色复原画！",
        max_w=352,
        size=12,
        line_h=20,
        fill=INK,
    )
    c.footer(
        "带想想去自然博物馆时，记得先看化石骨架，再点开手机里的「彩色复原画」对比！"
    )
    return c


def fig_09_tree_leaves() -> SketchCanvas:
    """Botanical specimen cards with detailed realistic leaf silhouettes & veins."""
    c = SketchCanvas(
        "09-tree-leaf-shapes",
        860,
        480,
        "小区公园落叶收藏卡 · 4 种最好认的树叶",
        "只捡地上的落叶不摘活枝，看叶片轮廓和叶脉就能喊出大树名字",
    )
    leaves = [
        (
            "银杏 · 金黄小扇子",
            "扇形叶片中间常有小缺口，放射状平行细脉，秋天变满树金黄",
            "amber",
            # Ginkgo golden fan with radiating veins
            (
                '<g transform="translate(128,204)">'
                '<path d="M0,44 L0,16" stroke="#92400E" stroke-width="3" stroke-linecap="round" />'
                '<path d="M0,18 C-34,10 -46,-16 -36,-32 C-22,-42 -6,-34 -2,-22 C0,-34 18,-44 36,-32 C46,-16 34,10 0,18 Z" '
                'fill="#FACC15" stroke="#B45309" stroke-width="2" />'
                '<path d="M0,16 L-24,-24 M0,16 L-12,-28 M0,16 L12,-28 M0,16 L24,-24" stroke="#B45309" stroke-width="1.1" opacity="0.6" /></g>'
            ),
        ),
        (
            "红枫 · 火焰小手掌",
            "5–7 裂掌状叶片像伸开的小手，秋风降温后染成绚丽绯红",
            "coral",
            # Five-lobed red maple palm leaf
            (
                '<g transform="translate(332,204)">'
                '<path d="M0,44 L0,16" stroke="#7C2D12" stroke-width="3" stroke-linecap="round" />'
                '<path d="M0,18 L-28,16 L-20,4 L-40,-8 L-16,-10 L-22,-32 L-6,-18 L0,-40 L6,-18 L22,-32 L16,-10 L40,-8 L20,4 L28,16 Z" '
                'fill="#F87171" stroke="#991B1B" stroke-width="1.9" stroke-linejoin="round" />'
                '<path d="M0,16 L0,-32 M0,10 L-28,-6 M0,10 L28,-6 M0,14 L-18,12 M0,14 L18,12" stroke="#7F1D1D" stroke-width="1.2" opacity="0.65" /></g>'
            ),
        ),
        (
            "垂柳 · 细长绿丝带",
            "叶片狭长如柳叶眉，枝条柔柔垂向水面，春风一吹轻轻摇摆",
            "green",
            # Graceful weeping willow branch + slender leaves
            (
                '<g transform="translate(534,202)">'
                '<path d="M-24,-34 Q6,-6 14,42" fill="none" stroke="#15803D" stroke-width="2.4" stroke-linecap="round" />'
                '<path d="M-12,-22 Q-38,-8 -32,12 Q-12,4 -12,-22 Z" fill="#4ADE80" stroke="#14532D" stroke-width="1.5" />'
                '<path d="M-2,-8 Q28,-20 34,-2 Q14,8 -2,-8 Z" fill="#86EFAC" stroke="#14532D" stroke-width="1.5" />'
                '<path d="M4,8 Q-26,18 -20,38 Q0,30 4,8 Z" fill="#4ADE80" stroke="#14532D" stroke-width="1.5" />'
                '<path d="M10,16 Q34,12 36,30 Q18,34 10,16 Z" fill="#86EFAC" stroke="#14532D" stroke-width="1.5" /></g>'
            ),
        ),
        (
            "松树 · 针状小刺猬",
            "针形叶片表面覆蜡减少失水，所以寒冬依然常绿，还会结松果",
            "teal",
            # Pine needles bundle + pinecone
            (
                '<g transform="translate(736,204)">'
                '<path d="M-4,24 L-32,-22 M-2,24 L-18,-30 M0,24 L0,-34 M2,24 L18,-30 M4,24 L32,-22 M-4,24 L-38,-4 M4,24 L38,-4" '
                'stroke="#0F766E" stroke-width="2.6" stroke-linecap="round" />'
                '<ellipse cx="16" cy="24" rx="11" ry="15" fill="#B45309" stroke="#78350F" stroke-width="1.6" transform="rotate(24 16 24)" />'
                '<path d="M10,18 L22,22 M8,24 L20,28 M12,12 L22,16" stroke="#FEF3C7" stroke-width="1.1" opacity="0.65" /></g>'
            ),
        ),
    ]
    cw = 186
    for idx, (title, desc, tone, art) in enumerate(leaves):
        x = 30 + idx * 204
        c.card(x, 94, cw, 342, tone=tone)
        c.pill(x + cw / 2, 122, title, tone=tone, size=11.6, pad_x=8)
        c.raw(art)
        c.wrapped_text(x + 14, 286, desc, max_w=cw - 28, size=12, line_h=19, fill=INK)

    c.footer(
        "无屏拓印玩法：在博物馆「A4 无屏打印」印出树叶拓印页，把落叶垫纸背用蜡笔涂出叶脉！"
    )
    return c


def fig_10_market_plant_parts() -> SketchCanvas:
    c = SketchCanvas(
        "10-market-plant-parts",
        860,
        490,
        "菜市场里的植物解剖课 · 我们到底在吃哪一格？",
        "一株完整的植物有 6 大器官，每天餐桌都在和它们见面",
    )
    # Left full anatomy plant illustration
    c.card(34, 92, 266, 356, tone="green")
    c.raw(
        # Sky & soil layers inside specimen box
        '<rect x="46" y="104" width="242" height="226" rx="10" fill="#F0FDF4" />'
        '<rect x="46" y="330" width="242" height="104" rx="10" fill="#FDE68A" opacity="0.65" />'
        '<line x1="46" y1="330" x2="288" y2="330" stroke="#92400E" stroke-width="2" stroke-dasharray="5,4" />'
        # Roots underground
        '<path d="M167,330 L167,384 M167,344 L132,374 M167,352 L202,378 M167,366 L146,406 M167,368 L188,408" '
        'fill="none" stroke="#92400E" stroke-width="3.2" stroke-linecap="round" />'
        # Sturdy stem
        '<line x1="167" y1="330" x2="167" y2="160" stroke="#15803D" stroke-width="7" stroke-linecap="round" />'
        # Lush leaves
        '<path d="M164,264 Q108,242 96,268 Q116,294 164,274 Z" fill="#4ADE80" stroke="#14532D" stroke-width="1.8" />'
        '<path d="M170,248 Q226,226 238,252 Q218,278 170,258 Z" fill="#4ADE80" stroke="#14532D" stroke-width="1.8" />'
        # Tomato fruit hanging
        '<circle cx="128" cy="212" r="18" fill="#EF4444" stroke="#991B1B" stroke-width="1.8" />'
        '<path d="M122,195 L128,200 L134,195" fill="none" stroke="#15803D" stroke-width="2.2" />'
        '<circle cx="122" cy="208" r="3" fill="#FCA5A5" opacity="0.8" />'
        # Blooming flower on top
        '<g transform="translate(167,148)">'
        '<circle cx="0" cy="-14" r="9" fill="#FDE047" stroke="#B45309" stroke-width="1.4" />'
        '<circle cx="14" cy="-4" r="9" fill="#FDE047" stroke="#B45309" stroke-width="1.4" />'
        '<circle cx="9" cy="11" r="9" fill="#FDE047" stroke="#B45309" stroke-width="1.4" />'
        '<circle cx="-9" cy="11" r="9" fill="#FDE047" stroke="#B45309" stroke-width="1.4" />'
        '<circle cx="-14" cy="-4" r="9" fill="#FDE047" stroke="#B45309" stroke-width="1.4" />'
        '<circle cx="0" cy="0" r="8" fill="#F97316" /></g>'
    )
    c.text(
        167,
        424,
        "一株完整的开花植物",
        size=12,
        weight="700",
        fill="#78350F",
        anchor="middle",
    )

    # Right 6 organ cards
    organs = [
        ("① 吃「根」", "胡萝卜、红薯、白萝卜（埋土里吸水分和养料）", "coral"),
        ("② 吃「茎」", "土豆（块茎）、莲藕（地下茎）、竹笋、洋葱", "amber"),
        ("③ 吃「叶」", "大白菜、菠菜（晒太阳做光合作用）", "green"),
        ("④ 吃「花」", "西兰花、花椰菜（其实是密密麻麻的小花蕾！）", "teal"),
        ("⑤ 吃「果」", "番茄、黄瓜、茄子、苹果、西瓜（藏着种子）", "rose"),
        ("⑥ 吃「籽」", "玉米粒、豌豆、花生、板栗（下一代小宝宝）", "purple"),
    ]
    for idx, (tag, desc, tone) in enumerate(organs):
        col = idx % 2
        row = idx // 2
        x = 320 + col * 258
        y = 92 + row * 124
        c.card(x, y, 246, 108, tone=tone)
        c.pill(x + 68, y + 26, tag, tone=tone, size=11.8, pad_x=10)
        c.wrapped_text(x + 14, y + 58, desc, max_w=218, size=11.8, line_h=18, fill=INK)

    c.footer("菜市场互动：买土豆和红薯回家时，让想想猜猜「谁是根、谁是地下茎」！")
    return c


def fig_11_weird_plants() -> SketchCanvas:
    c = SketchCanvas(
        "11-weird-plants-crops",
        860,
        476,
        "奇异植物超能力 & 餐桌上的金黄粮食",
        "有的植物会设陷阱抓小虫、有的存满一肚子水、有的养活全世界",
    )
    items = [
        (
            "捕蝇草 · 小夹子",
            "叶片内有感应毛，小虫连续碰到两次，半秒合拢消化补养分",
            "rose",
            (
                '<g transform="translate(128,200)">'
                '<line x1="0" y1="36" x2="0" y2="10" stroke="#15803D" stroke-width="5" stroke-linecap="round" />'
                '<path d="M-28,6 Q-14,-24 0,-4 Q14,-24 28,6 Q0,22 -28,6 Z" fill="#4ADE80" stroke="#14532D" stroke-width="1.8" />'
                '<path d="M-20,6 Q-10,-12 0,0 Q10,-12 20,6 Q0,14 -20,6 Z" fill="#FB7185" />'
                '<path d="M-26,-2 L-32,-10 M-18,-10 L-22,-18 M18,-10 L22,-18 M26,-2 L32,-10" stroke="#14532D" stroke-width="1.8" stroke-linecap="round" /></g>'
            ),
        ),
        (
            "仙人掌 · 沙漠水壶",
            "把叶子变成细刺减少蒸发，胖胖绿茎储存雨水还能开花",
            "green",
            (
                '<g transform="translate(332,202)">'
                '<rect x="-12" y="-26" width="24" height="62" rx="12" fill="#22C55E" stroke="#14532D" stroke-width="1.8" />'
                '<path d="M-12,6 L-26,6 Q-32,6 -32,-4 L-32,-12" fill="none" stroke="#22C55E" stroke-width="12" stroke-linecap="round" />'
                '<path d="M12,-4 L26,-4 Q32,-4 32,-14 L32,-18" fill="none" stroke="#22C55E" stroke-width="12" stroke-linecap="round" />'
                '<circle cx="0" cy="-30" r="6" fill="#FDE047" stroke="#B45309" stroke-width="1.3" /></g>'
            ),
        ),
        (
            "水稻 · 低头金稻穗",
            "长在水田里，成熟谷粒沉甸甸压弯腰，脱壳变香喷喷大米饭",
            "amber",
            (
                '<g transform="translate(534,202)">'
                '<path d="M-8,38 Q-6,0 16,-24" fill="none" stroke="#B45309" stroke-width="3" stroke-linecap="round" />'
                '<ellipse cx="4" cy="-14" rx="5" ry="9" fill="#FACC15" stroke="#B45309" stroke-width="1.2" transform="rotate(-30 4 -14)" />'
                '<ellipse cx="14" cy="-22" rx="5" ry="9" fill="#FDE047" stroke="#B45309" stroke-width="1.2" transform="rotate(20 14 -22)" />'
                '<ellipse cx="22" cy="-12" rx="5" ry="9" fill="#FACC15" stroke="#B45309" stroke-width="1.2" transform="rotate(55 22 -12)" />'
                '<ellipse cx="24" cy="2" rx="5" ry="9" fill="#FDE047" stroke="#B45309" stroke-width="1.2" transform="rotate(75 24 2)" /></g>'
            ),
        ),
        (
            "小麦 · 长胡须麦穗",
            "长在旱田里，挺直麦穗带着长长麦芒，磨成面粉做馒头面条",
            "coral",
            (
                '<g transform="translate(736,202)">'
                '<line x1="0" y1="38" x2="0" y2="-24" stroke="#B45309" stroke-width="3" stroke-linecap="round" />'
                '<ellipse cx="-7" cy="4" rx="5" ry="8" fill="#FBBF24" stroke="#92400E" stroke-width="1.2" transform="rotate(-25 -7 4)" />'
                '<ellipse cx="7" cy="4" rx="5" ry="8" fill="#FBBF24" stroke="#92400E" stroke-width="1.2" transform="rotate(25 7 4)" />'
                '<ellipse cx="-7" cy="-10" rx="5" ry="8" fill="#FDE047" stroke="#92400E" stroke-width="1.2" transform="rotate(-25 -7 -10)" />'
                '<ellipse cx="7" cy="-10" rx="5" ry="8" fill="#FDE047" stroke="#92400E" stroke-width="1.2" transform="rotate(25 7 -10)" />'
                '<path d="M-7,-18 L-14,-34 M0,-24 L0,-38 M7,-18 L14,-34" stroke="#92400E" stroke-width="1.4" stroke-linecap="round" /></g>'
            ),
        ),
    ]
    cw = 186
    for idx, (title, desc, tone, art) in enumerate(items):
        x = 30 + idx * 204
        c.card(x, 94, cw, 338, tone=tone)
        c.pill(x + cw / 2, 122, title, tone=tone, size=11.6, pad_x=8)
        c.raw(art)
        c.wrapped_text(x + 14, 276, desc, max_w=cw - 28, size=11.8, line_h=19, fill=INK)

    c.footer(
        "珍惜粮食小约定：看看今天碗里的米饭和馒头，知道它们都来自农民伯伯的阳光田野！"
    )
    return c


def fig_12_fungi_not_plants() -> SketchCanvas:
    c = SketchCanvas(
        "12-fungi-not-plants",
        860,
        470,
        "蘑菇不是植物 · 森林里的真菌分解师",
        "没有叶绿素、不晒太阳自己造食物，却把落叶变成滋养大树的沃土",
    )
    # Left scenic mushroom + underground mycelium illustration
    c.card(34, 92, 412, 336, tone="purple")
    c.raw(
        '<rect x="48" y="106" width="384" height="196" rx="12" fill="#F0FDF4" />'
        '<rect x="48" y="302" width="384" height="114" rx="12" fill="#E7D8C9" />'
        '<line x1="48" y1="302" x2="432" y2="302" stroke="#78350F" stroke-width="2" />'
        # Underground glowing white mycelium web
        '<path d="M168,302 Q150,342 104,368 M168,302 Q196,348 260,364 M168,332 Q232,336 308,302 '
        'M130,354 Q178,384 236,396 M260,364 Q316,386 382,360 M308,302 Q338,342 368,392" '
        'fill="none" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" opacity="0.9" />'
        # Big edible shiitake mushroom
        '<rect x="150" y="218" width="36" height="84" rx="12" fill="#FEF3C7" stroke="#78350F" stroke-width="2" />'
        '<path d="M98,224 Q168,144 238,224 Z" fill="#92400E" stroke="#451A03" stroke-width="2.2" />'
        '<ellipse cx="168" cy="224" rx="68" ry="12" fill="#FDE68A" stroke="#78350F" stroke-width="1.5" />'
        # Small bright red spotted toxic mushroom
        '<rect x="296" y="244" width="22" height="58" rx="8" fill="#FFFFFF" stroke="#991B1B" stroke-width="1.8" />'
        '<path d="M266,248 Q307,196 348,248 Z" fill="#EF4444" stroke="#991B1B" stroke-width="2" />'
        '<circle cx="290" cy="232" r="5" fill="#FFFFFF" /><circle cx="312" cy="220" r="5.5" fill="#FFFFFF" />'
        '<circle cx="328" cy="236" r="4.5" fill="#FFFFFF" />'
    )
    c.pill(168, 134, "地上蘑菇伞（子实体）", tone="purple", size=11.5, pad_x=9)
    c.pill(
        240, 396, "地下白色菌丝网（分解枯叶归还营养）", tone="amber", size=11.2, pad_x=9
    )

    # Right knowledge + safety panel
    c.card(464, 92, 362, 162, tone="teal")
    c.pill(604, 118, "真菌 vs 植物三大不同", tone="teal", size=12, pad_x=10)
    c.wrapped_text(
        482,
        150,
        "1. 植物靠绿叶晒太阳造营养；蘑菇没叶绿素，靠菌丝分解枯木落叶\n2. 蘑菇用肉眼难见的「孢子」繁殖，不结种子\n3. 苔藓和蕨类属于孢子植物，爱住潮湿阴凉处",
        max_w=326,
        size=12,
        line_h=20,
        fill=INK,
    )

    c.card(464, 270, 362, 158, tone="red")
    c.pill(604, 296, "铁律：野蘑菇一律不采不吃！", tone="red", size=12, pad_x=10)
    c.wrapped_text(
        482,
        328,
        "• 绝不相信「颜色朴素就没毒」「虫吃过就没毒」等谣言\n• 很多致命剧毒鹅膏菌通体雪白朴素\n• 餐桌只吃超市/菜场正规人工栽培的香菇、金针菇、木耳！",
        max_w=326,
        size=12,
        line_h=20,
        fill="#991B1B",
        weight="600",
    )
    c.footer("野外偶遇漂亮蘑菇，蹲下来和想想用放大镜远远看、拍张照留念就好！")
    return c


def fig_13_water_cycle() -> SketchCanvas:
    """Full scenic watercolor landscape illustrating the Earth water cycle."""
    c = SketchCanvas(
        "13-water-cycle-weather",
        860,
        490,
        "小水滴的地球大旅行 · 水循环全景绘本",
        "晒太阳变隐形水汽 → 飞上高空抱团成云 → 落下雨雪 → 顺着江河回家",
    )
    uid = c.uid
    # Full scenic canvas
    c.raw(
        f'<rect x="34" y="88" width="792" height="356" rx="16" fill="url(#sky-{uid})" stroke="#93C5FD" stroke-width="1.8" />'
        # Glowing Sun top-left
        f'<circle cx="116" cy="146" r="46" fill="url(#sun-glow-{uid})" />'
        '<circle cx="116" cy="146" r="24" fill="#FDE047" stroke="#D97706" stroke-width="2" />'
        # Distant mountains right
        '<polygon points="480,388 610,204 744,388" fill="#86EFAC" stroke="#15803D" stroke-width="2" />'
        '<polygon points="620,388 730,224 826,388" fill="#4ADE80" stroke="#15803D" stroke-width="2" />'
        # Snow cap on tall peak
        '<polygon points="610,204 574,254 596,246 610,260 624,246 646,254" fill="#FFFFFF" />'
        # Winding river from mountain to ocean
        '<path d="M584,320 Q536,348 518,382 L456,382 Q498,342 560,316 Z" fill="#38BDF8" />'
        # Ocean bottom-left
        '<path d="M34,376 Q140,362 246,376 T484,376 L484,428 Q484,444 468,444 L50,444 Q34,444 34,428 Z" '
        'fill="#38BDF8" stroke="#0284C7" stroke-width="1.8" />'
        '<path d="M484,376 L826,376 L826,428 Q826,444 810,444 L484,444 Z" fill="#BBF7D0" />'
        # Fluffy clouds top-center & top-right
        '<g transform="translate(366,154)">'
        '<path d="M-54,14 Q-68,14 -68,0 Q-68,-16 -46,-16 Q-36,-34 -12,-34 Q16,-34 22,-14 Q44,-16 48,0 Q52,14 36,14 Z" '
        'fill="#FFFFFF" stroke="#64748B" stroke-width="2" /></g>'
        '<g transform="translate(612,148)">'
        '<path d="M-52,14 Q-64,14 -64,0 Q-64,-16 -42,-16 Q-34,-34 -10,-34 Q16,-34 22,-14 Q42,-16 46,0 Q50,14 34,14 Z" '
        'fill="#CBD5E1" stroke="#475569" stroke-width="2" /></g>'
        # Rising evaporation wavy arrows
        '<path d="M168,354 Q158,324 172,294 T168,236" fill="none" stroke="#F59E0B" stroke-width="3" stroke-dasharray="6,4" />'
        '<polygon points="168,224 161,238 175,238" fill="#F59E0B" />'
        '<path d="M226,354 Q216,324 230,294 T226,236" fill="none" stroke="#F59E0B" stroke-width="3" stroke-dasharray="6,4" />'
        '<polygon points="226,224 219,238 233,238" fill="#F59E0B" />'
        # Wind blowing cloud right
        '<path d="M438,148 L526,148" fill="none" stroke="#2563EB" stroke-width="2.6" stroke-dasharray="6,4" />'
        '<polygon points="538,148 524,141 524,155" fill="#2563EB" />'
        # Raindrops falling
        '<path d="M578,176 L572,196 M604,178 L598,198 M630,176 L624,196 M654,180 L648,200" '
        'stroke="#2563EB" stroke-width="3.2" stroke-linecap="round" />'
    )
    # 4 clean non-overlapping pill badges
    c.pill(196, 206, "① 太阳晒热 → 蒸发上升", tone="amber", size=11.5, pad_x=9)
    c.pill(366, 154, "② 遇冷抱团 → 变成云", tone="blue", size=11.5, pad_x=9)
    c.pill(612, 146, "③ 太重掉下 → 下雨下雪", tone="purple", size=11.5, pad_x=9)
    c.pill(650, 412, "④ 汇成小溪江河 → 流回大海", tone="teal", size=11.5, pad_x=9)
    c.pill(156, 412, "海洋与湖泊蓄水池", tone="blue", size=11.5, pad_x=9)
    c.footer("顺手在厨房烧开水盖锅盖观察水珠：家里一分钟就能演示完整的微型水循环！")
    return c


def fig_14_solar_system() -> SketchCanvas:
    """Deep-space nebula starry canvas with glowing Sun and 8 textured planets."""
    c = SketchCanvas(
        "14-solar-system-parade",
        860,
        490,
        "太阳系大家庭 · 八大行星排队大游行",
        "太阳在中间稳稳拉住大家 · 记住：月亮自己不发光，只是反射太阳光！",
    )
    uid = c.uid
    c.add_def(
        f'<clipPath id="space-clip-{uid}"><rect x="34" y="88" width="792" height="348" rx="16" /></clipPath>'
    )
    # Deep starry sky stage
    c.raw(
        f'<rect x="34" y="88" width="792" height="348" rx="16" fill="url(#space-{uid})" stroke="#312E81" stroke-width="2" />'
    )
    # Twinkling deterministic stars
    srng = _rng("solar-stars-v2")
    for _ in range(44):
        sx = srng.uniform(50, 810)
        sy = srng.uniform(102, 422)
        sr = srng.uniform(0.9, 2.2)
        c.raw(
            f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{sr:.1f}" fill="#FEF9C3" opacity="{srng.uniform(0.35, 0.95):.2f}" />'
        )
    # Glowing Sun clipped cleanly inside space stage
    c.raw(
        f'<g clip-path="url(#space-clip-{uid})">'
        f'<circle cx="96" cy="256" r="74" fill="url(#sun-glow-{uid})" />'
        '<circle cx="96" cy="256" r="42" fill="#FDE047" stroke="#F59E0B" stroke-width="3" /></g>'
    )
    c.text(96, 261, "太阳", size=15, weight="800", fill="#7C2D12", anchor="middle")

    # Subtle orbital guide arc
    c.raw(
        '<path d="M168,256 Q480,224 794,256" fill="none" stroke="#64748B" stroke-width="1.2" stroke-dasharray="5,6" opacity="0.55" />'
    )

    planets = [
        ("水星", "最小跑最快", 184, 254, 11, "#CBD5E1", "#94A3B8", False, False, False),
        ("金星", "最亮最烫", 252, 248, 15, "#FDE68A", "#F59E0B", False, False, False),
        ("地球", "蓝绿家园", 328, 244, 17, "#38BDF8", "#0284C7", False, False, True),
        ("火星", "红色沙漠", 402, 242, 13, "#FB7185", "#BE123C", False, False, False),
        ("木星", "太阳系老大", 494, 242, 30, "#FDBA74", "#C2410C", False, True, False),
        ("土星", "冰晶大光环", 602, 244, 24, "#FEF08A", "#CA8A04", True, False, False),
        ("天王星", "躺着自转", 700, 248, 17, "#67E8F9", "#0891B2", False, False, False),
        ("海王星", "深蓝大风", 778, 254, 17, "#60A5FA", "#1D4ED8", False, False, False),
    ]
    for idx, (
        name,
        tag,
        px,
        py,
        r,
        fill,
        stroke,
        has_ring,
        has_stripes,
        is_earth,
    ) in enumerate(planets):
        if has_ring:
            c.raw(
                f'<ellipse cx="{px}" cy="{py}" rx="{r + 18}" ry="10" fill="none" stroke="#FDE68A" stroke-width="4" transform="rotate(-18 {px} {py})" opacity="0.88" />'
            )
        c.raw(
            f'<circle cx="{px}" cy="{py}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.8" />'
            f'<circle cx="{px - r * 0.32:.1f}" cy="{py - r * 0.32:.1f}" r="{max(2.5, r * 0.22):.1f}" fill="#FFFFFF" opacity="0.45" />'
        )
        if is_earth:
            c.raw(
                f'<path d="M{px - 7},{py - 6} Q{px + 2},{py - 10} {px + 8},{py - 2} Q{px + 2},{py + 6} {px - 6},{py + 4} Z" fill="#4ADE80" />'
                # Orbiting Moon placed neatly at bottom-right of Earth
                f'<circle cx="{px + 22}" cy="{py + 18}" r="5" fill="#FEF9C3" stroke="#94A3B8" stroke-width="1" />'
            )
        if has_stripes:
            c.raw(
                f'<path d="M{px - 28},{py - 8} Q{px},{py - 4} {px + 28},{py - 8} '
                f'M{px - 29},{py + 4} Q{px},{py + 8} {px + 29},{py + 4}" '
                'fill="none" stroke="#EA580C" stroke-width="3.5" opacity="0.65" />'
                f'<ellipse cx="{px + 9}" cy="{py + 10}" rx="6" ry="4" fill="#DC2626" opacity="0.75" />'
            )
        if has_ring:
            c.raw(
                f'<path d="M{px - r - 14},{py + 9} Q{px},{py + 18} {px + r + 15},{py - 7}" fill="none" stroke="#FBBF24" stroke-width="3.5" stroke-linecap="round" />'
            )

        # Alternate top/bottom clean labels so zero overlap
        top_label = idx % 2 == 0
        ly_name = py - r - 30 if top_label else py + r + 26
        ly_tag = ly_name + 16
        c.text(
            px, ly_name, name, size=12.4, weight="700", fill="#F8FAFC", anchor="middle"
        )
        c.text(
            px, ly_tag, tag, size=10.5, weight="500", fill="#CBD5E1", anchor="middle"
        )

    # Bottom space note bar inside stage
    c.pill(
        430,
        408,
        "记忆口诀：水金地火 · 木土天海（前 4 颗岩石行星，后 4 颗巨行星）",
        tone="amber",
        size=11.5,
        pad_x=12,
    )
    c.footer("天文安全红线：绝对不能用肉眼或望远镜直接看太阳，会瞬间灼伤小眼睛！")
    return c


def fig_15_body_factory() -> SketchCanvas:
    c = SketchCanvas(
        "15-body-little-factory",
        860,
        480,
        "身体里 24 小时不停工的人体小工厂",
        "四大超级车间默契配合，帮想想长高高、学本领、睡香香",
    )
    stations = [
        (
            "大脑总指挥部",
            "接收看/听/闻/摸的信号，指挥手脚动作，晚上趁深睡整理白天的记忆！",
            "purple",
            (
                '<g transform="translate(88,162)">'
                '<path d="M-20,4 Q-26,-16 -8,-20 Q0,-26 10,-20 Q26,-16 20,4 Q20,16 6,16 Q0,12 -6,16 Q-20,16 -20,4 Z" '
                'fill="#DDD6FE" stroke="#6D28D9" stroke-width="1.9" />'
                '<path d="M-10,-8 Q-2,-14 2,-6 M6,-10 Q14,-4 8,4 M-10,4 Q-2,0 2,8" fill="none" stroke="#6D28D9" stroke-width="1.5" stroke-linecap="round" /></g>'
            ),
        ),
        (
            "扑通小水泵 · 心脏",
            "大小就像想想握紧的小拳头，一天跳约 10 万次把营养血液送到全身。",
            "rose",
            _draw_heart_badge(494, 162, 1.35),
        ),
        (
            "一呼一吸气球 · 肺",
            "左肺右肺像一对海绵气球，吸进新鲜氧气、呼出废气，跑步时加快节奏。",
            "blue",
            (
                '<g transform="translate(88,308)">'
                '<line x1="0" y1="-22" x2="0" y2="-4" stroke="#2563EB" stroke-width="4" stroke-linecap="round" />'
                '<path d="M-2,-6 Q-24,-10 -24,10 Q-24,22 -8,20 Q-2,18 -2,4 Z" fill="#BFDBFE" stroke="#2563EB" stroke-width="1.8" />'
                '<path d="M2,-6 Q24,-10 24,10 Q24,22 8,20 Q2,18 2,4 Z" fill="#BFDBFE" stroke="#2563EB" stroke-width="1.8" /></g>'
            ),
        ),
        (
            "搅拌小工厂 · 胃和肠",
            "牙齿嚼碎食物，胃袋温柔搅拌，小肠吸收营养变成跑跳的力气！",
            "amber",
            (
                '<g transform="translate(494,308)">'
                '<path d="M-10,-18 Q-8,-4 -18,4 Q-24,18 -4,20 Q18,22 18,4 Q18,-10 2,-10 Q-4,-10 -4,-18 Z" '
                'fill="#FDE68A" stroke="#B45309" stroke-width="1.9" />'
                '<circle cx="-4" cy="6" r="1.8" fill="#78350F" /><circle cx="6" cy="6" r="1.8" fill="#78350F" />'
                '<path d="M-2,11 Q1,14 4,11" fill="none" stroke="#78350F" stroke-width="1.5" stroke-linecap="round" /></g>'
            ),
        ),
    ]
    for idx, (title, desc, tone, icon) in enumerate(stations):
        col = idx % 2
        row = idx // 2
        x = 34 + col * 406
        y = 92 + row * 144
        c.card(x, y, 386, 128, tone=tone)
        c.raw(icon)
        c.pill(x + 226, y + 32, title, tone=tone, size=12.4, pad_x=10)
        c.wrapped_text(x + 100, y + 66, desc, max_w=270, size=12, line_h=19, fill=INK)

    # Bottom 20-20-20 eye-care banner
    c.card(34, 384, 792, 62, tone="green", dashed=True)
    c.pill(144, 415, "保护眼睛 20-20-20 法则", tone="green", size=11.6, pad_x=10)
    c.text(
        260,
        420,
        "每近距离看绘本或屏幕 20 分钟 → 抬头远眺 6 米外绿树 20 秒 + 每天户外晒太阳 2 小时！",
        size=12,
        weight="600",
        fill="#14532D",
    )
    c.footer("早晚刷牙 2 分钟、按时睡觉、好好吃饭，就是给身体小工厂最好的奖励！")
    return c


def fig_16_machines_helpers() -> SketchCanvas:
    c = SketchCanvas(
        "16-machines-helpers",
        860,
        480,
        "身边的城市救援队 & 交通机械好帮手",
        "听警笛声认清谁在赶去帮忙，出门远离大车盲区",
    )
    vehicles = [
        (
            "119 · 消防车",
            "火红车身 + 伸缩大云梯 + 高压水枪，灭火救猫救人全能手",
            "red",
            (
                '<g transform="translate(160,192)">'
                '<rect x="-46" y="-12" width="76" height="30" rx="6" fill="#EF4444" stroke="#991B1B" stroke-width="1.8" />'
                '<path d="M30,-8 L46,-8 L52,6 L52,18 L30,18 Z" fill="#EF4444" stroke="#991B1B" stroke-width="1.8" />'
                '<rect x="34" y="-3" width="12" height="10" rx="2" fill="#BAE6FD" />'
                '<line x1="-42" y1="-16" x2="26" y2="-28" stroke="#FDE047" stroke-width="4.5" stroke-linecap="round" />'
                '<circle cx="-26" cy="20" r="8" fill="#1E293B" /><circle cx="32" cy="20" r="8" fill="#1E293B" /></g>'
            ),
        ),
        (
            "120 · 救护车",
            "洁白车身 + 醒目急救红十字 + 担架氧气，争分夺秒送医院",
            "teal",
            (
                '<g transform="translate(430,192)">'
                '<rect x="-44" y="-14" width="72" height="32" rx="7" fill="#FFFFFF" stroke="#0F766E" stroke-width="1.9" />'
                '<path d="M28,-8 L44,-8 L50,6 L50,18 L28,18 Z" fill="#FFFFFF" stroke="#0F766E" stroke-width="1.9" />'
                '<rect x="32" y="-3" width="12" height="10" rx="2" fill="#BAE6FD" />'
                '<rect x="-14" y="-6" width="14" height="5" fill="#EF4444" /><rect x="-9.5" y="-10.5" width="5" height="14" fill="#EF4444" />'
                '<rect x="-6" y="-20" width="12" height="6" rx="2" fill="#3B82F6" />'
                '<circle cx="-24" cy="20" r="8" fill="#1E293B" /><circle cx="30" cy="20" r="8" fill="#1E293B" /></g>'
            ),
        ),
        (
            "110 · 警车",
            "蓝白涂装 + 红蓝闪光警灯，守护治安、指挥交通、帮走失孩子找妈妈",
            "blue",
            (
                '<g transform="translate(700,192)">'
                '<path d="M-44,16 L-44,2 L-24,-14 L18,-14 L34,2 L46,4 L46,16 Z" fill="#FFFFFF" stroke="#1E3A8A" stroke-width="1.8" />'
                '<rect x="-44" y="4" width="90" height="8" fill="#2563EB" />'
                '<rect x="-18" y="-10" width="16" height="10" rx="2" fill="#BAE6FD" />'
                '<rect x="2" y="-10" width="16" height="10" rx="2" fill="#BAE6FD" />'
                '<rect x="-10" y="-20" width="8" height="5" rx="1.5" fill="#EF4444" />'
                '<rect x="0" y="-20" width="8" height="5" rx="1.5" fill="#2563EB" />'
                '<circle cx="-24" cy="18" r="8" fill="#1E293B" /><circle cx="24" cy="18" r="8" fill="#1E293B" /></g>'
            ),
        ),
    ]
    for idx, (title, desc, tone, art) in enumerate(vehicles):
        x = 34 + idx * 271
        c.card(x, 92, 250, 206, tone=tone)
        c.pill(x + 125, 120, title, tone=tone, size=12.5, pad_x=12)
        c.raw(art)
        c.wrapped_text(x + 16, 240, desc, max_w=218, size=11.8, line_h=18, fill=INK)

    # Bottom row: High-speed rail & Blind-spot safety
    c.card(34, 316, 386, 126, tone="green")
    c.raw(_draw_mini_train(84, 382, 1.35))
    c.pill(232, 344, "陆海空超级座驾", tone="green", size=12, pad_x=10)
    c.wrapped_text(
        130,
        372,
        "高铁靠电网与流线车头跑 350 km/h；飞机靠机翼上下气压差飞翔；轮船靠空心船体浮力载重！",
        max_w=274,
        size=11.8,
        line_h=18.5,
        fill=INK,
    )

    c.card(440, 316, 386, 126, tone="amber")
    c.pill(633, 344, "⚠️ 出门远离大车盲区 & 电梯安全", tone="amber", size=12, pad_x=10)
    c.wrapped_text(
        458,
        374,
        "• 大货车/大巴车前后和右侧是司机看不见的盲区，绝不在车旁玩耍\n• 乘扶梯手扶黑扶手、站黄线内，绝不把手脚伸进门缝！",
        max_w=352,
        size=11.8,
        line_h=19,
        fill=INK,
    )
    c.footer("遇到 119 / 120 / 110 鸣笛驶来，第一时间停步礼让生命通道！")
    return c


def fig_17_lookalikes() -> SketchCanvas:
    c = SketchCanvas(
        "17-lookalikes-cheatsheet",
        860,
        486,
        "最容易认混的 6 对好朋友 · 一秒辨认口诀",
        "带去动物园、海洋馆和菜市场，考考想想小侦探能不能一秒喊对名字",
    )
    pairs = [
        (
            "猎豹 vs 花豹",
            "眼角黑「泪痕」+ 实心黑点 = 猎豹；空心玫瑰斑 + 爱爬树 = 花豹",
            "amber",
        ),
        (
            "海豹 vs 海狮",
            "光圆头没外耳、肚皮蠕动 = 海豹；尖耳朵、前鳍能撑地走 = 海狮",
            "blue",
        ),
        (
            "蜜蜂 vs 胡蜂",
            "圆胖毛茸茸、爱采花蜜 = 蜜蜂；细腰光溜黄黑条、易怒 = 胡蜂",
            "coral",
        ),
        (
            "青蛙 vs 蟾蜍",
            "皮肤光滑翠绿爱跳远 = 青蛙；背有小疙瘩、爱慢爬 = 蟾蜍",
            "green",
        ),
        (
            "土豆 vs 红薯",
            "椭圆芽眼、属于地下茎 = 土豆；两头尖紫红皮、属于块根 = 红薯",
            "purple",
        ),
        (
            "海豚 vs 鲨鱼",
            "水平尾鳍上下摆、会浮出换气 = 海豚；竖尾鳍左右摆、侧面有鳃 = 鲨鱼",
            "teal",
        ),
    ]
    cw, ch = 386, 108
    for idx, (title, trick, tone) in enumerate(pairs):
        col = idx % 2
        row = idx // 2
        x = 34 + col * 406
        y = 92 + row * 122
        c.card(x, y, cw, ch, tone=tone)
        # Cute magnifying glass badge on left
        t = TONES[tone]
        c.raw(
            f'<circle cx="{x + 34}" cy="{y + 54}" r="18" fill="{t["fill"]}" stroke="{t["stroke"]}" stroke-width="1.8" />'
            f'<line x1="{x + 46}" y1="{y + 66}" x2="{x + 56}" y2="{y + 76}" stroke="{t["stroke"]}" stroke-width="3.2" stroke-linecap="round" />'
        )
        c.text(
            x + 34,
            y + 59,
            f"{idx + 1}",
            size=14,
            weight="800",
            fill=t["text"],
            anchor="middle",
        )
        c.pill(x + 150, y + 28, title, tone=tone, size=12.4, pad_x=11)
        c.wrapped_text(x + 68, y + 58, trick, max_w=302, size=11.9, line_h=18, fill=INK)

    c.footer(
        "全书共整理 24 对易混好朋友，在「想想的自然博物馆 · 易混翻翻卡」可两图对照互动闯关！"
    )
    return c


def fig_18_field_trip() -> SketchCanvas:
    c = SketchCanvas(
        "18-field-trip-passport",
        860,
        490,
        "六大实地寻宝路线 & A4 无屏探险闭环",
        "把屏幕留在家里：出门带一张 A4 纸卡，回来在护照贴照盖章！",
    )
    scenes = [
        ("动物园大明星", "比身高 + 辨认花豹与猎豹", "coral", _draw_giraffe),
        ("小区公园花园", "捡 4 种落叶 + 找蝴蝶蜜蜂", "green", _draw_sunflower),
        ("菜市场植物课", "集齐根、茎、叶、花、果、籽", "amber", _draw_squirrel),
        ("蔚蓝海洋馆", "分清海豹海狮 + 看水母发光", "blue", _draw_cloud_sun),
        ("恐龙与博物馆", "化石对照 8 幅彩色复原画", "purple", _draw_panda),
        ("仰望天空四季", "观云猜雨 + 认识弯弯月亮", "teal", _draw_saturn),
    ]
    cw, ch = 250, 120
    for idx, (title, goal, tone, icon_fn) in enumerate(scenes):
        col = idx % 3
        row = idx // 3
        x = 34 + col * 271
        y = 92 + row * 136
        c.card(x, y, cw, ch, tone=tone)
        c.raw(icon_fn(x + 42, y + 62, 0.92))
        c.pill(x + 150, y + 36, title, tone=tone, size=12.4, pad_x=10)
        c.wrapped_text(x + 84, y + 72, goal, max_w=154, size=11.8, line_h=18, fill=INK)

    # 3-step screen-free loop banner
    c.card(34, 372, 792, 84, tone="rose", dashed=True)
    steps = [
        (166, "① 出发前：印 1 张 A4 Bingo 纸卡", "rose"),
        (430, "② 现场玩：找真家伙画 ★ 拍张照", "amber"),
        (694, "③ 回家后：点亮护照 + 印纪念墙", "green"),
    ]
    for sx, label, tone in steps:
        c.pill(sx, 414, label, tone=tone, size=11.8, pad_x=10)
    c.raw(
        '<line x1="292" y1="414" x2="306" y2="414" stroke="#BE185D" stroke-width="2.2" />'
        '<polygon points="310,414 303,410 303,418" fill="#BE185D" />'
        '<line x1="556" y1="414" x2="570" y2="414" stroke="#B45309" stroke-width="2.2" />'
        '<polygon points="574,414 567,410 567,418" fill="#B45309" />'
    )
    c.footer(
        "在「想想的自然博物馆 · A4 无屏打印」支持 3×3 寻宝 Bingo、9 宫格闪卡、照片纪念墙与树叶拓印页！"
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
        dest = SVG_DIR / f"{canvas.fig_id}.svg"
        if args.check:
            if not dest.exists() or dest.read_text(encoding="utf-8") != svg:
                drift.append(str(dest.relative_to(ROOT)))
        else:
            dest.write_text(svg, encoding="utf-8")

    if lint_errors:
        for err in lint_errors:
            print(f"LINT FAIL: {err}", file=sys.stderr)
        return 1
    if drift:
        for item in drift:
            print(
                f"DRIFT FAIL: {item} is out of date; run python3 tools/build_figures.py",
                file=sys.stderr,
            )
        return 1

    print(f"OK: {len(BUILDERS)} storybook science SVGs verified with 0 lint issues.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
