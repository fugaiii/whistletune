#!/usr/bin/env python3
"""Draws the pause icons for src/whistletune/colors.py. Needs Pillow. Only run it when the shades change."""

import colorsys
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from whistletune.colors import every_shade  # noqa: E402

SIZE, SMOOTH = 1024, 4  # Discord recommends 1024 x 1024

mask = Image.new("L", (SIZE * SMOOTH, SIZE * SMOOTH), 0)
draw = ImageDraw.Draw(mask)
for left in (318, 566):
    draw.rounded_rectangle([n * SMOOTH for n in (left, 270, left + 140, 754)], 56 * SMOOTH, fill=255)
mask = mask.resize((SIZE, SIZE), Image.LANCZOS)


def save(path, hue, saturation, lightness):
    color = tuple(round(c * 255) for c in colorsys.hls_to_rgb(hue / 360, lightness / 100, saturation / 100))
    picture = Image.new("RGB", (SIZE, SIZE), color)
    picture.paste((255, 255, 255), mask=mask)
    picture.quantize(16).save(path, optimize=True)


folder = ROOT / "assets/discord/pause"
shutil.rmtree(folder, ignore_errors=True)
folder.mkdir(parents=True)
for name, *color in every_shade():
    save(folder / f"{name}.png", *color)
save(ROOT / "assets/discord/pause.png", 210, 20, 12)  # when the cover's colour isn't known
