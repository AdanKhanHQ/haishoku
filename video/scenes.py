"""The five scenes of the Haishoku launch film.

Every frame is drawn whole for a local time, so the film and the review stills run the same
code. Each scene is choreographed in "scene seconds" and `rate` compresses that choreography
for the teaser, instead of keeping a second copy of the timing.

Motion is carried by the app's own material — ink chips, colour bands, the hue ring, the
type that labels them — so the film moves without ever becoming a screen recording.
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

import colour
import kit
from kit import (
    ACCENT, ACCENT_TEXT, BY_INDEX, CARD, COMBOS, COLORS, GRID, H, INK, LINE, MUTED,
    MUTED_INK, PAPER, W, card, chip, chrome, font, label, mix, px, rule,
    split_name, tracked,
)

S = kit.S
HERO = BY_INDEX[2]  # Corinthian Pink


# ------------------------------------------------------------------ easing

def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def seg(t, start, dur):
    """0..1 progress through a window, clamped at both ends."""
    return clamp((t - start) / dur) if dur > 0 else float(t >= start)


def ease_out(p):
    return 1 - (1 - p) ** 3


def ease_in(p):
    return p * p * p


def ease_in_out(p):
    return 3 * p * p - 2 * p * p * p


def ease_back(p, s=1.4):
    """Overshoot: settles a touch past its mark, then holds. This is what makes a move land."""
    q = p - 1.0
    return 1 + (s + 1) * q * q * q + s * q * q


def lerp(a, b, p):
    return a + (b - a) * p


def push(img, p, z=0.045, cx=0.5, cy=0.5):
    """A camera push: crop and rescale, so every edge moves for the whole scene."""
    if p <= 0.0:
        return img
    zz = 1 + z * p
    w, h = int(W / zz), int(H / zz)
    left = int(clamp(cx * W - w / 2, 0, W - w))
    top = int(clamp(cy * H - h / 2, 0, H - h))
    return img.crop((left, top, left + w, top + h)).resize((W, H), Image.LANCZOS)


# ------------------------------------------------------------------ furniture

def plate_frame(d, inset=44, alpha=0.20, p=1.0):
    """Gauges in the paper margin: they draw on from the corners."""
    if p <= 0.0:
        return
    col = mix(INK, PAPER, alpha * p)
    e = inset + (1 - p) * 34
    for a, b, c_, f in ((e, e, W - e, e), (e, H - e, W - e, H - e),
                        (e, e, e, H - e), (W - e, e, W - e, H - e)):
        rule(d, a, b, c_, f, col, 1)


def corner_ticks(d, inset=28, length=16, alpha=0.24, p=1.0):
    """Printers' registration corners on the dark scenes: craft, at almost no cost."""
    if p <= 0.0:
        return
    col = mix(PAPER, GRID, alpha * p)
    for x, y, sx, sy in ((inset, inset, 1, 1), (W - inset, inset, -1, 1),
                         (inset, H - inset, 1, -1), (W - inset, H - inset, -1, -1)):
        rule(d, x, y, x + length * sx, y, col, 1)
        rule(d, x, y, x, y + length * sy, col, 1)


def dim_rect(img, box, color, a):
    """Blend a rectangle of the frame toward a flat colour — the index's spotlight."""
    if a <= 0.0:
        return
    x1, y1, x2, y2 = [px(v) for v in box]
    region = img.crop((x1, y1, x2, y2))
    overlay = Image.new("RGB", region.size, color)
    img.paste(Image.blend(region, overlay, clamp(a)), (x1, y1))


# ------------------------------------------------------------------ 1. logo

