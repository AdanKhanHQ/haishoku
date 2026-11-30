"""Render the Haishoku launch film.

Two cuts share the scenes: a 25-second product film (logo, index, detail, harmonies, end)
and a 14-second teaser. The teaser is not a shorter edit of different footage — the same
choreography runs at a higher `rate`, so its beats are the same beats, compressed.

Each cut is rendered landscape (1920x1080) and vertical (1080x1920). Both cases are silent:
no score is muxed, so every master has a video stream only.

Frames are piped straight into ffmpeg, so nothing is written to disk except the MP4s.

    python3 video/film.py             # all four masters
    python3 video/film.py long        # one cut, landscape
    python3 video/film.py long portrait
    python3 video/webp.py             # animated WebP of the landscape film
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image

import portrait
import scenes

FPS = 30
OUT = Path(__file__).resolve().parent / "out"

ORIENT = {
    "landscape": {"size": (scenes.W, scenes.H), "suffix": ""},
    "portrait": {"size": (portrait.PW, portrait.PH), "suffix": "-vertical"},
}

# Each boundary is a hard cut smeared over the first frames of the incoming scene: at 30 fps
# a real whip-pan is motion blur, not a dissolve, so the frame change stays crisply on the cut.
WHIP = 0.15
WHIP_BLEND = 0.74


def index_scene(typed_at, per_char, rate, mod):
    """typed_at and per_char are in scene seconds, so both cuts type the same rhythm."""
    def fn(t, dur):
        n = int(max(0.0, t * rate - typed_at) / per_char)
        name = scenes.HERO["name"]
        return mod.scene_index(t, dur, typed=name[: min(len(name), n)], rate=rate)
    return fn


CUTS = {
    "long": {
        "file": "haishoku-launch",
        "scenes": [
            ("logo", 2.8, lambda t, d: scenes.scene_logo(t, d, rate=1.0)),
            ("index", 5.0, index_scene(2.30, 0.05, 1.0, scenes)),
            ("detail", 6.4, lambda t, d: scenes.scene_detail(t, d, rate=1.0)),
            ("harmony", 6.8, lambda t, d: scenes.scene_harmony(t, d, rate=1.0)),
            ("end", 4.6, lambda t, d: scenes.scene_end(t, d, rate=1.0)),
        ],
        "portrait": [
            ("logo", 2.8, lambda t, d: portrait.scene_logo(t, d, rate=1.0)),
            ("index", 5.0, index_scene(2.30, 0.05, 1.0, portrait)),
            ("detail", 6.4, lambda t, d: portrait.scene_detail(t, d, rate=1.0)),
            ("harmony", 6.8, lambda t, d: portrait.scene_harmony(t, d, rate=1.0)),
            ("end", 4.6, lambda t, d: portrait.scene_end(t, d, rate=1.0)),
        ],
        "whips": [False, True, True, True, True],
    },
    "short": {
        "file": "haishoku-launch-teaser",
        "scenes": [
            ("logo", 1.4, lambda t, d: scenes.scene_logo(t, d, rate=1.3)),
            ("index", 2.8, index_scene(2.30, 0.05, 1.6, scenes)),
            ("detail", 4.4, lambda t, d: scenes.scene_detail(t, d, rate=1.45)),
            ("harmony", 3.2, lambda t, d: scenes.scene_harmony(t, d, rate=1.55)),
            ("end", 2.5, lambda t, d: scenes.scene_end(t, d, rate=1.35)),
        ],
        "portrait": [
            ("logo", 1.4, lambda t, d: portrait.scene_logo(t, d, rate=1.3)),
            ("index", 2.8, index_scene(2.30, 0.05, 1.6, portrait)),
            ("detail", 4.4, lambda t, d: portrait.scene_detail(t, d, rate=1.45)),
            ("harmony", 3.2, lambda t, d: portrait.scene_harmony(t, d, rate=1.55)),
            ("end", 2.5, lambda t, d: portrait.scene_end(t, d, rate=1.35)),
        ],
        "whips": [False, True, True, True, True],
    },
}


def timeline(name, orient="landscape"):
    """Scene start times and total duration. Both orientations share the same clock."""
    scenes_list = CUTS[name]["portrait" if orient == "portrait" else "scenes"]
    starts, t = [], 0.0
    for _key, dur, _fn in scenes_list:
        starts.append(t)
        t += dur
    return scenes_list, starts, t


def ease(p):
    return p * p * (3 - 2 * p)


def whip(img, strength, w, h):
    """Horizontal motion blur, decaying after the cut — how a real whip-pan resolves.

    BOX averaging matters: point sampling a narrow copy drops most columns, which reads as
    half the frame vanishing rather than as speed.
    """
    if strength <= 0.02:
        return img
    small = img.resize((max(8, round(w / 68)), h), Image.BOX).resize((w, h), Image.BICUBIC)
    return Image.blend(img, small, WHIP_BLEND * strength)


def frame_at(name, t, orient="landscape"):
    scenes_list, starts, _total = timeline(name, orient)
    i = max(j for j, s in enumerate(starts) if s <= t + 1e-6)
    _key, _dur, fn = scenes_list[i]
    local = t - starts[i]
    img = fn(local, _dur)
    if i > 0 and CUTS[name]["whips"][i] and local < WHIP:
        w, h = ORIENT[orient]["size"]
        img = whip(img, 1.0 - ease(local / WHIP), w, h)
    return img


def encode(name, orient="landscape", frames=None):
    _scenes, _starts, total = timeline(name, orient)
    w, h = ORIENT[orient]["size"]
    OUT.mkdir(exist_ok=True)
    target = OUT / f"{CUTS[name]['file']}{ORIENT[orient]['suffix']}.mp4"
    partial = OUT / f"{target.stem}.part{target.suffix}"

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
        "-an",
        "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-level", "4.1",
        "-movflags", "+faststart", str(partial),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = frames or int(round(total * FPS))
    print(f"{name}/{orient}: {total:.2f}s  {w}x{h}  {n} frames -> {target.name}", flush=True)
    for f in range(n):
        proc.stdin.write(frame_at(name, f / FPS, orient).tobytes())
        if f % 90 == 0:
            print(f"  {f}/{n}", flush=True)
    proc.stdin.close()
    code = proc.wait()
    if code != 0:
        raise SystemExit(f"ffmpeg failed with {code}")
    partial.replace(target)
    print(f"done: {target}", flush=True)
    return target


if __name__ == "__main__":
    args = sys.argv[1:]
    name = args[0] if args and args[0] in CUTS else None
    orient = args[1] if len(args) > 1 and args[1] in ORIENT else None
    limit = int(args[2]) if len(args) > 2 else None
    names = [name] if name else list(CUTS)
    orients = [orient] if orient else list(ORIENT)
    for key in names:
        for ori in orients:
            encode(key, ori, limit)
