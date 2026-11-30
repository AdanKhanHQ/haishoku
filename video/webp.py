"""Animated WebP of the landscape film, for the release page.

ffmpeg on this machine has no libwebp, so the frames are decoded from the finished master and
handed to libwebp's own `img2webp`. WebP stores frame durations as whole milliseconds, so at
30 fps the durations cycle 33/33/34 ms: three frames last exactly 100 ms and the loop keeps the
film's real running time instead of drifting a second short.

    python3 video/webp.py                 # out/haishoku-launch.webp
    python3 video/webp.py teaser          # the 15-second cut
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

OUT = Path(__file__).resolve().parent / "out"
FPS = 30
QUALITY = "66"

CUTS = {
    "long": ("haishoku-launch.mp4", "haishoku-launch.webp"),
    "teaser": ("haishoku-launch-teaser.mp4", "haishoku-launch-teaser.webp"),
}


def frame_durations(n):
    """33/33/34 ms per frame: exactly 100 ms per three frames at 30 fps."""
    return [[33, 33, 34][i % 3] for i in range(n)]


def build(key):
    src, dst = CUTS[key]
    src, out = OUT / src, OUT / dst
    if not src.exists():
        raise SystemExit(f"missing master: {src}")

    work = Path(tempfile.mkdtemp(prefix="haishoku-webp-"))
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
             "-fps_mode", "passthrough", str(work / "%04d.png")],
            check=True,
        )
        frames = sorted(work.glob("*.png"))
        if not frames:
            raise SystemExit("ffmpeg produced no frames")

        # Every frame is its own keyframe. Allowing inter-frame prediction left faint ghosts of
        # much earlier frames baked into long sequences (an 11-second-old index grid showing
        # through the harmony scene), so the small size saving is not worth the risk.
        args = ["img2webp", "-loop", "0", "-lossy", "-q", QUALITY, "-m", "4", "-exact",
                "-kmax", "1"]
        for ms, f in zip(frame_durations(len(frames)), frames):
            args += ["-d", str(ms), str(f)]
        args += ["-o", str(out)]

        print(f"{key}: {len(frames)} frames -> {dst}", flush=True)
        subprocess.run(args, check=True)
        mb = out.stat().st_size / 1_048_576
        print(f"done: {out}  {mb:.1f} MB", flush=True)
        return out
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    for k in ([args[0]] if args and args[0] in CUTS else ["long"]):
        build(k)
