"""The five scenes composed for a tall frame (1080 x 1920).

Same beats, same beat timings, same primitives and the same animation curves as `scenes.py` —
only the arrangement is rebuilt, because cropping a 16:9 frame to 9:16 would cut the harmony
cards off the wheel and the callout off the index. Here the index is a tall wall, the detail
scene stacks its colour field over a 2x3 card grid, and the harmony wheel sits above the cards
instead of beside them.

If a beat is retimed in `scenes.py`, copy the number here: the timings are deliberately
duplicated so the two edits cannot drift into different films.
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

import colour
import kit
from kit import (
    ACCENT, ACCENT_TEXT, BY_INDEX, CARD, COMBOS, COLORS, GRID, INK, LINE, MUTED,
    PAPER, PAPER_DEEP, card, chip, font, label, mix, px, rule, split_name, tracked,
)
from scenes import (
    BASE_HUE, CARD_H, FAM_DT, FAM_START, HERO, HS, arc, clamp, dim_rect, draw_wheel,
    ease_back, ease_in, ease_in_out, ease_out, ink_state, lerp, roll_pair, seg,
)

PW, PH = 1080, 1920
M = 56  # page margin
CANVAS = (PW, PH)


def canvas(color=GRID):
    return kit.canvas(color, CANVAS)


def finish(img):
    return kit.finish(img, CANVAS)


def push(img, p, z=0.04, cx=0.5, cy=0.5):
    """The same camera push, in the tall frame's own coordinates."""
    if p <= 0.0:
        return img
    zz = 1 + z * p
    w, h = int(PW / zz), int(PH / zz)
    left = int(clamp(cx * PW - w / 2, 0, PW - w))
    top = int(clamp(cy * PH - h / 2, 0, PH - h))
    return img.crop((left, top, left + w, top + h)).resize(CANVAS, Image.LANCZOS)


# ------------------------------------------------------------------ furniture

def plate_frame(d, inset=44, alpha=0.20, p=1.0):
    if p <= 0.0:
        return
    col = mix(INK, PAPER, alpha * p)
    e = inset + (1 - p) * 34
    for a, b, c_, f in ((e, e, PW - e, e), (e, PH - e, PW - e, PH - e),
                        (e, e, e, PH - e), (PW - e, e, PW - e, PH - e)):
        rule(d, a, b, c_, f, col, 1)


def corner_ticks(d, inset=32, length=18, alpha=0.24, p=1.0):
    if p <= 0.0:
        return
    col = mix(PAPER, GRID, alpha * p)
    for x, y, sx, sy in ((inset, inset, 1, 1), (PW - inset, inset, -1, 1),
                         (inset, PH - inset, 1, -1), (PW - inset, PH - inset, -1, -1)):
        rule(d, x, y, x + length * sx, y, col, 1)
        rule(d, x, y, x, y + length * sy, col, 1)


