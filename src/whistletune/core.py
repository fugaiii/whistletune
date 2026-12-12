"""Decides which song counts as "now playing". No input or output here, only rules about time and state."""

from dataclasses import dataclass, replace

PLAYING_STALE = 20  # the extension reports every 5 s while a song plays
PAUSED_STALE = 150  # and less often while paused (browsers slow down hidden tabs)
FALLBACK_AFTER = 600  # the browser's own media info is only used when the extension has been quiet this long


@dataclass
class Entry:
    state: object
    seen: float
    started: float | None = None  # when it last began to play; None = we only ever saw it paused
    paused: float | None = None


class Core:
    def __init__(self, clear_paused_after=1800):
        self.clear_paused_after = clear_paused_after
        self.entries = {}
        self.extension_seen = None

    def fallback_allowed(self, now):
        return self.extension_seen is None or now - self.extension_seen > FALLBACK_AFTER

    def update(self, key, state, now):
        """key is ("extension", browser, tab) or ("mpris", player); state None = it stopped or was closed."""
        if key[0] == "extension":
            self.extension_seen = now
        old = self.entries.get(key)
        if state is None:
            self.entries.pop(key, None)
            return
        entry = Entry(state, now)
        if state.playing:
            resumed = old is None or not old.state.playing
            entry.started = now if resumed or old.started is None else old.started
        elif old is not None and old.started is not None:
            entry.started = old.started
            entry.paused = now if old.paused is None or old.state.track.key != state.track.key else old.paused
            if old.paused is not None and old.state.track.key == state.track.key:
                # Keep the first paused state, so the same card isn't sent again and again
                entry.state = replace(state, position=old.state.position, at=old.state.at)
        self.entries[key] = entry

    def _alive(self, key, entry, now):
        if key[0] == "mpris":
            if not self.fallback_allowed(now):
                return False
        elif now - entry.seen > (PLAYING_STALE if entry.state.playing else PAUSED_STALE):
            return False
        if entry.state.playing:
            return True
        return entry.paused is not None and now - entry.paused < self.clear_paused_after

    def current(self, now):
        """(state, where it came from), or (None, None)."""
        alive = [(k, e) for k, e in self.entries.items() if self._alive(k, e, now)]
        if not alive:
            return None, None
        key, entry = max(alive, key=lambda ke: (ke[1].state.playing, ke[1].started if ke[1].state.playing else ke[1].paused))
        return entry.state, key[0]

    def forget_dead(self, now):
        """Drops tabs that went quiet, so nothing about old songs stays in memory."""
        for key in [k for k, e in self.entries.items() if k[0] == "extension" and now - e.seen > PAUSED_STALE]:
            del self.entries[key]
