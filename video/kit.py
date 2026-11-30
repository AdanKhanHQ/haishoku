"""Drawing kit for the Haishoku launch film.

Everything here mirrors src/styles.css: the same palette, the same serif/sans/mono split,
the same 2px radii and hairline rules. Colours come from colors.json, so the swatches on
screen are the book's actual 159 inks.

Coordinates are in 1080p units; the canvas is supersampled S times and downsampled once,
which is what keeps hairlines and type crisp.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
S = 2
W, H = 1920, 1080

PAPER = (239, 231, 216)
PAPER_DEEP = (228, 218, 198)
INK = (25, 21, 18)
GRID = (16, 14, 12)
CARD = (26, 23, 20)
CARD_HI = (34, 30, 26)
ACCENT = (210, 87, 61)
ACCENT_TEXT = (232, 131, 107)


def mix(fg, bg, a):
    """Composite fg over bg at alpha a — the CSS rgba() the stylesheet uses for lines."""
    return tuple(int(round(f * a + b * (1 - a))) for f, b in zip(fg, bg))


LINE = mix(PAPER, CARD, 0.14)
LINE_STRONG = mix(PAPER, CARD, 0.28)
MUTED = mix(PAPER, GRID, 0.60)
MUTED_INK = mix(INK, PAPER, 0.58)

_FONT_CANDIDATES = {
    "serif": [
        "/System/Library/Fonts/Supplemental/Georgia.ttf",
        "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
    ],
    "serif_bold": [
        "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
        "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
    ],
    "serif_italic": [
        "/System/Library/Fonts/Supplemental/Georgia Italic.ttf",
        "/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf",
    ],
    "sans": [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
    ],
    "mono": [
        "/System/Library/Fonts/SFNSMono.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/Supplemental/Courier New.ttf",
    ],
    "cjk": [
        "/System/Library/Fonts/\u30d2\u30e9\u30ae\u30ce\u660e\u671d ProN.ttc",
        "/System/Library/Fonts/Hiragino Mincho ProN.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
    ],
}

RESOLVED = {}
for _role, _paths in _FONT_CANDIDATES.items():
    for _p in _paths:
        if Path(_p).exists():
            RESOLVED[_role] = _p
            break
    else:
        raise FileNotFoundError(f"no font found for {_role}: tried {_paths}")


@lru_cache(maxsize=256)
def font(role, size):
    return ImageFont.truetype(RESOLVED[role], int(round(size * S)))


def px(v):
    return int(round(v * S))


def canvas(color=GRID, size=None):
    w, h = size or (W, H)
    return Image.new("RGB", (w * S, h * S), color)


def finish(img, size=None):
    return img.resize(size or (W, H), Image.LANCZOS)


def advance(d, s, f):
    """Rendered width of s in 1080p units, so a Latin label can follow CJK without a guess."""
    return d.textlength(s, font=f) / S


def tracked(d, xy, s, f, fill, tracking=0.0, anchor="ls"):
    """Draw text with letter-spacing, in 1080p units. anchor follows PIL (l/m/r + s/a)."""
    if tracking == 0.0:
        d.text((px(xy[0]), px(xy[1])), s, font=f, fill=fill, anchor=anchor)
        return
    widths = [d.textlength(ch, font=f) for ch in s]
    total = sum(widths) + px(tracking) * (len(s) - 1)
    x = px(xy[0])
    if anchor[0] == "m":
        x -= total / 2
    elif anchor[0] == "r":
        x -= total
    for ch, w in zip(s, widths):
        d.text((x, px(xy[1])), ch, font=f, fill=fill, anchor="l" + anchor[1])
        x += w + px(tracking)


def rule(d, x1, y1, x2, y2, color, width=1):
    d.line([px(x1), px(y1), px(x2), px(y2)], fill=color, width=max(1, px(width)))


def label(d, x, y, jp, en, tracking=1.0, size=15, color=PAPER, latin=10, alpha=1.0):
    """A section head: CJK term, then the Latin term after its measured advance."""
    f_jp = font("cjk", size)
    tracked(d, (x, y), jp, f_jp, mix(color, GRID, alpha), tracking, "ls")
    if en:
        gap = x + advance(d, jp, f_jp) + tracking + 12
        tracked(d, (gap, y - 1), en.upper(), font("sans", latin),
                mix(color, GRID, alpha * (0.6 if color == PAPER else 0.6)), 2.4, "ls")


# ---------------------------------------------------------------- data


def load_colors():
    raw = json.loads((ROOT / "colors.json").read_text())["colors"]
    out = []
    for c in raw:
        r, g, b = c["rgb_array"]
        out.append(
            {
                "index": c["index"],
                "name": c["name"],
                "hex": f"#{r:02x}{g:02x}{b:02x}",
                "rgb": (r, g, b),
                "cmyk": c["cmyk_array"],
                "combos": c["combinations"],
                "use_count": c["use_count"],
            }
        )
    return out


COLORS = load_colors()
BY_INDEX = {c["index"]: c for c in COLORS}
COMBOS = {}
for _c in COLORS:
    for _n in _c["combos"]:
        COMBOS.setdefault(_n, []).append(_c["index"])
COMBOS = {n: sorted(v) for n, v in sorted(COMBOS.items())}


def cmyk(c):
    v = c["cmyk"]
    return f"C{v[0]:.0f} M{v[1]:.0f} Y{v[2]:.0f} K{v[3]:.0f}"


def rgb_text(c):
    r, g, b = c["rgb"]
    return f"R{r} G{g} B{b}"


def split_name(name):
    if "|" in name:
        base, rest = [s.strip() for s in name.split("|", 1)]
        return base, rest
    return name, ""


def elide(d, s, f, max_w):
    if d.textlength(s, font=f) <= px(max_w):
        return s
    while s and d.textlength(s + "\u2026", font=f) > px(max_w):
        s = s[:-1]
    return s + "\u2026"


# ---------------------------------------------------------------- components


def chip(d, x, y, w, h, c, alpha=1.0, glow=0.0):
    """One index card: swatch over name, number and hex.

    glow tints the swatch toward paper — it is how the index's highlight sweep reads.
    """
    # 0.56 leaves the label block room: at 0.60 the hex sat on the card's bottom border.
    swatch_h = h * 0.56
    d.rectangle([px(x), px(y), px(x + w), px(y + h)],
                fill=mix(CARD, GRID, alpha), outline=mix(LINE, GRID, alpha), width=max(1, px(1)))
    rgb = c["rgb"]
    if glow > 0.0:
        rgb = tuple(int(round(v * (1 - 0.55 * glow) + p * (0.55 * glow))) for v, p in zip(rgb, PAPER))
    d.rectangle([px(x + 1), px(y + 1), px(x + w - 1), px(y + swatch_h)],
                fill=tuple(int(round(v * alpha + b * (1 - alpha))) for v, b in zip(rgb, GRID)))

    name, _variant = split_name(c["name"])
    fs = font("serif", 10.5)
    d.text((px(x + 8), px(y + swatch_h + 8)), elide(d, name, fs, w - 16), font=fs,
           fill=mix(PAPER, GRID, 0.92 * alpha), anchor="la")
    fm = font("mono", 9)
    muted = mix(MUTED, GRID, alpha)
    d.text((px(x + 8), px(y + swatch_h + 28)), f"No. {c['index']:03d}", font=fm, fill=muted, anchor="la")
    d.text((px(x + 8), px(y + swatch_h + 42)), c["hex"], font=fm, fill=muted, anchor="la")


def chrome(d, w, query="", hint="", y=0, alpha=1.0):
    """The book's top bar: paper, brand, finder rule, tools."""
    bar_h = 74
    d.rectangle([0, px(y), px(w), px(y + bar_h)], fill=mix(PAPER, PAPER_DEEP, 0.5 + 0.5 * alpha))
    rule(d, 0, y + bar_h, w, y + bar_h, mix(INK, PAPER, 0.35), 1)

    f_jp = font("cjk", 22)
    tracked(d, (26, y + 47), "\u914d\u8272", f_jp, mix(INK, PAPER, alpha), 1.7, "ls")
    brand_x = 26 + advance(d, "\u914d\u8272", f_jp) + 1.7 + 14
    tracked(d, (brand_x, y + 45), "HAISHOKU", font("sans", 10),
            mix(INK, PAPER, 0.62 * alpha), 2.6, "ls")

    qx, qw = 262, 900
    f_q = font("serif", 17)
    d.text((px(qx), px(y + 44)), query or "corinthian pink \u00b7 #ffa6d9 \u00b7 2", font=f_q,
           fill=mix(INK, PAPER, alpha if query else (0.42 * alpha)), anchor="ls")
    rule(d, qx, y + 52, qx + qw, y + 52, mix(INK, PAPER, 0.4), 1)
    if hint:
        tracked(d, (qx, y + 68), hint.upper(), font("sans", 9), mix(INK, PAPER, 0.55 * alpha), 1.2, "ls")

    x = 1290
    for jp, en in (("\u2605", ""), ("\u753b\u9762", "screen"), ("\u5199\u771f", "photo")):
        bw = 108 if not en else 120
        d.rectangle([px(x), px(y + 20), px(x + bw), px(y + 56)], outline=mix(INK, PAPER, 0.3), width=max(1, px(1)))
        f_t = font("cjk", 13)
        tracked(d, (x + 12, y + 47), jp, f_t, mix(INK, PAPER, alpha), 0.5, "ls")
        if en:
            tracked(d, (x + 12 + advance(d, jp, f_t) + 7, y + 46), en.upper(), font("sans", 9),
                    mix(INK, PAPER, 0.6 * alpha), 1.2, "ls")
        x += bw + 12


