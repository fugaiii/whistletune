"""The fallback without the browser extension: what browsers tell the desktop about the playing media (MPRIS).

Read through `busctl`, which every Linux with systemd has. Browsers report a wrong position and length for
Apple Music, so those two are never used: the position is counted from the moment the song changed.
"""

import json
import logging
import re
import subprocess
from urllib.parse import urlsplit

from .model import State, Track, text

log = logging.getLogger(__name__)
PREFIX = "org.mpris.MediaPlayer2."
BROWSERS = re.compile(r"org\.mpris\.MediaPlayer2\.(firefox|zen|librewolf|waterfox|floorp|chromium|chrome|google-chrome|"
                      r"brave|vivaldi|opera|edge|microsoft-edge|plasma-browser-integration)\b", re.I)


def busctl(*args):
    result = subprocess.run(["busctl", "--user", "--json=short", "--timeout=3", *args],
                            capture_output=True, text=True, timeout=5)
    if result.returncode:
        raise OSError(result.stderr.strip()[:200])
    return [json.loads(line) for line in result.stdout.splitlines() if line.strip()]


def read_players(call=busctl):
    """{player: (title, artist, album, page, status)} for browsers that are playing Apple Music."""
    found = {}
    names = call("call", "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "ListNames")[0]["data"][0]
    for name in names:
        if not BROWSERS.match(name):
            continue
        try:
            status, metadata = call("get-property", name, "/org/mpris/MediaPlayer2", PREFIX + "Player",
                                    "PlaybackStatus", "Metadata")
            values = {k: v.get("data") for k, v in metadata["data"].items()}
        except (OSError, ValueError, KeyError, AttributeError, subprocess.SubprocessError):
            continue  # the browser closed while we were asking, or has nothing to say
        page = values.get("xesam:url")
        title = text(values.get("xesam:title"))
        try:
            if not isinstance(page, str) or urlsplit(page).hostname != "music.apple.com" or not title:
                continue
        except ValueError:
            continue
        artist = values.get("xesam:artist")
        artist = ", ".join(filter(None, map(text, artist))) if isinstance(artist, list) else text(artist)
        found[name] = (title, artist, text(values.get("xesam:album")), page, status.get("data"))
    return found


class Guess:
    """Counts how far into the song we are, because the browser's own number is wrong."""

    def __init__(self):
        self.key = None
        self.playing = False
        self.elapsed = None  # seconds played before `since`; None = unknown
        self.since = 0.0

    def position(self, now):
        if self.elapsed is None:
            return None
        return self.elapsed + (now - self.since if self.playing else 0)

    def see(self, key, playing, now, duration):
        if key != self.key:
            # Only a change that we watched happen tells us when the song began
            self.elapsed = 0.0 if self.key is not None else None
            self.key, self.playing, self.since = key, playing, now
            return
        if playing != self.playing:
            self.elapsed = self.position(now)
            self.playing, self.since = playing, now
        position = self.position(now)
        if position is not None and duration and position > duration + 10:
            self.elapsed = None  # repeated or rewound: better no progress bar than a wrong one


class Watcher:
    def __init__(self, lookup=None, read=read_players):
        self.lookup, self.read = lookup, read
        self.guesses = {}
        self.answers = {}

    def poll(self, now):
        """{player: State}. Doesn't touch the network; see `enrich`."""
        players = self.read()
        self.guesses = {name: guess for name, guess in self.guesses.items() if name in players}
        states = {}
        for name, (title, artist, album, page, status) in players.items():
            if status not in ("Playing", "Paused"):
                self.guesses.pop(name, None)
                continue
            extra = self.answers.get((title, artist, album)) or {}
            guess = self.guesses.setdefault(name, Guess())
            guess.see((title, artist, album), status == "Playing", now, extra.get("duration"))
            track = Track(title, artist, album, year=extra.get("year", ""), art=extra.get("art", ""),
                          url=extra.get("url", ""), duration=extra.get("duration"))
            states[name] = (State(track, status == "Playing", guess.position(now), now), page)
        return states

    def enrich(self, states):
        """Looks up songs we haven't asked about yet. Returns True if there is something new to show."""
        news = False
        keys = {state.track.key for state, _ in states.values()}
        self.answers = {k: v for k, v in self.answers.items() if k in keys}
        if not self.lookup:
            return False
        for state, page in states.values():
            key = state.track.key
            if state.playing and key not in self.answers:
                self.answers[key] = self.lookup.find(*key, page)
                news = news or self.answers[key] is not None
        return news