def scene_logo(t, dur, rate=1.0):
    u = t * rate
    img = kit.canvas(PAPER)
    d = ImageDraw.Draw(img)
    plate_frame(d, 44, 0.22, ease_out(seg(u, 0.0, 0.6)))

    # 配色 lands glyph by glyph, each with a small overshoot.
    glyphs = "\u914d\u8272"
    fs = font("cjk", 168)
    widths = [d.textlength(g, font=fs) for g in glyphs]
    tracking = px(14)
    x = px(W / 2) - (sum(widths) + tracking) / 2
    for i, g in enumerate(glyphs):
        start = 0.10 + 0.10 * i
        pa = clamp(seg(u, start, 0.26))
        pb = ease_back(seg(u, start, 0.62), 1.7)
        if pa > 0:
            d.text((x, px(468 + (1 - pb) * 78)), g, font=fs, fill=mix(INK, PAPER, pa), anchor="ls")
        x += widths[i] + tracking

    p2 = ease_out(seg(u, 0.62, 0.50))
    rule(d, W / 2 - 86 * p2, 512, W / 2 + 86 * p2, 512, mix(INK, PAPER, 0.42 * p2), 1)

    # The wordmark's tracking collapses as it fades up: the letters move even while still.
    p3 = ease_out(seg(u, 0.70, 0.62))
    tracked(d, (W / 2, 562), "HAISHOKU", font("sans", 26), mix(INK, PAPER, 0.74 * p3),
            lerp(26, 9, p3), "ms")

    p4 = ease_out(seg(u, 0.92, 0.55))
    d.text((px(W / 2), px(612 + (1 - p4) * 14)), "A Dictionary of Color Combinations",
           font=font("serif_italic", 24), fill=mix(MUTED_INK, PAPER, p4), anchor="ms")

    return push(kit.finish(img), ease_in(seg(u, 1.5, 1.1)), z=0.06)


# ------------------------------------------------------------------ 2. index

