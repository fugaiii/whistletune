"""The program that runs in the background and connects all the parts."""

import logging
import select
import signal
import socket
import threading
import time

from . import activity, config
from .core import Core
from .discord import Publisher
from .lookup import Lookup
from .model import parse_state
from .mpris import Watcher
from .server import Server

log = logging.getLogger(__name__)


class App:
    def __init__(self, settings, publisher=None, watcher=None, now=time.time):
        self.settings = settings
        self.now = now
        self.core = Core(settings.clear_paused_after * 60)
        self.publisher = publisher or Publisher(settings.application_id)
        self.watcher = watcher
        self.lock = threading.Lock()
        self.sharing = config.sharing()
        self.stopping = threading.Event()
        self._wake_out, self._wake_in = socket.socketpair()
        self._wake_out.setblocking(False)
        self._wake_in.setblocking(False)

    # --- called from other threads ---

    def wake(self):
        try:
            self._wake_in.send(b"x")
        except OSError:
            pass

    def extension_state(self, source, data):
        state = parse_state(data, self.now())
        with self.lock:
            # While sharing is off, songs aren't kept at all; we only remember that the extension exists
            self.core.update(("extension", *source), state if self.sharing else None, self.now())
        self.wake()

    def set_sharing(self, on):
        config.set_sharing(on)
        with self.lock:
            self.sharing = on
            if not on:
                self.core.entries.clear()
        log.info("sharing is %s", "on" if on else "off")
        self.wake()

    def status(self):
        with self.lock:
            now = self.now()
            state, source = self.core.current(now) if self.sharing else (None, None)
            seen = self.core.extension_seen
            return {
                "ready": bool(self.settings.application_id),
                "sharing": self.sharing,
                "discord": self.publisher.status,
                "problem": self.publisher.problem,
                "extension": None if seen is None else round(now - seen),
                "source": source,
                "song": state and {"title": state.track.title, "artist": state.track.artist, "playing": state.playing},
            }

    def stop(self, *_):
        self.stopping.set()
        self.wake()

    # --- the two loops ---

    def step(self):
        """One round of work. Returns the number of seconds until the next one."""
        now = self.now()
        with self.lock:
            self.core.forget_dead(now)
            state = self.core.current(now)[0] if self.sharing and self.settings.application_id else None
            entries = bool(self.core.entries)
        wanted = state and activity.build(state, show_album=self.settings.show_album,
                                          show_year=self.settings.show_year, button=self.settings.button)
        self.publisher.want(wanted, now)
        wait = self.publisher.step(now)
        return min(5.0 if entries else 60.0, 60.0 if wait is None else max(wait, 0.05))

    def run(self):
        while not self.stopping.is_set():
            wait = self.step()
            readable = [self._wake_out]
            if self.publisher.connection:
                readable.append(self.publisher.connection)
            if self._wake_out in select.select(readable, [], [], wait)[0]:
                try:
                    self._wake_out.recv(4096)
                except OSError:
                    pass
        self.publisher.close()  # Discord removes the card when the connection ends

    def _mpris_round(self):
        now = self.now()
        with self.lock:
            wanted = self.sharing and self.core.fallback_allowed(now)
        states = {}
        if wanted:
            states = self.watcher.poll(now)
            self._store(states, now)
            if self.watcher.enrich(states):
                now = self.now()
                states = self.watcher.poll(now)
                self._store(states, now)
        else:
            self._store({}, now)
        return 2.0 if states else 5.0

    def _store(self, states, now):
        with self.lock:
            if not self.sharing:
                states = {}
            gone = [k for k in self.core.entries if k[0] == "mpris" and k[1] not in states]
            for key in gone:
                self.core.update(key, None, now)
            for name, (state, _page) in states.items():
                self.core.update(("mpris", name), state, now)
        if gone or states:
            self.wake()

    def watch_browsers(self):
        failed = False
        while not self.stopping.is_set():
            try:
                wait, failed = self._mpris_round(), False
            except Exception as error:  # no D-Bus, no busctl, ...: the extension still works without this
                if not failed:
                    log.warning("can't read the browser's media info (%s)", type(error).__name__)
                wait, failed = 30.0, True
            self.stopping.wait(wait)


def run():
    settings, problems = config.load()
    logging.basicConfig(level=logging.DEBUG if settings.log_level == "debug" else logging.INFO,
                        format="%(levelname)s %(message)s")
    for problem in problems:
        log.warning("settings: %s", problem)
    watcher = Watcher(Lookup() if settings.lookup else None) if settings.browser_fallback else None
    app = App(settings, watcher=watcher)
    try:
        server = Server(app, settings.port)
    except OSError as error:
        log.error("port %s can't be used: %s", settings.port, error.strerror)
        return 1
    signal.signal(signal.SIGTERM, app.stop)
    signal.signal(signal.SIGINT, app.stop)
    threading.Thread(target=server.serve_forever, daemon=True, name="server").start()
    if watcher:
        threading.Thread(target=app.watch_browsers, daemon=True, name="mpris").start()
    if not settings.application_id:
        log.warning('not set up yet: run "whistletune setup"')
    log.info("running on port %s, sharing is %s", settings.port, "on" if app.sharing else "off")
    app.run()
    server.shutdown()
    return 0
