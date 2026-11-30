"""Colour science ported from src-tauri/src/color.rs and harmonies.rs.

The film shows harmony palettes, so it computes them the way the app does: rotate in LCh,
snap to the nearest of the book's 159 inks at ΔE >= 7, refuse repeats. Porting rather than
inventing keeps the on-screen palettes honest.
"""
from __future__ import annotations

import math

import kit

MIN_DE = 7.0


def rgb_to_lab(rgb):
    def lin(v):
        v = v / 255.0
        return ((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92

    r, g, b = (lin(v) for v in rgb)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16.0 / 116.0

    fx, fy, fz = f(x), f(y), f(z)
    return (116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz))


def lab_to_lch(lab):
    c = math.hypot(lab[1], lab[2])
    h = math.degrees(math.atan2(lab[2], lab[1]))
    return (lab[0], c, h + 360.0 if h < 0 else h)


def lch_to_lab(lch):
    r = math.radians(lch[2])
    return (lch[0], lch[1] * math.cos(r), lch[1] * math.sin(r))


def rotate(lab, degrees):
    lch = lab_to_lch(lab)
    return lch_to_lab((lch[0], lch[1], (lch[2] + degrees) % 360.0))


def shift(lab, dl, chroma):
    lch = lab_to_lch(lab)
    return lch_to_lab((min(100.0, max(0.0, lch[0] + dl)), lch[1] * chroma, lch[2]))


def _pow7(v):
    return min(v, 120.0) ** 7


def delta_e(a, b):
    l1, a1, b1 = a
    l2, a2, b2 = b
    c1, c2 = math.hypot(a1, b1), math.hypot(a2, b2)
    cbar = (c1 + c2) / 2
    g = 0.5 * (1 - math.sqrt(_pow7(cbar) / (_pow7(cbar) + _pow7(25.0))))
    ap1, ap2 = (1 + g) * a1, (1 + g) * a2
    cp1, cp2 = math.hypot(ap1, b1), math.hypot(ap2, b2)
    hp1 = math.degrees(math.atan2(b1, ap1)) % 360.0
    hp2 = math.degrees(math.atan2(b2, ap2)) % 360.0
    dl, dc = l2 - l1, cp2 - cp1
    if cp1 * cp2 == 0.0:
        dh = 0.0
    else:
        dh = hp2 - hp1
        if dh > 180.0:
            dh -= 360.0
        elif dh < -180.0:
            dh += 360.0
    dhh = 2 * math.sqrt(cp1 * cp2) * math.sin(math.radians(dh) / 2)
    lbar, cpbar = (l1 + l2) / 2, (cp1 + cp2) / 2
    if cp1 * cp2 == 0.0:
        hpbar = hp1 + hp2
    elif abs(hp1 - hp2) <= 180.0:
        hpbar = (hp1 + hp2) / 2
    elif hp1 + hp2 < 360.0:
        hpbar = (hp1 + hp2 + 360.0) / 2
    else:
        hpbar = (hp1 + hp2 - 360.0) / 2
    t = (1 - 0.17 * math.cos(math.radians(hpbar - 30.0)) + 0.24 * math.cos(math.radians(2 * hpbar))
         + 0.32 * math.cos(math.radians(3 * hpbar + 6.0)) - 0.20 * math.cos(math.radians(4 * hpbar - 63.0)))
    dtheta = 30.0 * math.exp(-(((hpbar - 275.0) / 25.0) ** 2))
    rc = 2 * math.sqrt(_pow7(cpbar) / (_pow7(cpbar) + _pow7(25.0)))
    sl = 1 + (0.015 * (lbar - 50) ** 2) / math.sqrt(20 + (lbar - 50) ** 2)
    sc, sh = 1 + 0.045 * cpbar, 1 + 0.015 * cpbar * t
    rt = -math.sin(math.radians(2 * dtheta)) * rc
    tl, tc, th = dl / sl, dc / sc, dhh / sh
    return math.sqrt(tl * tl + tc * tc + th * th + rt * tc * th)


LAB = {c["index"]: rgb_to_lab(c["rgb"]) for c in kit.COLORS}
LCH = {i: lab_to_lch(v) for i, v in LAB.items()}


def nearest(lab, except_ids, min_de=MIN_DE):
    best = None
    for i, other in LAB.items():
        if i in except_ids:
            continue
        if i in except_ids or any(i == e for e in except_ids):
            continue
        d = delta_e(lab, other)
        if d >= min_de and (best is None or d < best[1]):
            best = (i, d)
    return best[0] if best else None


RULES = [
    ("complementary", "\u88dc\u8272", (0.0, 180.0)),
    ("analogous", "\u985e\u4f3c\u8272", (-30.0, 0.0, 30.0)),
    ("split-complementary", "\u5206\u88c2\u88dc\u8272", (0.0, 150.0, 210.0)),
    ("triadic", "\u4e09\u89d2\u914d\u8272", (0.0, 120.0, 240.0)),
    ("tetradic", "\u56db\u89d2\u914d\u8272", (0.0, 90.0, 180.0, 270.0)),
    ("monochromatic", "\u5358\u8272\u914d\u8272", (-1.0, 0.0, 1.0)),
]


def harmonies(base):
    lab = LAB[base]
    out = []
    for family, jp, offsets in RULES:
        ids = []
        for off in offsets:
            if family == "monochromatic":
                target = shift(lab, off * 20.0, 0.9 if off < 0 else 1.0)
            else:
                target = rotate(lab, off)
            if abs(off) < 0.001:
                pick = base
            else:
                pick = nearest(target, set(ids) | {base})
            if pick is None or pick in ids:
                ids = []
                break
            ids.append(pick)
        if len(ids) >= 2:
            out.append({"family": family, "jp": jp, "ids": ids})
    return out


if __name__ == "__main__":
    # Mirror the Rust unit tests: white/black, symmetry, and a full turn coming home.
    w, k = rgb_to_lab((255, 255, 255)), rgb_to_lab((0, 0, 0))
    assert abs(w[0] - 100) < 0.2, w[0]
    assert abs(k[0]) < 0.2, k[0]
    a, b, c = rgb_to_lab((255, 166, 217)), rgb_to_lab((255, 115, 153)), rgb_to_lab((20, 40, 90))
    assert abs(delta_e(a, b) - delta_e(b, a)) < 1e-3
    assert delta_e(a, b) < delta_e(a, c)
    assert delta_e(a, a) < 1e-9
    r = rotate(rgb_to_lab((255, 120, 140)), 360.0)
    assert delta_e(rgb_to_lab((255, 120, 140)), r) < 1e-6
    assert abs(delta_e(a, rotate(a, 180.0)) - 60.0) < 35.0

    hs = harmonies(2)
    print(f"harmonies for No. 002: {len(hs)}")
    for h in hs:
        print(f"  {h['family']:20s} {' '.join(f'{i:03d}' for i in h['ids'])}")
    for base in (1, 2, 45, 99, 159):
        for h in harmonies(base):
            assert len(set(h["ids"])) == len(h["ids"]), (base, h)
            assert base in h["ids"], (base, h)
    print("distinct and base-preserving: ok")
    print("hero lch:", tuple(round(v, 1) for v in LCH[2]))