def grid_layout(cols=12, x0=78, y0=158, gap=10, h=112):
    w = (W - 2 * x0 - gap * (cols - 1)) / cols
    rows = int((H - y0 - 34) // (h + gap))
    return w, h, rows, x0, y0, gap


def scene_index(t, dur, typed="", rate=1.0):
    u = t * rate
    img = kit.canvas(GRID)
    d = ImageDraw.Draw(img)

    # The cut lands on a full grid, not on an empty one: the chips are already dimly there and
    # snap up to full while the chrome drops in over them.
    py = ease_back(seg(u, 0.06, 0.38), 1.2)
    query = typed
    hint = (f"1 match for \u201c{typed}\u201d" if typed else
            "159 colours \u00b7 348 combinations \u00b7 0 favourites")
    chrome(d, W, query=query, hint=hint, y=-46 + 46 * py)

    pl = ease_out(seg(u, 0.10, 0.42))
    label(d, 78 - (1 - pl) * 34, 138, "\u7d22\u5f15", "index", 1.0, 15, PAPER, 10, pl)
    d.text((px(W - 78), px(138)), "all 159 inks \u00b7 click one for its combinations",
           font=font("sans", 11), fill=mix(PAPER, GRID, 0.6 * pl), anchor="rs")
    rule(d, 78, 148, 78 + (W - 156) * ease_out(seg(u, 0.16, 0.46)), 148, LINE, 1)

    w, h, rows, x0, y0, gap = grid_layout()
    band = lerp(-0.12, 1.12, ease_in_out(seg(u, 0.92, 1.55)))
    sweeping = 0.92 <= u <= 2.52
    for i in range(rows * 12):
        r, col = divmod(i, 12)
        # Every chip is on screen from the first frame, dimmed and low: the cut lands on a full
        # grid, and the cascade is the grid settling rather than the grid arriving out of black.
        p = ease_out(seg(u, -0.10 + 0.010 * r + 0.016 * col, 0.46))
        glow = 0.0
        if sweeping:
            pos = (col + r * 1.25) / (11 + (rows - 1) * 1.25)
            glow = min(1.0, 1.30 * math.exp(-((pos - band) / 0.135) ** 2))
        chip(d, x0 + col * (w + gap), y0 + r * (h + gap) + (1 - p) * 40 - glow * 12, w, h,
             COLORS[i], alpha=0.58 + 0.42 * p, glow=glow)

    # The query resolves: everything but the match recedes, then the callout lands.
    pd = ease_in_out(seg(u, 3.10, 0.36))
    hx, hy = x0 + (w + gap), y0
    if pd > 0:
        dim_rect(img, (x0 - 10, y0 - 10, W - x0 + 10, y0 + rows * (h + gap) + 4), GRID, 0.62 * pd)
        chip(d, hx, hy, w, h, HERO, alpha=1.0, glow=0.12)

        pr = ease_out(seg(u, 3.42, 0.34))
        g = 5 + 9 * pr
        d.rectangle([px(hx - g), px(hy - g), px(hx + w + g), px(hy + h + g)],
                    outline=mix(PAPER, GRID, 0.85 * pr), width=max(1, px(2)))

    pc = ease_out(seg(u, 3.34, 0.44))
    if pc > 0:
        bx, by = hx + w + 62, hy + 4
        d.rectangle([px(bx), px(by), px(bx + 330), px(by + 128)],
                    fill=mix(CARD, GRID, pc), outline=mix(PAPER, GRID, 0.22 * pc),
                    width=max(1, px(1)))
        rule(d, hx + w + 8, hy + h / 2, bx, hy + h / 2, mix(PAPER, GRID, 0.4 * pc), 1)
        d.text((px(bx + 18), px(by + 34)), f"NO. {HERO['index']:03d}", font=font("mono", 11),
               fill=mix(ACCENT_TEXT, GRID, pc), anchor="ls")
        d.text((px(bx + 18), px(by + 74)), HERO["name"], font=font("serif", 28),
               fill=mix(PAPER, GRID, pc), anchor="ls")
        d.text((px(bx + 18), px(by + 104)), f"{HERO['hex']}    {HERO['use_count']} combinations",
               font=font("mono", 12), fill=mix(MUTED, GRID, pc), anchor="ls")

    return push(kit.finish(img), seg(u, 0.9, 3.2), z=0.035)


# ------------------------------------------------------------------ 3. detail

DETAIL_SEQ = [(1.30, BY_INDEX[49]), (1.62, BY_INDEX[120]), (1.94, BY_INDEX[114]), (2.26, HERO)]


def ink_state(u):
    """(current ink, previous ink, roll progress) through the ink montage."""
    cur, prev, at = HERO, HERO, None
    for start, c in DETAIL_SEQ:
        if u >= start:
            prev, cur, at = cur, c, start
    return cur, prev, (seg(u, at, 0.13) if at is not None else 1.0)


def roll_pair(d, xy, prev_s, cur_s, f, color, e, dy=14, anchor="ls"):
    """A value rolling over: the old one leaves upward while the new one rises into place."""
    if e < 0.999:
        d.text((px(xy[0]), px(xy[1] - dy * e)), prev_s, font=f, fill=mix(color, GRID, 1 - e),
               anchor=anchor)
    if e > 0.001:
        d.text((px(xy[0]), px(xy[1] + dy * (1 - e))), cur_s, font=f, fill=mix(color, GRID, e),
               anchor=anchor)


def scene_detail(t, dur, rate=1.0):
    u = t * rate
    cur, prev, roll = ink_state(u)
    name, _variant = split_name(cur["name"])
    prev_name, _ = split_name(prev["name"])

    img = kit.canvas(GRID)
    d = ImageDraw.Draw(img)
    chrome(d, W, query=name, hint=f"1 match for \u201c{name}\u201d",
           y=-34 + 34 * ease_back(seg(u, 0.0, 0.30), 1.15))

    # This scene is cut into mid-move: the swatch is already on screen at half strength.
    x, y, size = 78, 104, 300
    p0 = ease_out(seg(u, 0.0, 0.38))
    yy = y + (1 - p0) * 20
    d.rectangle([px(x), px(yy), px(x + size), px(yy + size)],
                fill=mix(cur["rgb"], GRID, 0.55 + 0.45 * p0), outline=mix(INK, GRID, 0.5),
                width=max(1, px(1)))

    # The swatch cuts to each new ink; a ring confirms the last one.
    pf = seg(u, DETAIL_SEQ[-1][0], 0.55)
    if 0.0 < pf < 1.0:
        g = 8 + 46 * ease_out(pf)
        d.rectangle([px(x - g), px(y - g), px(x + size + g), px(y + size + g)],
                    outline=mix(ACCENT, GRID, 1 - pf), width=max(1, px(2)))

    tx = x + size + 46
    if u < DETAIL_SEQ[0][0]:
        pa = ease_out(seg(u, 0.02, 0.30))
        tracked(d, (tx, 140), f"NO. {HERO['index']:03d}", font("mono", 13),
                mix(MUTED, GRID, pa), 2.0, "ls")
        base, _v = split_name(HERO["name"])
        f_name = font("serif", 62)
        cursor = tx
        for k, ch in enumerate(base):
            start = 0.10 + 0.012 * k
            pk = ease_out(seg(u, start, 0.26))
            yb = 214 + (1 - ease_back(seg(u, start, 0.55), 1.5)) * 34
            if pk > 0:
                d.text((px(cursor), px(yb)), ch, font=f_name, fill=mix(PAPER, GRID, pk), anchor="ls")
            cursor += d.textlength(ch, font=f_name) / S
        p3 = ease_out(seg(u, 0.44, 0.30))
        meta = f"{HERO['hex']}    {kit.rgb_text(HERO)}    {kit.cmyk(HERO)}    {HERO['use_count']} combinations"
        d.text((px(tx), px(256 + (1 - p3) * 10)), meta, font=font("mono", 19),
               fill=mix(PAPER, GRID, 0.66 * p3), anchor="ls")
        d.text((px(tx), px(298 + (1 - p3) * 8)), "printed sets, numbered as printed in the book.",
               font=font("serif_italic", 17), fill=mix(PAPER, GRID, 0.55 * p3), anchor="ls")
    else:
        roll_pair(d, (tx, 140), f"NO. {prev['index']:03d}", f"NO. {cur['index']:03d}",
                  font("mono", 13), MUTED, roll, 10, "ls")
        roll_pair(d, (tx, 214), prev_name, name, font("serif", 62), PAPER, roll, 22, "ls")
        roll_pair(d, (tx, 256),
                  f"{prev['hex']}    {kit.rgb_text(prev)}    {kit.cmyk(prev)}    {prev['use_count']} combinations",
                  f"{cur['hex']}    {kit.rgb_text(cur)}    {kit.cmyk(cur)}    {cur['use_count']} combinations",
                  font("mono", 19), mix(PAPER, GRID, 0.66), roll, 10, "ls")
        d.text((px(tx), px(298)), "printed sets, numbered as printed in the book.",
               font=font("serif_italic", 17), fill=mix(PAPER, GRID, 0.55), anchor="ls")

    p5 = ease_out(seg(u, 2.66, 0.40))
    if p5 > 0:
        label(d, 78, 440, "\u7d44\u307f\u5408\u308f\u305b", "combinations", 1.0, 15, PAPER, 10, p5)
        d.text((px(W - 78), px(440)), f"{HERO['use_count']} printed sets, from the book",
               font=font("sans", 11), fill=mix(PAPER, GRID, 0.6 * p5), anchor="rs")
        rule(d, 78, 450, 78 + (W - 156) * ease_out(seg(u, 2.72, 0.45)), 450, LINE, 1)

    gap = 20
    cw = (W - 2 * 78 - 2 * gap) / 3
    rows_y = (486, 662)
    for i, num in enumerate(HERO["combos"][:6]):
        r, c = divmod(i, 3)
        p6 = ease_back(seg(u, 2.82 + 0.06 * i, 0.50), 1.2)
        if p6 <= 0.01:
            continue
        ids = COMBOS[num]
        mp = [ease_out(seg(u, 3.28 + 0.05 * i + 0.045 * j, 0.42)) for j in range(len(ids))]
        card(d, 78 + c * (cw + gap), rows_y[r], cw, f"No. {num:03d}", "combination", ids,
             alpha=min(1.0, p6), lift=(1 - p6) * 34, member_p=mp)

    # The whole book, in printed order, with this ink marked on it.
    bw = (W - 156) / len(COLORS)
    ps = ease_out(seg(u, 3.90, 0.55))
    if ps > 0:
        for i, c in enumerate(COLORS):
            if i / len(COLORS) > ps:
                break
            d.rectangle([px(78 + i * bw), px(870), px(78 + (i + 1) * bw - 0.6), px(912)],
                        fill=c["rgb"])
        d.rectangle([px(78), px(870), px(W - 78), px(912)],
                    outline=mix(PAPER, GRID, 0.14), width=max(1, px(1)))
        cap = ease_out(seg(u, 3.98, 0.4))
        d.text((px(78), px(856)), "the book's inks, in printed order",
               font=font("serif_italic", 14), fill=mix(PAPER, GRID, 0.5 * cap), anchor="ls")
        d.text((px(W - 78), px(856)), f"No. {HERO['index']:03d} of 159",
               font=font("mono", 11), fill=mix(ACCENT_TEXT, GRID, cap), anchor="rs")

    pm = ease_out(seg(u, 4.34, 0.40))
    if pm > 0:
        mx = 78 + (HERO["index"] - 0.5) * bw
        d.rectangle([px(mx - 1.4), px(864), px(mx + 1.4), px(918)], fill=mix(ACCENT, GRID, pm))
        d.rectangle([px(mx - 5), px(864), px(mx + 5), px(869)], fill=mix(ACCENT, GRID, pm))

    return push(kit.finish(img), seg(u, 4.9, 1.5), z=0.045, cx=0.4, cy=0.55)


# ------------------------------------------------------------------ 4. harmonies

HS = colour.harmonies(2)
BASE_HUE = colour.LCH[2][2]
FAM_START, FAM_DT = 1.30, 0.42
CARD_H = 136  # kit.card's height with footer=False


def arc(d, cx, cy, r, a0, a1, fill, width=2):
    steps = max(2, int(abs(a1 - a0) / 2.5))
    pts = [(px(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / steps))),
            px(cy - r * math.sin(math.radians(a0 + (a1 - a0) * k / steps)))) for k in range(steps + 1)]
    if len(pts) > 1:
        d.line(pts, fill=fill, width=max(1, px(width)), joint="curve")


