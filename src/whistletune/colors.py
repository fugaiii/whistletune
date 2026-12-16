"""Picks the shade of the pause icon and the star that fits the album cover.

Discord can only show pictures that already exist somewhere, so there is a fixed set of dark shades in
assets/discord/pause/ and star/ (made by assets/make_icons.py), and we choose the closest one.
"""

import colorsys

HUES = range(0, 360, 20)
SATURATIONS = (20, 40, 65)
LIGHTNESSES = (12, 19, 27)  # all dark enough for the white icon
GREY_BELOW = 8 / 255  # with less difference than this between red, green and blue, it looks grey
DARKEN = 0.65


def name(hue, saturation, lightness):
    return f"h{hue:03}-s{saturation}-l{lightness}" if saturation else f"grey-l{lightness}"


def every_shade():
    """(name, hue, saturation, lightness) of each picture in the set."""
    for lightness in LIGHTNESSES:
        yield name(0, 0, lightness), 0, 0, lightness
        for saturation in SATURATIONS:
            for hue in HUES:
                yield name(hue, saturation, lightness), hue, saturation, lightness


def shade(color):
    """The name of the picture for a cover's average colour ("rrggbb"), a bit darker than the colour itself."""
    red, green, blue = (int(color[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hue, lightness, saturation = colorsys.rgb_to_hls(red, green, blue)

    def closest(value, options):
        return min(options, key=lambda option: abs(option - value))

    lightness = closest(lightness * 100 * DARKEN, LIGHTNESSES)
    if max(red, green, blue) - min(red, green, blue) < GREY_BELOW:
        return name(0, 0, lightness)
    return name(round(hue * 360 / 20) * 20 % 360, closest(saturation * 100, SATURATIONS), lightness)