def chrome(d, query="", hint="", y=0, alpha=1.0):
    """The book's top bar, rewrapped: brand and tools on one line, finder beneath."""
    bar_h = 150
    d.rectangle([0, px(y), px(PW), px(y + bar_h)], fill=mix(PAPER, PAPER_DEEP, 0.5 + 0.5 * alpha))
    rule(d, 0, y + bar_h, PW, y + bar_h, mix(INK, PAPER, 0.35), 1)

    f_jp = font("cjk", 30)
    tracked(d, (M, y + 62), "\u914d\u8272", f_jp, mix(INK, PAPER, alpha), 2.0, "ls")
    bx = M + kit.advance(d, "\u914d\u8272", f_jp) + 2.0 + 14
    tracked(d, (bx, y + 60), "HAISHOKU", font("sans", 11),
            mix(INK, PAPER, 0.62 * alpha), 2.8, "ls")

    x = PW - M - 3 * 104 - 2 * 8
    for jp, en in (("\u2605", ""), ("\u753b\u9762", "screen"), ("\u5199\u771f", "photo")):
        d.rectangle([px(x), px(y + 22), px(x + 104), px(y + 66)],
                    outline=mix(INK, PAPER, 0.3), width=max(1, px(1)))
        f_t = font("cjk", 15)
        tracked(d, (x + 12, y + 52), jp, f_t, mix(INK, PAPER, alpha), 0.5, "ls")
        if en:
            tracked(d, (x + 12 + kit.advance(d, jp, f_t) + 7, y + 51), en.upper(),
                    font("sans", 9), mix(INK, PAPER, 0.6 * alpha), 1.2, "ls")
        x += 104 + 8

    f_q = font("serif", 22)
    d.text((px(M), px(y + 108)), query or "corinthian pink \u00b7 #ffa6d9 \u00b7 2", font=f_q,
           fill=mix(INK, PAPER, alpha if query else (0.42 * alpha)), anchor="ls")
    rule(d, M, y + 118, PW - M, y + 118, mix(INK, PAPER, 0.4), 1)
    if hint:
        tracked(d, (M, y + 138), hint.upper(), font("sans", 9.5),
                mix(INK, PAPER, 0.55 * alpha), 1.2, "ls")


# ------------------------------------------------------------------ 1. logo

def scene_logo(t, dur, rate=1.0):
    u = t * rate
    img = canvas(PAPER)
    d = ImageDraw.Draw(img)
    plate_frame(d, 44, 0.22, ease_out(seg(u, 0.0, 0.6)))

    glyphs = "\u914d\u8272"
    fs = font("cjk", 208)
    widths = [d.textlength(g, font=fs) for g in glyphs]
    tracking = px(16)
    x = px(PW / 2) - (sum(widths) + tracking) / 2
    for i, g in enumerate(glyphs):
        start = 0.10 + 0.10 * i
        pa = clamp(seg(u, start, 0.26))
        pb = ease_back(seg(u, start, 0.62), 1.7)
        if pa > 0:
            d.text((x, px(886 + (1 - pb) * 78)), g, font=fs, fill=mix(INK, PAPER, pa), anchor="ls")
        x += widths[i] + tracking

    p2 = ease_out(seg(u, 0.62, 0.50))
    rule(d, PW / 2 - 104 * p2, 942, PW / 2 + 104 * p2, 942, mix(INK, PAPER, 0.42 * p2), 1)

    p3 = ease_out(seg(u, 0.70, 0.62))
    tracked(d, (PW / 2, 1002), "HAISHOKU", font("sans", 30), mix(INK, PAPER, 0.74 * p3),
            lerp(30, 10, p3), "ms")

    p4 = ease_out(seg(u, 0.92, 0.55))
    d.text((px(PW / 2), px(1058 + (1 - p4) * 14)), "A Dictionary of Color Combinations",
           font=font("serif_italic", 27), fill=mix(kit.MUTED_INK, PAPER, p4), anchor="ms")

    return push(finish(img), ease_in(seg(u, 1.5, 1.1)), z=0.06)


# ------------------------------------------------------------------ 2. index

