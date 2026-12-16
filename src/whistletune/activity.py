"""Builds the card that Discord shows. Pure functions: a State goes in, a Rich Presence activity comes out.

Only fields from Discord's public documentation are used:
https://docs.discord.com/developers/events/gateway-events#activity-object
"""

import re

from .colors import shade

# The card's title: "Listening to Whistletune for Apple Music". Our own name has to come first. "Apple Music" alone
# would mean pretending to be Apple's app; Apple allows its name after words like "for" (see docs/rules.md).
NAME = "Whistletune for Apple Music"
LISTENING = 2  # activity type
SHOW_ARTIST, SHOW_SONG = 1, 2  # status_display_type: what the member list shows after "Listening to" instead of the app's name
MAX_TEXT = 128
MAX_URL = 512
PICTURES = "https://raw.githubusercontent.com/fugaiii/whistletune/main/assets/discord/"


def icon(kind, color):
    """The small picture on the cover's corner, "pause" or "star", in a shade that fits the cover."""
    return f"{PICTURES}{kind}/{shade(color)}.png" if color else f"{PICTURES}{kind}.png"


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
    """The card, or None when there should be none."""
    track = state.track
    if not state.playing and state.position is None:
        return None  # e.g. radio: we can't stop Discord's counter then (see below), so a paused card would be wrong
    activity = {
        "name": NAME,
        "type": LISTENING,
        "status_display_type": SHOW_ARTIST if track.artist else SHOW_SONG,
        "details": fit(track.title),
        "instance": False,
    }
    second_line = track.artist or ("Live radio" if track.live else "")
    if second_line:
        activity["state"] = fit(second_line)

    assets = {"large_image": track.art} if track.art else {}
    caption = " · ".join(p for p in (album_name(track.album) if show_album else "", track.year if show_year else "") if p)
    if caption:
        assets["large_text"] = fit(caption)

    if state.playing:
        if state.position is not None and track.duration:
            start = state.at - state.position
            activity["timestamps"] = {"start": round(start * 1000), "end": round((start + track.duration) * 1000)}
        if track.favourite and track.art:
            assets["small_image"], assets["small_text"] = icon("star", track.color), "One of my favourites"
    else:
        # Discord has no "paused". Without times, or with an empty field, it counts the time since the card appeared.
        # A listening that has ended stands still, so we say that it ended at the moment of the pause.
        start = state.at - max(state.position, 1)
        activity["timestamps"] = {"start": round(start * 1000), "end": round(state.at * 1000)}
        assets["small_image" if track.art else "large_image"] = icon("pause", track.color)
        paused = f"Paused at {clock(state.position)}"
        if track.art:
            assets["small_text"] = f"{paused} / {clock(track.duration)}" if track.duration else paused

    if track.url and len(track.url) <= MAX_URL:
        activity["details_url"] = track.url
        if "large_image" in assets:
            assets["large_url"] = track.url
        if button:
            activity["buttons"] = [{"label": "Listen on Apple Music", "url": track.url}]
    if assets:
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
