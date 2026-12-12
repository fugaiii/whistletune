"""Builds the card that Discord shows. Pure functions: a State goes in, a Rich Presence activity comes out.

Only fields from Discord's public documentation are used:
https://docs.discord.com/developers/events/gateway-events#activity-object
"""

import re

from .colors import pause_shade

# The card's title: "Listening to Whistletune for Apple Music". Our own name has to come first. "Apple Music" alone
# would mean pretending to be Apple's app; Apple allows its name after words like "for" (see docs/rules.md).
NAME = "Whistletune for Apple Music"
LISTENING = 2  # activity type
SHOW_DETAILS = 2  # status_display_type: the member list shows the song instead of the app's name
MAX_TEXT = 128
MAX_URL = 512
PICTURES = "https://raw.githubusercontent.com/fugaiii/whistletune/main/assets/discord/"
NO_COVER = PICTURES + "logo.png"
PAUSED = PICTURES + "pause.png"


def fit(value):
    """Discord wants 2 to 128 characters."""
    if len(value) > MAX_TEXT:
        value = value[: MAX_TEXT - 1].rstrip() + "…"
    return value + "\u200b" if len(value) == 1 else value  # e.g. a song called "7"


def clock(value):
    value = int(value)
    hours, rest = divmod(value, 3600)
    return f"{hours}:{rest // 60:02}:{rest % 60:02}" if hours else f"{rest // 60}:{rest % 60:02}"


def album_name(value):
    """Apple adds " - Single" and " - EP" to album names; that says nothing on a small card."""
    return re.sub(r"\s+-\s+(Single|EP)$", "", value)


def build(state, *, show_album=True, show_year=True, button=True):
    track = state.track
    activity = {
        "name": NAME,
        "type": LISTENING,
        "status_display_type": SHOW_DETAILS,
        "details": fit(track.title),
        "instance": False,
    }
    second_line = track.artist or ("Live radio" if track.live else "")
    if second_line:
        activity["state"] = fit(second_line)

    assets = {"large_image": track.art or NO_COVER}
    caption = " · ".join(p for p in (album_name(track.album) if show_album else "", track.year if show_year else "") if p)
    if caption:
        assets["large_text"] = fit(caption)

    if state.playing:
        if state.position is not None and track.duration:
            start = state.at - state.position
            activity["timestamps"] = {"start": round(start * 1000), "end": round((start + track.duration) * 1000)}
    else:
        activity["timestamps"] = {}  # without this field, Discord counts the time since the card appeared
        assets["small_image"] = f"{PICTURES}pause/{pause_shade(track.color)}.png" if track.color else PAUSED
        paused = "Paused"
        if state.position is not None and track.duration:
            paused += f" at {clock(state.position)} / {clock(track.duration)}"
        assets["small_text"] = paused

    if track.url and len(track.url) <= MAX_URL:
        activity["details_url"] = track.url
        assets["large_url"] = track.url
        if button:
            activity["buttons"] = [{"label": "Listen on Apple Music", "url": track.url}]
    activity["assets"] = assets
    return activity


def same(a, b, tolerance=2.0):
    """Would a friend see any difference? A progress bar that is off by up to 2 s doesn't count."""
    if a is None or b is None:
        return a is b
    times_a, times_b = a.get("timestamps"), b.get("timestamps")
    if (times_a is None) != (times_b is None):
        return False
    if times_a is not None and times_a.keys() != times_b.keys():
        return False
    if times_a and any(abs(times_a[k] - times_b[k]) > tolerance * 1000 for k in ("start", "end")):
        return False
    return {**a, "timestamps": None} == {**b, "timestamps": None}