def draw_wheel(d, cx, cy, r, u):
    spin = lerp(-10.0, 6.0, seg(u, 0.0, 7.0))
    for i, c in enumerate(COLORS):
        p = ease_back(seg(u, 0.02 + 0.0017 * i, 0.55), 1.25)
        if p <= 0:
            continue
        _l, ch, hue = colour.LCH[c["index"]]
        ang = math.radians(hue + spin)
        inner = lerp(r * 0.10, r - 10 - min(ch, 70) * 0.42, p)
        x1, y1 = cx + inner * math.cos(ang), cy - inner * math.sin(ang)
        x2, y2 = cx + r * math.cos(ang), cy - r * math.sin(ang)
        d.line([px(x1), px(y1), px(x2), px(y2)], fill=c["rgb"], width=max(2, px(2.6)))


def scene_harmony(t, dur, rate=1.0):
    u = t * rate
    img = kit.canvas(GRID)
    d = ImageDraw.Draw(img)
    corner_ticks(d, 28, 16, 0.24, ease_out(seg(u, 0.0, 0.5)))

    pl = ease_out(seg(u, 0.0, 0.4))
    label(d, 78 - (1 - pl) * 30, 96, "\u914d\u8272", "harmonies", 1.0, 15, PAPER, 10, pl)
    d.text((px(W - 78), px(96)), "rotated in LCh \u00b7 snapped to 159 inks \u00b7 \u0394E \u2265 7",
           font=font("sans", 11), fill=mix(PAPER, GRID, 0.6 * pl), anchor="rs")
    rule(d, 78, 106, 78 + (W - 156) * ease_out(seg(u, 0.06, 0.42)), 106, LINE, 1)

    # Which family is being explained, and how far through its sweep we are.
    k, f = None, 0.0
    if FAM_START <= u < FAM_START + FAM_DT * len(HS):
        k = int((u - FAM_START) / FAM_DT)
        f = (u - FAM_START - k * FAM_DT) / FAM_DT
    focus = 0.0 if k is None else 1.0
    sweep = ease_out(min(1.0, f / 0.55))

    cx, cy, r = 400, 560, 250
    draw_wheel(d, cx, cy, r, u)

    # The hue ring carries the argument: arcs from the base hue out to each member.
    if k is not None:
        for idx in HS[k]["ids"][1:]:
            _l, _c, hue = colour.LCH[idx]
            delta = ((hue - BASE_HUE + 180) % 360) - 180
            arc(d, cx, cy, r * 0.62, BASE_HUE, BASE_HUE + delta * sweep,
                mix(PAPER, GRID, 0.80), 2.4)
            ax = cx + (r + 22) * math.cos(math.radians(BASE_HUE + delta))
            ay = cy - (r + 22) * math.sin(math.radians(BASE_HUE + delta))
            d.line([px(cx + 96 * math.cos(math.radians(BASE_HUE + delta * sweep))),
                    px(cy - 96 * math.sin(math.radians(BASE_HUE + delta * sweep))),
                    px(ax), px(ay)], fill=mix(PAPER, GRID, 0.16), width=max(1, px(1)))
            rr = 5 + 3 * sweep
            d.ellipse([px(ax - rr), px(ay - rr), px(ax + rr), px(ay + rr)],
                      fill=BY_INDEX[idx]["rgb"], outline=mix(PAPER, GRID, 0.5), width=max(1, px(1)))

    p2 = ease_back(seg(u, 0.42, 0.45), 1.4)
    disc = 86 * lerp(0.82, 1.0, p2)
    if p2 > 0:
        d.ellipse([px(cx - disc), px(cy - disc), px(cx + disc), px(cy + disc)], fill=HERO["rgb"],
                  outline=mix(INK, GRID, 0.6), width=max(1, px(1)))
        l, ch, hue = colour.LCH[2]
        d.text((px(cx), px(cy + disc + 44)), f"L{l:.0f}   C{ch:.0f}   h{hue:.0f}",
               font=font("mono", 12), fill=mix(PAPER, GRID, 0.66), anchor="ms")
        d.text((px(cx), px(cy + disc + 70)), "No. 002  Corinthian Pink",
               font=font("serif_italic", 15), fill=mix(PAPER, GRID, 0.55), anchor="ms")
        d.text((px(cx), px(cy + r + 96)), "every tick is one of the book's inks, placed by its hue",
               font=font("serif_italic", 15), fill=mix(PAPER, GRID, 0.5), anchor="ms")

    x0, gap = 790, 20
    cw = (W - 78 - x0 - gap * 2) / 3
    for i, h in enumerate(HS[:6]):
        col, row = i % 3, i // 3
        pa = ease_back(seg(u, 0.85 + 0.06 * i, 0.5), 1.2)
        if pa <= 0.01:
            continue
        if k is not None:
            a = 1.0 if i == k else 0.40
        else:
            a = 0.55 if u < FAM_START + FAM_DT * len(HS) else 1.0
        mp = [ease_out(seg(u, 0.85 + 0.06 * i + 0.05 * j, 0.42)) for j in range(len(h["ids"]))]
        card(d, x0 + col * (cw + gap), 176 + row * 200, cw, h["family"], h["jp"], h["ids"],
             alpha=min(1.0, pa) * a, lift=(1 - pa) * 26, footer=False, en_font="cjk",
             en_size=10, member_p=mp)
        if k is not None and i == k:
            bx, by = x0 + col * (cw + gap), 176 + row * 200
            d.rectangle([px(bx - 5), px(by - 5), px(bx + cw + 5), px(by + CARD_H + 5)],
                        outline=mix(ACCENT, GRID, 0.75 * sweep), width=max(1, px(2)))

    # Every rule at once, sweeping outward: the ring closes the argument before the cut.
    burst = ease_out(seg(u, 4.05, 0.60))
    if burst > 0.01:
        for bi, fam in enumerate(HS):
            band = r * (0.40 + 0.085 * bi) * lerp(0.82, 1.0, burst)
            for idx in fam["ids"][1:]:
                _l2, _c2, h2 = colour.LCH[idx]
                del2 = ((h2 - BASE_HUE + 180) % 360) - 180
                arc(d, cx, cy, band, BASE_HUE, BASE_HUE + del2,
                    mix(PAPER, GRID, 0.32 * burst), 1.6)

    pc = ease_out(seg(u, 0.75, 0.5))
    d.text((px(x0), px(608)), "Six schemes. Each member is a hue rotation,",
           font=font("serif_italic", 17), fill=mix(PAPER, GRID, 0.5 * pc), anchor="ls")
    d.text((px(x0), px(636)), "snapped to the ink nearest the target.",
           font=font("serif_italic", 17), fill=mix(PAPER, GRID, 0.5 * pc), anchor="ls")

    # The method, typed out under the cards: the rule the picture is following.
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
        ly = 726 + 30 * j
        tracked(d, (x0, ly), tag.upper(), font("sans", 9), mix(PAPER, GRID, 0.42 * pj), 1.8, "ls")
        d.text((px(x0 + 86), px(ly)), val, font=font("mono", 12),
               fill=mix(PAPER, GRID, 0.68 * pj), anchor="ls")

    return push(kit.finish(img), seg(u, 4.6, 3.4), z=0.05, cx=0.32, cy=0.5)


