"""The small local web server that the browser extension talks to. Only this computer can reach it."""

import json
import logging
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import VERSION

log = logging.getLogger(__name__)
HEADER = "X-Whistletune"
MAX_BODY = 16 * 1024
EXTENSION = re.compile(r"(moz|chrome)-extension://[0-9a-zA-Z-]{1,64}")


class Handler(BaseHTTPRequestHandler):
    server_version = "Whistletune"
    sys_version = ""
    timeout = 5

    def _allowed(self):
        """Only the extension and our own command may talk to us, never a website.

        A website can't send our extra header without the browser asking us first (OPTIONS), and we never say yes.
        Checking Host as well stops a website that points its own name at 127.0.0.1.
        """
        port = self.server.server_address[1]
        if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            return False
        if self.headers.get(HEADER) != "1":
            return False
        origin = self.headers.get("Origin")
        return origin is None or EXTENSION.fullmatch(origin) is not None

    def _answer(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return None
        if not 0 < length <= MAX_BODY:
            return None
        try:
            return json.loads(self.rfile.read(length))
        except (ValueError, RecursionError):
            return None

    def do_GET(self):
        if not self._allowed():
            return self._answer(403, {"error": "not allowed"})
        if self.path != "/v1/status":
            return self._answer(404, {"error": "not found"})
        self._answer(200, {"version": VERSION, **self.server.app.status()})

    def do_POST(self):
        if not self._allowed():
            self.close_connection = True
            return self._answer(403, {"error": "not allowed"})
        data = self._body()
        if not isinstance(data, dict):
            self.close_connection = True
            return self._answer(400, {"error": "that isn't a message I understand"})
        try:
            if self.path == "/v1/state":
                tab = data.get("tab")
                if isinstance(tab, bool) or not isinstance(tab, int):
                    raise ValueError("no tab")
                self.server.app.extension_state((self.headers.get("Origin") or "", tab), data)
                self._answer(200, {"ok": True})
            elif self.path == "/v1/sharing":
                if not isinstance(data.get("on"), bool):
                    raise ValueError("on must be true or false")
                self.server.app.set_sharing(data["on"])
                self._answer(200, {"version": VERSION, **self.server.app.status()})
            else:
                self._answer(404, {"error": "not found"})
        except ValueError as error:
            self._answer(400, {"error": str(error)})

    def do_OPTIONS(self):
        self._answer(403, {"error": "not allowed"})

    def log_message(self, *args):
        pass  # requests contain song titles; they don't belong in the log


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, app, port):
        self.app = app
        super().__init__(("127.0.0.1", port), Handler)

    def handle_error(self, request, client_address):
        log.debug("a local connection broke off", exc_info=True)
