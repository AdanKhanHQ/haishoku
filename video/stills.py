"""Render mid-animation frames for design review."""
from pathlib import Path

import scenes

OUT = Path(__file__).resolve().parent / "stills"
OUT.mkdir(exist_ok=True)

FRAMES = {
    "01-logo": lambda: scenes.scene_logo(1.55, 2.8),
    "02-index-cascade": lambda: scenes.scene_index(0.55, 5.0),
    "03-index-sweep": lambda: scenes.scene_index(2.10, 5.0),
    "04-index-callout": lambda: scenes.scene_index(4.30, 5.0, typed="corinthian pink"),
    "05-detail-intro": lambda: scenes.scene_detail(1.10, 6.4),
    "06-detail-montage": lambda: scenes.scene_detail(1.50, 6.4),
    "07-detail-cards": lambda: scenes.scene_detail(4.85, 6.4),
    "08-harmony-arcs": lambda: scenes.scene_harmony(1.90, 8.2),
    "09-harmony-cards": lambda: scenes.scene_harmony(5.10, 8.2),
    "10-end-strip": lambda: scenes.scene_end(1.60, 4.6),
    "11-end-final": lambda: scenes.scene_end(3.20, 4.6),
}

for name, fn in FRAMES.items():
    fn().save(OUT / f"{name}.png")
    print(name)