def grid_layout(cols=8, x0=M, y0=214, gap=8, h=100):
    w = (PW - 2 * x0 - gap * (cols - 1)) / cols
    rows = int((PH - y0 - 70) // (h + gap))
    return w, h, rows, x0, y0, gap


def scene_index(t, dur, typed="", rate=1.0):
    u = t * rate
    img = canvas(GRID)
    d = ImageDraw.Draw(img)

    py = ease_back(seg(u, 0.06, 0.38), 1.2)
    hint = (f"1 match for \u201c{typed}\u201d" if typed else
            "159 colours \u00b7 348 combinations \u00b7 0 favourites")
    chrome(d, query=typed, hint=hint, y=-150 + 150 * py)

    pl = ease_out(seg(u, 0.10, 0.42))
    label(d, M - (1 - pl) * 34, 196, "\u7d22\u5f15", "index", 1.0, 22, PAPER, 11, pl)
    d.text((px(PW - M), px(196)), "all 159 inks \u00b7 click one for its combinations",
           font=font("sans", 12), fill=mix(PAPER, GRID, 0.6 * pl), anchor="rs")
    rule(d, M, 208, M + (PW - 2 * M) * ease_out(seg(u, 0.16, 0.46)), 208, LINE, 1)

    w, h, rows, x0, y0, gap = grid_layout()
    band = lerp(-0.12, 1.12, ease_in_out(seg(u, 0.92, 1.55)))
    sweeping = 0.92 <= u <= 2.52
    for i in range(rows * 8):
        r, col = divmod(i, 8)
        p = ease_out(seg(u, -0.10 + 0.010 * r + 0.016 * col, 0.46))
        glow = 0.0
        if sweeping:
            pos = (col + r * 1.25) / (7 + (rows - 1) * 1.25)
            glow = min(1.0, 1.30 * math.exp(-((pos - band) / 0.135) ** 2))
        chip(d, x0 + col * (w + gap), y0 + r * (h + gap) + (1 - p) * 40 - glow * 12, w, h,
             COLORS[i], alpha=0.58 + 0.42 * p, glow=glow)

    pd = ease_in_out(seg(u, 3.10, 0.36))
    hx, hy = x0 + 2 * (w + gap), y0
    if pd > 0:
        dim_rect(img, (x0 - 10, y0 - 10, PW - x0 + 10, y0 + rows * (h + gap) + 4), GRID, 0.62 * pd)
        chip(d, hx, hy, w, h, HERO, alpha=1.0, glow=0.12)

        pr = ease_out(seg(u, 3.42, 0.34))
        g = 5 + 9 * pr
        d.rectangle([px(hx - g), px(hy - g), px(hx + w + g), px(hy + h + g)],
                    outline=mix(PAPER, GRID, 0.85 * pr), width=max(1, px(2)))

    pc = ease_out(seg(u, 3.34, 0.44))
    if pc > 0:
        bx, by, bw2, bh2 = hx + w + 44, hy + 2, 372, 150
        d.rectangle([px(bx), px(by), px(bx + bw2), px(by + bh2)],
                    fill=mix(CARD, GRID, pc), outline=mix(PAPER, GRID, 0.22 * pc),
                    width=max(1, px(1)))
        rule(d, hx + w + 8, hy + h / 2, bx, hy + h / 2, mix(PAPER, GRID, 0.4 * pc), 1)
        d.text((px(bx + 20), px(by + 38)), f"NO. {HERO['index']:03d}", font=font("mono", 12),
               fill=mix(ACCENT_TEXT, GRID, pc), anchor="ls")
        d.text((px(bx + 20), px(by + 84)), HERO["name"], font=font("serif", 32),
               fill=mix(PAPER, GRID, pc), anchor="ls")
        d.text((px(bx + 20), px(by + 120)), f"{HERO['hex']}    {HERO['use_count']} combinations",
               font=font("mono", 13), fill=mix(MUTED, GRID, pc), anchor="ls")

    return push(finish(img), seg(u, 0.9, 3.2), z=0.03)


# ------------------------------------------------------------------ 3. detail

def scene_detail(t, dur, rate=1.0):
    u = t * rate
    cur, prev, roll = ink_state(u)
    name, _variant = split_name(cur["name"])
    prev_name, _ = split_name(prev["name"])

    img = canvas(GRID)
    d = ImageDraw.Draw(img)
    chrome(d, query=name, hint=f"1 match for \u201c{name}\u201d",
           y=-150 + 150 * ease_back(seg(u, 0.0, 0.30), 1.15))

    x, y, sw, sh = M, 202, PW - 2 * M, 452
    p0 = ease_out(seg(u, 0.0, 0.38))
    yy = y + (1 - p0) * 20
    d.rectangle([px(x), px(yy), px(x + sw), px(yy + sh)],
                fill=mix(cur["rgb"], GRID, 0.55 + 0.45 * p0), outline=mix(INK, GRID, 0.5),
                width=max(1, px(1)))

    pf = seg(u, 2.26, 0.55)
    if 0.0 < pf < 1.0:
        g = 8 + 46 * ease_out(pf)
        d.rectangle([px(x - g), px(y - g), px(x + sw + g), px(y + sh + g)],
                    outline=mix(ACCENT, GRID, 1 - pf), width=max(1, px(2)))

    tx = M
    if u < 2.26:
        pa = ease_out(seg(u, 0.02, 0.30))
        tracked(d, (tx, 190), f"NO. {HERO['index']:03d}", font("mono", 14),
                mix(MUTED, GRID, pa), 2.2, "ls")
        base, _v = split_name(HERO["name"])
        f_name = font("serif", 74)
        cursor = tx
        for k, ch in enumerate(base):
            start = 0.10 + 0.012 * k
            pk = ease_out(seg(u, start, 0.26))
            yb = 742 + (1 - ease_back(seg(u, start, 0.55), 1.5)) * 34
            if pk > 0:
                d.text((px(cursor), px(yb)), ch, font=f_name, fill=mix(PAPER, GRID, pk), anchor="ls")
            cursor += d.textlength(ch, font=f_name) / kit.S
        p3 = ease_out(seg(u, 0.44, 0.30))
        meta = f"{HERO['hex']}    {kit.rgb_text(HERO)}    {kit.cmyk(HERO)}    {HERO['use_count']} combinations"
        d.text((px(tx), px(786 + (1 - p3) * 10)), meta, font=font("mono", 19),
               fill=mix(PAPER, GRID, 0.66 * p3), anchor="ls")
        d.text((px(tx), px(822 + (1 - p3) * 8)), "printed sets, numbered as printed in the book.",
               font=font("serif_italic", 19), fill=mix(PAPER, GRID, 0.55 * p3), anchor="ls")
    else:
        roll_pair(d, (tx, 190), f"NO. {prev['index']:03d}", f"NO. {cur['index']:03d}",
                  font("mono", 14), MUTED, roll, 10, "ls")
        roll_pair(d, (tx, 742), prev_name, name, font("serif", 74), PAPER, roll, 24, "ls")
        roll_pair(d, (tx, 786),
                  f"{prev['hex']}    {kit.rgb_text(prev)}    {kit.cmyk(prev)}    {prev['use_count']} combinations",
                  f"{cur['hex']}    {kit.rgb_text(cur)}    {kit.cmyk(cur)}    {cur['use_count']} combinations",
                  font("mono", 19), mix(PAPER, GRID, 0.66), roll, 10, "ls")
        d.text((px(tx), px(822)), "printed sets, numbered as printed in the book.",
               font=font("serif_italic", 19), fill=mix(PAPER, GRID, 0.55), anchor="ls")

    p5 = ease_out(seg(u, 2.66, 0.40))
    if p5 > 0:
        label(d, M, 890, "\u7d44\u307f\u5408\u308f\u305b", "combinations", 1.0, 22, PAPER, 11, p5)
        d.text((px(PW - M), px(890)), f"{HERO['use_count']} printed sets, from the book",
               font=font("sans", 12), fill=mix(PAPER, GRID, 0.6 * p5), anchor="rs")
        rule(d, M, 902, M + (PW - 2 * M) * ease_out(seg(u, 2.72, 0.45)), 902, LINE, 1)

    gap = 22
    cw = (PW - 2 * M - gap) / 2
    rows_y = (936, 1114, 1292)
    for i, num in enumerate(HERO["combos"][:6]):
        r, c = divmod(i, 2)
        p6 = ease_back(seg(u, 2.82 + 0.06 * i, 0.50), 1.2)
        if p6 <= 0.01:
            continue
        ids = COMBOS[num]
        mp = [ease_out(seg(u, 3.28 + 0.05 * i + 0.045 * j, 0.42)) for j in range(len(ids))]
        card(d, M + c * (cw + gap), rows_y[r], cw, f"No. {num:03d}", "combination", ids,
             alpha=min(1.0, p6), lift=(1 - p6) * 34, member_p=mp)

    bw = (PW - 2 * M) / len(COLORS)
    ps = ease_out(seg(u, 3.90, 0.55))
    if ps > 0:
        for i, c in enumerate(COLORS):
            if i / len(COLORS) > ps:
                break
            d.rectangle([px(M + i * bw), px(1520), px(M + (i + 1) * bw - 0.6), px(1572)],
                        fill=c["rgb"])
        d.rectangle([px(M), px(1520), px(PW - M), px(1572)],
                    outline=mix(PAPER, GRID, 0.14), width=max(1, px(1)))
        cap = ease_out(seg(u, 3.98, 0.4))
        d.text((px(M), px(1504)), "the book's inks, in printed order",
               font=font("serif_italic", 17), fill=mix(PAPER, GRID, 0.5 * cap), anchor="ls")
        d.text((px(PW - M), px(1504)), f"No. {HERO['index']:03d} of 159",
               font=font("mono", 12), fill=mix(ACCENT_TEXT, GRID, cap), anchor="rs")

    pm = ease_out(seg(u, 4.34, 0.40))
    if pm > 0:
        mx = M + (HERO["index"] - 0.5) * bw
        d.rectangle([px(mx - 1.6), px(1512), px(mx + 1.6), px(1580)], fill=mix(ACCENT, GRID, pm))
        d.rectangle([px(mx - 6), px(1512), px(mx + 6), px(1518)], fill=mix(ACCENT, GRID, pm))

    return push(finish(img), seg(u, 4.9, 1.5), z=0.035, cx=0.5, cy=0.45)


# ------------------------------------------------------------------ 4. harmonies

def scene_harmony(t, dur, rate=1.0):
    u = t * rate
    img = canvas(GRID)
    d = ImageDraw.Draw(img)
    corner_ticks(d, 30, 18, 0.24, ease_out(seg(u, 0.0, 0.5)))

    pl = ease_out(seg(u, 0.0, 0.4))
    label(d, M - (1 - pl) * 30, 108, "\u914d\u8272", "harmonies", 1.0, 22, PAPER, 11, pl)
    d.text((px(PW - M), px(108)), "rotated in LCh \u00b7 snapped to 159 inks \u00b7 \u0394E \u2265 7",
           font=font("sans", 12), fill=mix(PAPER, GRID, 0.6 * pl), anchor="rs")
    rule(d, M, 120, M + (PW - 2 * M) * ease_out(seg(u, 0.06, 0.42)), 120, LINE, 1)

    k, f = None, 0.0
    if FAM_START <= u < FAM_START + FAM_DT * len(HS):
        k = int((u - FAM_START) / FAM_DT)
        f = (u - FAM_START - k * FAM_DT) / FAM_DT
    sweep = ease_out(min(1.0, f / 0.55))

    cx, cy, r = PW / 2, 610, 296
    draw_wheel(d, cx, cy, r, u)

    if k is not None:
        for idx in HS[k]["ids"][1:]:
            _l, _c, hue = colour.LCH[idx]
            delta = ((hue - BASE_HUE + 180) % 360) - 180
            arc(d, cx, cy, r * 0.62, BASE_HUE, BASE_HUE + delta * sweep,
                mix(PAPER, GRID, 0.80), 2.4)
            ax = cx + (r + 24) * math.cos(math.radians(BASE_HUE + delta))
            ay = cy - (r + 24) * math.sin(math.radians(BASE_HUE + delta))
            d.line([px(cx + 108 * math.cos(math.radians(BASE_HUE + delta * sweep))),
                    px(cy - 108 * math.sin(math.radians(BASE_HUE + delta * sweep))),
                    px(ax), px(ay)], fill=mix(PAPER, GRID, 0.16), width=max(1, px(1)))
            rr = 6 + 3 * sweep
            d.ellipse([px(ax - rr), px(ay - rr), px(ax + rr), px(ay + rr)],
                      fill=BY_INDEX[idx]["rgb"], outline=mix(PAPER, GRID, 0.5), width=max(1, px(1)))

    # Every rule at once, sweeping outward — drawn before the disc and its labels so the
    # rings never cross the readout.
    burst = ease_out(seg(u, 4.05, 0.60))
    if burst > 0.01:
        for bi, fam in enumerate(HS):
            band = r * (0.40 + 0.085 * bi) * lerp(0.82, 1.0, burst)
            for idx in fam["ids"][1:]:
                _l2, _c2, h2 = colour.LCH[idx]
                del2 = ((h2 - BASE_HUE + 180) % 360) - 180
                arc(d, cx, cy, band, BASE_HUE, BASE_HUE + del2,
                    mix(PAPER, GRID, 0.32 * burst), 1.6)

    p2 = ease_back(seg(u, 0.42, 0.45), 1.4)
    disc = 104 * lerp(0.82, 1.0, p2)
    if p2 > 0:
        d.ellipse([px(cx - disc), px(cy - disc), px(cx + disc), px(cy + disc)], fill=HERO["rgb"],
                  outline=mix(INK, GRID, 0.6), width=max(1, px(1)))
        l, ch, hue = colour.LCH[2]
        d.text((px(cx), px(cy + disc + 46)), f"L{l:.0f}   C{ch:.0f}   h{hue:.0f}",
               font=font("mono", 14), fill=mix(PAPER, GRID, 0.66), anchor="ms")
        d.text((px(cx), px(cy + disc + 76)), "No. 002  Corinthian Pink",
               font=font("serif_italic", 18), fill=mix(PAPER, GRID, 0.55), anchor="ms")
        d.text((px(cx), px(cy + r + 104)), "every tick is one of the book's inks, placed by its hue",
               font=font("serif_italic", 17), fill=mix(PAPER, GRID, 0.5), anchor="ms")

    gap = 20
    cw = (PW - 2 * M - gap) / 2
    for i, h in enumerate(HS[:6]):
        col, row = i % 2, i // 2
        pa = ease_back(seg(u, 0.85 + 0.06 * i, 0.5), 1.2)
        if pa <= 0.01:
            continue
        if k is not None:
            a = 1.0 if i == k else 0.40
        else:
            a = 0.55 if u < FAM_START + FAM_DT * len(HS) else 1.0
        mp = [ease_out(seg(u, 0.85 + 0.06 * i + 0.05 * j, 0.42)) for j in range(len(h["ids"]))]
        card(d, M + col * (cw + gap), 1080 + row * 140, cw, h["family"], h["jp"], h["ids"],
             alpha=min(1.0, pa) * a, lift=(1 - pa) * 26, footer=False, en_font="cjk",
             en_size=10, member_p=mp)
        if k is not None and i == k:
            bx, by = M + col * (cw + gap), 1080 + row * 140
            d.rectangle([px(bx - 5), px(by - 5), px(bx + cw + 5), px(by + CARD_H + 5)],
                        outline=mix(ACCENT, GRID, 0.75 * sweep), width=max(1, px(2)))

    pc = ease_out(seg(u, 0.75, 0.5))
    d.text((px(M), px(1548)), "Six schemes. Each member is a hue rotation,",
           font=font("serif_italic", 19), fill=mix(PAPER, GRID, 0.5 * pc), anchor="ls")
    d.text((px(M), px(1580)), "snapped to the ink nearest the target.",
           font=font("serif_italic", 19), fill=mix(PAPER, GRID, 0.5 * pc), anchor="ls")

    l1, ch_, hue_ = colour.LCH[2]
    ledger = [
        ("base", f"No. {HERO['index']:03d}   L{l1:.0f}  C{ch_:.0f}  h{hue_:.0f}"),
        ("rule", "hue rotation in LCh, CIEDE2000"),
        ("snap", "nearest of 159 inks \u00b7 \u0394E \u2265 7"),
    ]
    for j, (tag, val) in enumerate(ledger):
        pj = ease_out(seg(u, 2.10 + 0.10 * j, 0.4))
        if pj <= 0.01:
            continue
        ly = 1650 + 34 * j
        tracked(d, (M, ly), tag.upper(), font("sans", 10), mix(PAPER, GRID, 0.42 * pj), 2.0, "ls")
        d.text((px(M + 96), px(ly)), val, font=font("mono", 13),
               fill=mix(PAPER, GRID, 0.68 * pj), anchor="ls")

    return push(finish(img), seg(u, 4.6, 3.4), z=0.04, cx=0.5, cy=0.5)


# ------------------------------------------------------------------ 5. end card

def scene_end(t, dur, rate=1.0):
    u = t * rate
    img = canvas(PAPER)
    d = ImageDraw.Draw(img)
    plate_frame(d, 44, 0.20, ease_out(seg(u, 0.0, 0.6)))

    glyphs = "\u914d\u8272"
    fs = font("cjk", 108)
    widths = [d.textlength(g, font=fs) for g in glyphs]
    tracking = px(9)
    x = px(PW / 2) - (sum(widths) + tracking) / 2
    for i, g in enumerate(glyphs):
        start = 0.04 + 0.07 * i
        pa = clamp(seg(u, start, 0.22))
        pb = ease_back(seg(u, start, 0.5), 1.6)
        if pa > 0:
            d.text((x, px(760 + (1 - pb) * 46)), g, font=fs, fill=mix(INK, PAPER, pa), anchor="ls")
        x += widths[i] + tracking

    p2 = ease_out(seg(u, 0.24, 0.5))
    tracked(d, (PW / 2, 816), "HAISHOKU", font("sans", 22), mix(INK, PAPER, 0.72 * p2),
            lerp(20, 8, p2), "ms")

    p3 = ease_out(seg(u, 0.44, 0.5))
    tracked(d, (PW / 2, 890 + (1 - p3) * 12), "159 INKS  \u00b7  348 COMBINATIONS  \u00b7  OFFLINE",
            font("sans", 14), mix(INK, PAPER, 0.78 * p3), 3.0, "ms")
    p4 = ease_out(seg(u, 0.58, 0.5))
    d.text((px(PW / 2), px(940 + (1 - p4) * 10)), "macOS and Windows", font=font("serif", 25),
           fill=mix(kit.MUTED_INK, PAPER, p4), anchor="ms")

    n = len(COLORS)
    small = (PW - 2 * M) / n
    p5 = ease_out(seg(u, 0.82, 0.62))
    collapse = ease_in_out(seg(u, 2.30, 0.55))
    if p5 > 0:
        top_y, bottom_y = 1150, 1214
        for i, c in enumerate(COLORS):
            hgt = 64 * ease_back(seg(u, 0.82 + 0.0016 * i, 0.5), 1.3)
            if hgt <= 0.5:
                continue
            sx = M + i * small + (1 - p5) * PW
            left = lerp(sx, PW / 2 - 150 + (i / n) * 300, collapse)
            wide = lerp(small - 1, 300 / n, collapse)
            top = lerp(bottom_y - hgt, 1182, collapse)
            bottom = lerp(bottom_y, 1183, collapse)
            d.rectangle([px(left), px(top), px(left + max(wide, 0.6)), px(bottom)],
                        fill=mix(PAPER, c["rgb"], collapse))
        if collapse > 0.01:
            rule(d, PW / 2 - 150, 1182, PW / 2 + 150, 1182, mix(INK, PAPER, collapse), 2)
        cap = ease_out(seg(u, 1.30, 0.5)) * (1 - collapse)
        if cap > 0.02:
            tracked(d, (PW / 2, 1262), "EVERY INK IN THE BOOK", font("sans", 10),
                    mix(INK, PAPER, 0.42 * cap), 2.4, "ms")

    return push(finish(img), seg(u, 2.9, 1.7), z=0.03)