# ------------------------------------------------------------------ 5. end card

def scene_end(t, dur, rate=1.0):
    u = t * rate
    img = kit.canvas(PAPER)
    d = ImageDraw.Draw(img)
    plate_frame(d, 44, 0.20, ease_out(seg(u, 0.0, 0.6)))

    glyphs = "\u914d\u8272"
    fs = font("cjk", 84)
    widths = [d.textlength(g, font=fs) for g in glyphs]
    tracking = px(7)
    x = px(W / 2) - (sum(widths) + tracking) / 2
    for i, g in enumerate(glyphs):
        start = 0.04 + 0.07 * i
        pa = clamp(seg(u, start, 0.22))
        pb = ease_back(seg(u, start, 0.5), 1.6)
        if pa > 0:
            d.text((x, px(400 + (1 - pb) * 46)), g, font=fs, fill=mix(INK, PAPER, pa), anchor="ls")
        x += widths[i] + tracking

    p2 = ease_out(seg(u, 0.24, 0.5))
    tracked(d, (W / 2, 450), "HAISHOKU", font("sans", 20), mix(INK, PAPER, 0.72 * p2),
            lerp(18, 7, p2), "ms")

    p3 = ease_out(seg(u, 0.44, 0.5))
    tracked(d, (W / 2, 508 + (1 - p3) * 12), "159 INKS  \u00b7  348 COMBINATIONS  \u00b7  OFFLINE",
            font("sans", 13), mix(INK, PAPER, 0.78 * p3), 3.2, "ms")
    p4 = ease_out(seg(u, 0.58, 0.5))
    d.text((px(W / 2), px(552 + (1 - p4) * 10)), "macOS and Windows", font=font("serif", 22),
           fill=mix(MUTED_INK, PAPER, p4), anchor="ms")

    # Every ink in the book, in one strip, then collapsed to a single hairline.
    n = len(COLORS)
    small = (W - 156) / n
    p5 = ease_out(seg(u, 0.82, 0.62))
    collapse = ease_in_out(seg(u, 2.30, 0.55))
    if p5 > 0:
        top_y, bottom_y = 692, 754
        for i, c in enumerate(COLORS):
            hgt = 62 * ease_back(seg(u, 0.82 + 0.0016 * i, 0.5), 1.3)
            if hgt <= 0.5:
                continue
            sx = 78 + i * small + (1 - p5) * W
            left = lerp(sx, W / 2 - 110 + (i / n) * 220, collapse)
            wide = lerp(small - 1, 220 / n, collapse)
            top = lerp(bottom_y - hgt, 722, collapse)
            bottom = lerp(bottom_y, 723, collapse)
            d.rectangle([px(left), px(top), px(left + max(wide, 0.6)), px(bottom)],
                        fill=mix(PAPER, c["rgb"], collapse))
        # The strip resolves into one rule: the slivers fade as the line closes under them.
        if collapse > 0.01:
            rule(d, W / 2 - 110, 722, W / 2 + 110, 722, mix(INK, PAPER, collapse), 2)
        cap = ease_out(seg(u, 1.30, 0.5)) * (1 - collapse)
        if cap > 0.02:
            tracked(d, (W / 2, 786), "EVERY INK IN THE BOOK", font("sans", 9),
                    mix(INK, PAPER, 0.42 * cap), 2.2, "ms")

    return push(kit.finish(img), seg(u, 2.9, 1.7), z=0.03)
