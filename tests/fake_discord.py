"""A pretend Discord app: a socket in a temporary folder that speaks the documented protocol."""

import json
import os
import socket
import struct
import threading


class FakeDiscord:
    def __init__(self, folder, number=0, answer="ready"):
        self.path = os.path.join(folder, f"discord-ipc-{number}")
        self.answer = answer
        self.frames = []  # (opcode, data) from the program
        self.news = threading.Condition()
        self.clients = []
        self.server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.server.bind(self.path)
        self.server.listen()
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        while True:
            try:
                client, _ = self.server.accept()
            except OSError:
                return
            self.clients.append(client)
            threading.Thread(target=self._talk, args=(client,), daemon=True).start()

    def send(self, op, data, client=None):
        body = json.dumps(data).encode()
        (client or self.clients[-1]).sendall(struct.pack("<II", op, len(body)) + body)

    def _talk(self, client):
        stream = client.makefile("rb")
        while True:
            try:
                header = stream.read(8)
                if len(header) < 8:
                    break
                op, length = struct.unpack("<II", header)
                data = json.loads(stream.read(length))
            except (OSError, ValueError):
                break
            if op == 0:
                if self.answer == "reject":
                    self.send(2, {"code": 4000, "message": "Invalid Client ID"}, client)
                    client.close()
                else:
                    self.send(1, {"cmd": "DISPATCH", "evt": "READY", "nonce": None, "data": {
                        "v": 1, "user": {"id": "1", "username": "SECRET-USERNAME", "avatar": "SECRET-AVATAR"}}}, client)
            elif op == 1:
                if self.answer == "error":
                    self.send(1, {"cmd": data["cmd"], "evt": "ERROR", "nonce": data["nonce"],
                                  "data": {"code": 4000, "message": "bad picture"}}, client)
                else:
                    self.send(1, {"cmd": data["cmd"], "evt": None, "nonce": data["nonce"], "data": {}}, client)
            with self.news:
                self.frames.append((op, data))
                self.news.notify_all()

    def commands(self):
        return [data for op, data in self.frames if op == 1]

    def wait_for(self, count, timeout=8):
        with self.news:
            if not self.news.wait_for(lambda: len(self.commands()) >= count, timeout):
                raise AssertionError(f"only {len(self.commands())} of {count} commands arrived")
        return self.commands()

    def close(self):
        self.server.close()
        for client in self.clients:
            try:
                client.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            client.close()
        try:
            os.unlink(self.path)
        except FileNotFoundError:
            pass
