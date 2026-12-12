"""Talks to the Discord desktop app through its official local socket ("RPC over IPC").

Documentation: https://docs.discord.com/developers/topics/rpc

What this file does on purpose:
- It sends exactly one command, SET_ACTIVITY, which needs no login. It never asks for a token or a password.
- Discord's greeting contains the user's name and picture. They are thrown away at once.
- It stays below Discord's limit of 5 updates in 20 seconds.
- It only connects to Discord's own apps, and only to sockets that belong to the same user.
"""

import json
import logging
import os
import select
import socket
import stat
import struct
import uuid
from collections import deque

from .activity import same

log = logging.getLogger(__name__)

HANDSHAKE, FRAME, CLOSE, PING, PONG = range(5)
MAX_FRAME = 1 << 20

LIMIT_COUNT = 4  # Discord allows 5 updates in 20 seconds; other programs on this computer may want one too
LIMIT_WINDOW = 20.0
SETTLE = 1.0  # wait this long after a change, so skipping through songs sends only the last one


class NotRunning(Exception):
    """No Discord app to talk to right now."""


class Rejected(Exception):
    """Discord answered, but refused (for example a wrong Application ID)."""


def socket_paths():
    """Every place where Discord's own apps put their socket, in the order Discord documents."""
    test_dir = os.environ.get("WHISTLETUNE_DISCORD_DIR")
    if test_dir:
        bases = [test_dir]
    else:
        bases = [os.environ.get(name) for name in ("XDG_RUNTIME_DIR", "TMPDIR", "TMP", "TEMP")] + ["/tmp"]
        runtime = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
        # Flatpak and Snap give the same app its own runtime folder
        bases += [f"{runtime}/{sub}" for sub in (
            "app/com.discordapp.Discord", "app/com.discordapp.DiscordCanary", "snap.discord", "snap.discord-canary")]
    seen = set()
    for base in bases:
        if base and base not in seen:
            seen.add(base)
            for n in range(10):
                yield os.path.join(base, f"discord-ipc-{n}")


def find_sockets():
    found = []
    for path in socket_paths():
        try:
            info = os.stat(path)
        except OSError:
            continue
        if stat.S_ISSOCK(info.st_mode) and info.st_uid == os.getuid():
            found.append(path)
    return found


class Connection:
    """One open connection to one Discord app."""

    def __init__(self, path, application_id, timeout=5.0):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(timeout)
        self.buffer = b""
        try:
            self.sock.connect(path)
            self._send(HANDSHAKE, {"v": 1, "client_id": application_id})
            while True:
                op, data = self._receive()
                if op == CLOSE:
                    raise Rejected(f"{data.get('message', 'no reason given')} (code {data.get('code')})")
                if op == PING:
                    self._send(PONG, data)
                elif op == FRAME and data.get("evt") == "READY":
                    return  # everything else in here is about the user; we don't need it, so we don't keep it
                elif op == FRAME and data.get("evt") == "ERROR":
                    raise Rejected(str((data.get("data") or {}).get("message")))
        except OSError as error:
            self.close()
            raise NotRunning(str(error)) from None
        except BaseException:
            self.close()
            raise

    def fileno(self):
        return self.sock.fileno()

    def close(self):
        """Discord removes the card by itself when the connection ends."""
        self.sock.close()

    def _send(self, op, data):
        body = json.dumps(data, separators=(",", ":")).encode()
        self.sock.sendall(struct.pack("<II", op, len(body)) + body)

    def _read_exactly(self, count):
        while len(self.buffer) < count:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionResetError("Discord closed the connection")
            self.buffer += chunk
        data, self.buffer = self.buffer[:count], self.buffer[count:]
        return data

    def _receive(self):
        op, length = struct.unpack("<II", self._read_exactly(8))
        if length > MAX_FRAME:
            raise ConnectionResetError("that isn't Discord")
        try:
            data = json.loads(self._read_exactly(length) or b"{}")
        except ValueError:
            data = {}
        return op, data if isinstance(data, dict) else {}

    def set_activity(self, activity):
        args = {"pid": os.getpid()}
        if activity is not None:
            args["activity"] = activity
        self._send(FRAME, {"cmd": "SET_ACTIVITY", "args": args, "nonce": str(uuid.uuid4())})

    def poll(self):
        """Handles whatever Discord has sent. Returns error texts. Raises NotRunning when the connection is gone."""
        errors = []
        try:
            while self.buffer or select.select([self.sock], [], [], 0)[0]:
                op, data = self._receive()
                if op == PING:
                    self._send(PONG, data)
                elif op == CLOSE:
                    raise NotRunning("Discord closed the connection")
                elif op == FRAME and data.get("evt") == "ERROR":
                    info = data.get("data") or {}
                    errors.append(f"{info.get('message')} (code {info.get('code')})"[:300])
        except OSError as error:
            raise NotRunning(str(error)) from None
        return errors


