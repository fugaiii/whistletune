#!/usr/bin/env python3
"""Plays real songs on music.apple.com in a throwaway Firefox, with the real program and a pretend Discord.

Not part of the automatic tests: it needs Firefox and the internet. Usage: python3 tests/firefox_check.py [album id ...]
Not signed in, so Apple only plays previews. Your own browser, settings and Discord aren't touched.
"""

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from tests.fake_discord import FakeDiscord  # noqa: E402

PLAYER = "const player = (window.wrappedJSObject || window).MusicKit.getInstance(), done = arguments[arguments.length - 1];"


class Firefox:
    """Just enough of Firefox's remote control protocol (Marionette)."""

    def __init__(self, folder, port=2929):
        prefs = {"marionette.port": port, "media.autoplay.default": 0, "media.volume_scale": "0.0", "app.update.enabled": False,
                 "datareporting.policy.dataSubmissionEnabled": False, "media.hardwaremediakeys.enabled": False}
        profile = Path(folder, "profile")
        profile.mkdir()
        (profile / "user.js").write_text("".join(f"user_pref({json.dumps(k)}, {json.dumps(v)});\n" for k, v in prefs.items()))
        self.process = subprocess.Popen(["firefox", "--headless", "--marionette", "--no-remote", "--profile", profile],
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                self.socket = socket.create_connection(("127.0.0.1", port), 90)
                break
            except OSError:
                time.sleep(0.3)
        self.count = 0
        self._read()
        self.ask("WebDriver:NewSession", {})

    def _read(self):
        length = b""
        while (byte := self.socket.recv(1)) != b":":
            length += byte
        data = b""
        while len(data) < int(length):
            data += self.socket.recv(int(length) - len(data))
        return json.loads(data)

    def ask(self, command, arguments):
        self.count += 1
        message = json.dumps([0, self.count, command, arguments]).encode()
        self.socket.sendall(str(len(message)).encode() + b":" + message)
        _, _, error, result = self._read()
        if error:
            raise RuntimeError(error["message"])
        return result

    def play(self, code):
        script = f"{PLAYER} (async () => {{ try {{ {code}; done('ok') }} catch (error) {{ done(String(error)) }} }})()"
        return self.ask("WebDriver:ExecuteAsyncScript", {"script": script, "args": [], "sandbox": None})["value"]


def main(albums):
    folder = tempfile.mkdtemp(prefix="whistletune-check-")
    os.environ.update(WHISTLETUNE_DISCORD_DIR=folder, XDG_CONFIG_HOME=folder + "/c", XDG_STATE_HOME=folder + "/s",
                      DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent", PYTHONPATH=str(ROOT / "src"))
    from whistletune import config
    config.save_application_id("1" * 18)
    config.set_sharing(True)
    # its own port, so a Whistletune that is already running isn't disturbed
    config.config_file().write_text(config.config_file().read_text().replace("port = 47865", "port = 47998"))
    extension = Path(folder, "extension")
    shutil.copytree(ROOT / "extension", extension)
    shutil.copy(extension / "manifest.firefox.json", extension / "manifest.json")
    program_js = extension / "program.js"
    program_js.write_text(program_js.read_text().replace("DEFAULT_PORT = 47865", "DEFAULT_PORT = 47998"))

    discord = FakeDiscord(folder)
    program = subprocess.Popen([sys.executable, "-m", "whistletune", "run"], stderr=subprocess.DEVNULL)
    firefox = Firefox(folder)

    def card():
        return discord.commands()[-1]["args"].get("activity") or {}
    try:
        firefox.ask("Addon:Install", {"path": str(extension), "temporary": True})
        firefox.ask("WebDriver:Navigate", {"url": "https://music.apple.com/us/browse"})
        time.sleep(5)
        for album in albums:
            firefox.play(f"await player.setQueue({{ album: '{int(album)}' }}); player.play()")
            time.sleep(8)
            playing = card()
            firefox.play("player.pause()")
            time.sleep(7)
            paused = card()
            print(f"{playing.get('details')} | {playing.get('state')} | bar: {bool(playing.get('timestamps'))} | paused: "
                  f"{paused['assets'].get('small_text')} | times: {paused.get('timestamps')} | icon: {paused['assets'].get('small_image', '').rsplit('/', 1)[-1]}"
                  f"\n  {paused['assets']['large_image']}", flush=True)
    finally:
        try:
            firefox.ask("Marionette:Quit", {"flags": ["eForceQuit"]})
        except (OSError, RuntimeError, ValueError):
            pass
        firefox.process.wait(20)
        program.terminate()
        program.wait()
        discord.close()
        shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    main(sys.argv[1:] or ["1524813205"])
