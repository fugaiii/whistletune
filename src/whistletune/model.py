"""What a song and a player state look like, and the checks on data that comes from outside."""

import math
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

MAX_TEXT = 500  # anything longer than this is cut on the way in; Discord's own limit is applied later


@dataclass(frozen=True)
class Track:
    title: str
    artist: str = ""
    album: str = ""
    year: str = ""
    art: str = ""
    url: str = ""
    duration: float | None = None  # seconds; None = unknown or live
    live: bool = False
    color: str = ""  # the cover's average colour, "rrggbb"
    favourite: bool = False

    @property
    def key(self):
        return (self.title, self.artist, self.album)


@dataclass(frozen=True)
class State:
    track: Track
    playing: bool
    position: float | None  # seconds into the song at the moment `at`; None = unknown
    at: float  # wall clock, seconds


def text(value):
    """One clean line of text, or "" for anything that isn't text."""
    if not isinstance(value, str):
        return ""
    return " ".join("".join(c if c.isprintable() else " " for c in value).split())[:MAX_TEXT]


def seconds(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) and 0 <= value < 7 * 86400 else None


def _https(value, host_ok):
    if not isinstance(value, str) or len(value) > 500 or not value.isascii() or any(c.isspace() for c in value):
        return ""
    try:
        parts = urlsplit(value)
        ok = parts.scheme == "https" and parts.port is None and not parts.username and host_ok(parts.hostname or "")
    except ValueError:
        return ""
    return value if ok else ""


def song_url(value):
    """Links on the card may only ever lead to Apple Music."""
    return _https(value, lambda host: host == "music.apple.com")


def art_url(value):
    """Covers may only come from Apple's own picture server."""
    return _https(value, lambda host: host.endswith(".mzstatic.com"))


def hex_color(value):
    return value if isinstance(value, str) and re.fullmatch(r"[0-9a-f]{6}", value) else ""


def year(value):
    match = re.match(r"(\d{4})(?:-|$)", value) if isinstance(value, str) else None
    return match.group(1) if match and 1000 <= int(match.group(1)) <= 2999 else ""


def parse_state(data, now):
    """Turns the extension's message into a State, or None when nothing is playing.

    Raises ValueError when the message makes no sense.
    """
    if not isinstance(data, dict) or data.get("state") not in ("playing", "paused", "stopped"):
        raise ValueError("unknown state")
    if data["state"] == "stopped":
        return None
    title = text(data.get("title"))
    if not title:
        raise ValueError("no title")
    live = data.get("live") is True
    duration = None if live else seconds(data.get("duration")) or None
    position = None if live else seconds(data.get("position"))
    if duration and position is not None:
        position = min(position, duration)
    track = Track(
        title=title,
        artist=text(data.get("artist")),
        album=text(data.get("album")),
        year=year(data.get("released")),
        art=art_url(data.get("art")),
        url=song_url(data.get("url")),
        duration=duration,
        live=live,
        color=hex_color(data.get("color")),
        favourite=data.get("favourite") is True,
    )
    return State(track, data["state"] == "playing", position, now)
