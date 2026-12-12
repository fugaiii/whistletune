#!/usr/bin/env python3
"""Draws assets/card.png, the card in the README, as it looks in Discord. The album cover is our own drawing:
the real one belongs to the record label. Needs Pillow, NumPy, and the free fonts Source Sans 3 and JetBrains Mono.

Usage: python3 assets/make_card.py SourceSans3[wght].ttf JetBrainsMono[wght].ttf
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCALE = 4  # sizes below are the ones in Discord
WIDTH, HEIGHT = 431, 148
CARD, TEXT, SOFT, TRACK = "#3b1827", "#fbf8f9", "#efe8eb", "#492c3b"


def noise(random, size, start, octaves):
    """Soft cloud-like values from 0 to 1."""
    total = np.zeros((size, size))
    for n in range(octaves):
        cells = start * 2 ** n
        grid = Image.fromarray((random.random((cells + 2, cells // 2 + 2)) * 255).astype("uint8"))
        total += np.asarray(grid.resize((size, size), Image.BICUBIC), float) / 255 * 0.55 ** n
    return (total - total.min()) / (total.max() - total.min())


def cover(size):
    """Tall grass and a lone tree under a stormy sky."""
    random = np.random.default_rng(8)
    y, x = np.mgrid[0:size, 0:size] / size
    horizon = 0.60

    clouds = np.clip((noise(random, size, 4, 7) - 0.40) * 2.4, 0, 1)
    glow = np.exp(-((y - horizon) / 0.17) ** 2) * np.exp(-((x - 0.34) / 0.45) ** 2)
    light = np.clip(0.10 + 0.50 * clouds * (0.55 + 0.6 * y) + 0.75 * glow, 0, 1)[..., None]
    dark, bright = np.array([14, 25, 27]), np.array([214, 228, 220])
    sky = dark + (bright - dark) * light ** 1.15
    picture = Image.fromarray(sky.clip(0, 255).astype("uint8"))
    draw = ImageDraw.Draw(picture)

    # far hills
    xs = np.linspace(0, 1, 200)
    for level, height, color in ((horizon - 0.035, 0.030, (47, 60, 56)), (horizon + 0.005, 0.022, (27, 36, 31))):
        bumps = level - height * (np.sin(xs * 5.2 + level * 40) + 0.5 * np.sin(xs * 13 + level * 90))
        draw.polygon([(0, size)] + [(a * size, b * size) for a, b in zip(xs, bumps)] + [(size, size)], fill=color)

    # the tree
    def branch(px, py, angle, length, width):
        ex, ey = px + np.cos(angle) * length, py - np.sin(angle) * length
        draw.line((px, py, ex, ey), fill=(12, 17, 15), width=max(1, round(width)))
        if length > size * 0.010:
            for turn in (-0.42, 0.38, random.uniform(-0.15, 0.15)):
                branch(ex, ey, angle + turn + random.uniform(-0.16, 0.16), length * random.uniform(0.66, 0.79), width * 0.64)
    branch(size * 0.70, size * 0.66, np.pi / 2 + 0.05, size * 0.085, size * 0.016)

    # grass, from far to near
    draw.rectangle((0, size * (horizon + 0.045), size, size), fill=(40, 47, 30))
    for step in np.linspace(0, 1, 70):
        base = size * (horizon + 0.05 + step ** 1.25 * 0.46)
        tall = size * (0.022 + 0.15 * step)
        for px in random.uniform(-0.05, 1.05, int(300 - 170 * step)) * size:
            lean = random.normal(0.10, 0.22) * tall
            shade = random.uniform(0.30, 1.0) * (1 - 0.42 * step) * (0.80 + 0.35 * np.exp(-((px / size - 0.36) / 0.38) ** 2))
            color = tuple(int(c * shade) for c in (168, 170, 112))
            top = tall * random.uniform(0.55, 1.1)
            points = [(px + lean * t ** 2, base - top * t) for t in (0, 0.35, 0.7, 1)]
            draw.line(points, fill=color, width=max(1, round(size / 520 * (1 + 1.6 * step))), joint="curve")

    edges = np.clip(1.10 - 1.15 * ((x - 0.5) ** 2 + (y - 0.48) ** 2), 0, 1)[..., None]
    return Image.fromarray((np.asarray(picture, float) * edges).clip(0, 255).astype("uint8"))


def rounded(size, radius):
    big = Image.new("L", (size[0] * 4, size[1] * 4))
    ImageDraw.Draw(big).rounded_rectangle((0, 0, big.width - 1, big.height - 1), radius * 4, fill=255)
    return big.resize(size, Image.LANCZOS)


def main(sans, mono):
    def font(file, size, weight):
        result = ImageFont.truetype(file, round(size * SCALE))
        result.set_variation_by_axes([weight])
        return result

    card = Image.new("RGB", (WIDTH * SCALE, HEIGHT * SCALE), CARD)
    picture = cover(100 * SCALE * 2).resize((100 * SCALE, 100 * SCALE), Image.LANCZOS)
    card.paste(picture, (12 * SCALE, 36 * SCALE), rounded(picture.size, 8 * SCALE))
    draw = ImageDraw.Draw(card)

    def write(x, baseline, text, file, size, weight, color=TEXT, anchor="ls"):
        draw.text((x * SCALE, baseline * SCALE), text, color, font(file, size, weight), anchor)

    write(12, 24, "Listening to Whistletune for Apple Music", sans, 12.3, 600)
    write(124, 65, "Psychosocial", sans, 14, 700)
    write(124, 81, "Slipknot", sans, 12.3, 500, SOFT)
    write(124, 97, "All Hope Is Gone (Deluxe Edition) · 2008", sans, 12.3, 500, SOFT)
    write(124, 117, "00:08", mono, 12, 540)
    write(419, 117, "04:44", mono, 12, 540, anchor="rs")
    for end, color in ((375, TRACK), (175, TEXT)):
        draw.rounded_rectangle((168 * SCALE, 112 * SCALE, end * SCALE - 1, 114 * SCALE - 1), SCALE, fill=color)

    card.putalpha(rounded(card.size, 12 * SCALE))
    card.save(Path(__file__).with_name("card.png"), optimize=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
