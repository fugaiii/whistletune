#!/usr/bin/env python3
"""Draws the pause icons and stars for src/whistletune/colors.py. Needs Pillow. Only run it when they change."""

import colorsys
import math
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from whistletune.colors import every_shade  # noqa: E402

SIZE, SMOOTH = 1024, 4  # Discord recommends 1024 x 1024


def pause(draw):
    for left in (318, 566):
        draw.rounded_rectangle([n * SMOOTH for n in (left, 270, left + 140, 754)], 56 * SMOOTH, fill=255)


def star(draw, outer=285, inner=128, corner=34):
    """A plain five-pointed star with round corners."""
    points = []
    for n in range(10):
        radius, angle = (inner if n % 2 else outer), math.pi * (n / 5 - 0.5)
        points.append(((512 + radius * math.cos(angle)) * SMOOTH, (530 + radius * math.sin(angle)) * SMOOTH))
    draw.polygon(points, fill=255)
    draw.line([*points, *points[:2]], fill=255, width=2 * corner * SMOOTH)
    for x, y in points[::2]:
        draw.circle((x, y), corner * SMOOTH, fill=255)


def save(path, mask, hue, saturation, lightness):
    color = tuple(round(c * 255) for c in colorsys.hls_to_rgb(hue / 360, lightness / 100, saturation / 100))
    picture = Image.new("RGB", (SIZE, SIZE), color)
    picture.paste((255, 255, 255), mask=mask)
    picture.quantize(16).save(path, optimize=True)


for shape in (pause, star):
    big = Image.new("L", (SIZE * SMOOTH, SIZE * SMOOTH), 0)
    shape(ImageDraw.Draw(big))
    mask = big.resize((SIZE, SIZE), Image.LANCZOS)
    folder = ROOT / "assets/discord" / shape.__name__
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    for name, *color in every_shade():
        save(folder / f"{name}.png", mask, *color)
    save(folder.with_suffix(".png"), mask, 210, 20, 12)  # when the cover's colour isn't known