def member(d, x, y, w, h, c, alpha=1.0, names=True, p=1.0):
    """A palette member: the fill block, the name under it, the hex under that.

    p is the wipe: the block grows to the right, its labels arrive once it is nearly full.
    """
    if p <= 0.0:
        return
    d.rectangle([px(x), px(y), px(x + w * p), px(y + h)],
                fill=tuple(int(round(v * alpha + b * (1 - alpha))) for v, b in zip(c["rgb"], CARD)),
                outline=mix((0, 0, 0), CARD, 0.28))
    if not names:
        return
    la = alpha * min(1.0, max(0.0, (p - 0.7) / 0.3))
    if la <= 0.02:
        return
    name, _variant = split_name(c["name"])
    f = font("serif", 10)
    d.text((px(x), px(y + h + 13)), elide(d, name, f, w), font=f,
           fill=mix(PAPER, CARD, 0.92 * la), anchor="ls")
    d.text((px(x), px(y + h + 26)), c["hex"], font=font("mono", 9), fill=mix(MUTED, CARD, la), anchor="ls")


def card(d, x, y, w, tag, en, ids, optimised=False, alpha=1.0, lift=0.0, footer=True,
         en_font="sans", en_size=9, member_p=None):
    """A combination card: tag row, ink band with member names, optional footer buttons."""
    y = y - lift
    pad = 12
    band_h = 66
    top = pad + 22
    names_h = 32
    foot_h = 28 if footer else 0
    h = top + band_h + names_h + foot_h + pad - 8

    d.rectangle([px(x), px(y), px(x + w), px(y + h)],
                fill=mix(CARD, GRID, alpha), outline=mix(LINE, GRID, alpha), width=max(1, px(1)))

    f_tag = font("serif", 12)
    d.text((px(x + pad), px(y + pad + 13)), tag, font=f_tag, fill=mix(PAPER, CARD, alpha), anchor="ls")
    if en:
        tracked(d, (x + pad + advance(d, tag, f_tag) + 8, y + pad + 12), en.upper(),
                font(en_font, en_size), mix(MUTED, CARD, alpha), 1.5, "ls")
    if optimised:
        tracked(d, (x + w - pad, y + pad + 12), "\u00b7 OPTIMISED", font("sans", 9), ACCENT_TEXT, 1.4, "rs")

    bw = (w - pad * 2 - 4 * (len(ids) - 1)) / len(ids)
    for i, idx in enumerate(ids):
        bx = x + pad + i * (bw + 4)
        member(d, bx, y + top, bw, band_h, BY_INDEX[idx], alpha, names=True,
               p=member_p[i] if member_p else 1.0)

    if footer:
        fy = y + h - pad - 6
        for i, txt in enumerate(("copy", "png")):
            bx2 = x + w - pad - (2 - i) * 46 + 4
            d.rectangle([px(bx2), px(fy - 14), px(bx2 + 42), px(fy + 2)],
                        outline=mix(LINE_STRONG, CARD, alpha), width=max(1, px(1)))
            tracked(d, (bx2 + 21, fy - 3), txt.upper(), font("sans", 8.5),
                    mix(PAPER, CARD, 0.9 * alpha), 1.1, "ms")