class Publisher:
    """Keeps Discord's card equal to what we want, without sending more than needed."""

    BACKOFF = (2, 5, 10, 30)

    def __init__(self, application_id, connect=None):
        self.application_id = application_id
        self._connect = connect or self._connect_any
        self.connection = None
        self.status = "idle"  # idle, connected, waiting (Discord isn't running), rejected
        self.problem = ""
        self.wanted = None
        self.changed_at = None
        self.shown = None
        self.sent = deque()
        self.failures = 0
        self.retry_at = 0.0

    def _connect_any(self):
        paths = find_sockets()
        rejected = None
        for path in paths:
            try:
                return Connection(path, self.application_id)
            except NotRunning:
                continue
            except Rejected as error:
                rejected = error
        if rejected:
            raise rejected
        raise NotRunning("no Discord app found")

    def want(self, activity, now):
        if not same(activity, self.wanted):
            self.changed_at = now
            self.wanted = activity

    def _drop(self, now, status, problem=""):
        if self.connection:
            self.connection.close()
        self.connection, self.shown = None, None
        if status != self.status:
            log.info("Discord: %s%s", status, f" ({problem})" if problem else "")
        self.status, self.problem = status, problem
        wait = 300 if status == "rejected" else self.BACKOFF[min(self.failures, len(self.BACKOFF) - 1)]
        self.failures += 1
        self.retry_at = now + wait

    def step(self, now):
        """Does what can be done right now. Returns how many seconds later there may be more to do (None = nothing)."""
        if self.connection:
            try:
                for problem in self.connection.poll():
                    log.warning("Discord didn't accept the card: %s", problem)
                    self.problem = problem
            except NotRunning as error:
                self._drop(now, "waiting", str(error))

        if same(self.wanted, self.shown):
            return None
        if not self.connection:
            if self.wanted is None:
                return None  # nothing to show, so no reason to connect
            if now < self.retry_at:
                return self.retry_at - now
            try:
                self.connection = self._connect()
            except NotRunning as error:
                self._drop(now, "waiting", str(error))
                return self.retry_at - now
            except Rejected as error:
                self._drop(now, "rejected", str(error))
                return self.retry_at - now
            self.status, self.problem, self.failures = "connected", "", 0
            log.info("Discord: connected")

        settle = self.changed_at + SETTLE - now
        if settle > 0:
            return settle
        while self.sent and now - self.sent[0] >= LIMIT_WINDOW:
            self.sent.popleft()
        if len(self.sent) >= LIMIT_COUNT:
            return self.sent[0] + LIMIT_WINDOW - now
        try:
            self.connection.set_activity(self.wanted)
        except OSError as error:
            self._drop(now, "waiting", str(error))
            return self.retry_at - now
        self.sent.append(now)
        self.shown = self.wanted
        log.debug("sent to Discord: %s", self.wanted)
        return None

    def close(self):
        if self.connection:
            self.connection.close()
            self.connection = None
        self.shown = None
        self.status = "idle"
