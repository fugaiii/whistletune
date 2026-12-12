import http.client
import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from whistletune import config, discord  # noqa: E402
from whistletune.daemon import App  # noqa: E402
from whistletune.server import Server  # noqa: E402
from tests.fake_discord import FakeDiscord  # noqa: E402
from tests.test_parts import message  # noqa: E402

ID = "1" * 18  # not a real Application ID
ORIGIN = "moz-extension://6b0c1d8e-0000-4000-8000-000000000000"


class Folder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.env = {"WHISTLETUNE_DISCORD_DIR": folder.name, "XDG_CONFIG_HOME": folder.name + "/c", "XDG_STATE_HOME": folder.name + "/s",
                    "DBUS_SESSION_BUS_ADDRESS": "unix:path=/nonexistent"}
        patch = mock.patch.dict(os.environ, self.env)
        patch.start()
        self.addCleanup(patch.stop)

    def discord(self, **options):
        fake = FakeDiscord(self.folder, **options)
        self.addCleanup(fake.close)
        return fake


class Socket(Folder):
    def card(self, title="one"):
        return {"details": title}

    def test_greeting_and_card(self):
        fake = self.discord(number=3)
        publisher = discord.Publisher(ID)
        self.addCleanup(publisher.close)
        publisher.want(self.card(), 0)
        self.assertEqual(publisher.step(0), discord.SETTLE)
        publisher.step(1)
        command = fake.wait_for(1)[0]
        self.assertEqual(fake.frames[0], (0, {"v": 1, "client_id": ID}))
        self.assertEqual(command["cmd"], "SET_ACTIVITY")
        self.assertEqual(command["args"], {"pid": os.getpid(), "activity": self.card()})
        publisher.want(None, 2)
        publisher.step(3)
        self.assertEqual(fake.wait_for(2)[1]["args"], {"pid": os.getpid()})

    def test_the_users_data_is_not_kept(self):
        self.discord()
        connection = discord.Connection(os.path.join(self.folder, "discord-ipc-0"), ID)
        self.addCleanup(connection.close)
        self.assertNotIn("SECRET", repr(vars(connection)))

    def test_no_connection_without_a_song(self):
        fake = self.discord()
        publisher = discord.Publisher(ID)
        publisher.want(None, 0)
        self.assertIsNone(publisher.step(0))
        self.assertEqual(fake.clients, [])

    def test_never_more_than_the_limit(self):
        sent = []
        connection = mock.Mock(poll=lambda: [], set_activity=lambda card: sent.append(now))
        publisher = discord.Publisher(ID, connect=lambda: connection)
        now = 0.0
        while now < 300:  # somebody skips songs like crazy for 5 minutes
            publisher.want(self.card(str(int(now // 1.5))), now)
            publisher.step(now)
            now += 0.25
        self.assertGreater(len(sent), 40)
        for first in sent:
            self.assertLessEqual(sum(first <= t < first + 20 for t in sent), 4)

    def test_last_song_wins(self):
        sent = []
        publisher = discord.Publisher(ID, connect=lambda: mock.Mock(poll=lambda: [], set_activity=sent.append))
        for n in range(5):
            publisher.want(self.card(str(n)), n * 0.5)
            publisher.step(n * 0.5)
        publisher.step(5)
        self.assertEqual(sent, [self.card("4")])

    def test_discord_closes_and_comes_back(self):
        fake = self.discord()
        publisher = discord.Publisher(ID)
        self.addCleanup(publisher.close)
        publisher.want(self.card(), 0)
        publisher.step(1)
        fake.wait_for(1)
        fake.close()
        time.sleep(0.1)
        publisher.step(10)
        self.assertEqual(publisher.status, "waiting")
        fake = self.discord()
        publisher.step(12)
        self.assertEqual(fake.wait_for(1)[0]["args"]["activity"], self.card())

    def test_ping(self):
        fake = self.discord()
        publisher = discord.Publisher(ID)
        self.addCleanup(publisher.close)
        publisher.want(self.card(), 0)
        publisher.step(1)
        fake.wait_for(1)
        fake.send(3, {"n": 1})
        time.sleep(0.1)
        publisher.step(2)
        time.sleep(0.1)
        self.assertIn((4, {"n": 1}), fake.frames)

    def test_wrong_id(self):
        self.discord(answer="reject")
        publisher = discord.Publisher(ID)
        publisher.want(self.card(), 0)
        self.assertEqual(publisher.step(1), 300)  # no point in knocking again every few seconds
        self.assertEqual(publisher.status, "rejected")
        self.assertIn("Invalid Client ID", publisher.problem)

    def test_complaints_are_reported(self):
        fake = self.discord(answer="error")
        publisher = discord.Publisher(ID)
        self.addCleanup(publisher.close)
        publisher.want(self.card(), 0)
        publisher.step(1)
        fake.wait_for(1)
        time.sleep(0.1)
        with self.assertLogs("whistletune.discord", "WARNING"):
            publisher.step(2)
        self.assertIn("bad picture", publisher.problem)

    def test_ignores_files_that_are_not_sockets(self):
        Path(self.folder, "discord-ipc-0").write_text("hello")
        self.assertEqual(discord.find_sockets(), [])


class LocalServer(Folder):
    def setUp(self):
        super().setUp()
        config.set_sharing(True)
        self.app = App(config.Config(application_id=ID))
        self.server = Server(self.app, 0)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.addCleanup(self.app._wake_in.close)
        self.addCleanup(self.app._wake_out.close)

    def ask(self, method="POST", path="/v1/state", data=None, raw=None, **headers):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        self.addCleanup(connection.close)
        headers = {"X-Whistletune": "1", "Origin": ORIGIN, **{k.replace("_", "-"): v for k, v in headers.items()}}
        body = raw if raw is not None else json.dumps(message(tab=1) if data is None else data)
        connection.request(method, path, None if method == "GET" else body, {k: v for k, v in headers.items() if v is not None})
        response = connection.getresponse()
        return response.status, json.loads(response.read()), response.headers

    def test_song_and_status(self):
        self.assertEqual(self.ask()[0], 200)
        status, data, _ = self.ask("GET", "/v1/status")
        self.assertEqual((status, data["song"], data["source"]), (200, {"title": "Sulfur", "artist": "Slipknot", "playing": True}, "extension"))
        self.assertNotIn(ID, json.dumps(data))

    def test_websites_are_refused(self):
        for headers in ({"Origin": "https://evil.example"}, {"Origin": "null"}, {"Origin": "https://music.apple.com"}, {"X_Whistletune": None},
                        {"Host": "evil.example"}, {"Host": f"evil.example:{self.port}"}):
            status, _, answer = self.ask(**headers)
            self.assertEqual(status, 403, headers)
            self.assertFalse([name for name in answer if name.lower().startswith("access-control")])
        self.assertEqual(self.ask("OPTIONS")[0], 403)
        self.assertEqual(self.app.core.entries, {})

    def test_bad_messages(self):
        for data in (message(), message(tab=True), message(tab=1, state="x"), [], "x"):
            self.assertEqual(self.ask(data=data)[0], 400, data)
        self.assertEqual(self.ask(raw="{")[0], 400)
        self.assertEqual(self.ask(raw="[" * 10000)[0], 400)
        self.assertEqual(self.ask(raw='"' + "x" * 20000 + '"')[0], 400)
        self.assertEqual(self.ask(path="/v1/other")[0], 404)

    def test_off_means_nothing_is_kept(self):
        self.ask()
        status, data, _ = self.ask(path="/v1/sharing", data={"on": False})
        self.assertEqual((status, data["sharing"], data["song"]), (200, False, None))
        self.ask()
        self.assertEqual(self.app.core.entries, {})
        self.assertFalse(config.sharing())
        self.assertEqual(self.ask(path="/v1/sharing", data={"on": "yes"})[0], 400)


class WholeProgram(Folder):
    """The real program in its own process, with a pretend Discord and a pretend extension."""

    PORT = 47999

    def setUp(self):
        super().setUp()
        config.save_application_id(ID)
        path = config.config_file()
        path.write_text(path.read_text().replace("port = 47865", f"port = {self.PORT}"))

    def start(self):
        program = subprocess.Popen([sys.executable, "-m", "whistletune", "run"], env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
                                   stderr=subprocess.PIPE, text=True)
        self.addCleanup(program.stderr.close)
        self.addCleanup(program.wait)
        self.addCleanup(program.kill)
        for _ in range(100):
            if self.command("status")[0] == 0:
                return program
            time.sleep(0.05)
        self.fail("didn't start")

    def command(self, *args):
        result = subprocess.run([sys.executable, "-m", "whistletune", *args], env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
                                capture_output=True, text=True)
        return result.returncode, result.stdout

    def tell(self, **changes):
        connection = http.client.HTTPConnection("127.0.0.1", self.PORT, timeout=5)
        connection.request("POST", "/v1/state", json.dumps(message(tab=1, **changes)), {"X-Whistletune": "1", "Origin": ORIGIN})
        self.assertEqual(connection.getresponse().status, 200)
        connection.close()

    def test_play_pause_close(self):
        fake = self.discord()
        program = self.start()
        self.tell()
        time.sleep(1.5)
        self.assertEqual(fake.frames, [])  # nothing at all before the user says yes
        self.assertIn("off", self.command("status")[1])

        self.assertEqual(self.command("on")[0], 0)
        self.tell(position=10)
        card = fake.wait_for(1)[0]["args"]["activity"]
        self.assertEqual((card["details"], card["state"]), ("Sulfur", "Slipknot"))
        self.assertAlmostEqual(card["timestamps"]["start"] / 1000, time.time() - 11, delta=2)
        self.tell(position=11)  # nothing visible changed, so nothing is sent
        self.tell(state="paused", position=12)
        self.assertEqual(fake.wait_for(2)[1]["args"]["activity"]["assets"]["small_text"], "Paused at 0:12 / 4:37")
        self.tell(position=12)
        self.assertIn("timestamps", fake.wait_for(3)[2]["args"]["activity"])
        self.assertIn("Sulfur by Slipknot", self.command("status")[1])

        self.assertEqual(self.command("off")[0], 0)
        self.assertNotIn("activity", fake.wait_for(4)[3]["args"])

        program.send_signal(signal.SIGTERM)
        self.assertEqual(program.wait(5), 0)
        log = program.stderr.read()
        for private in ("Sulfur", "Slipknot", "SECRET", ID):
            self.assertNotIn(private, log)

    def test_setup_needs_a_yes(self):
        def setup(answers):
            return subprocess.run([sys.executable, "-m", "whistletune", "setup"], input=answers, capture_output=True, text=True,
                                  env={**os.environ, "PYTHONPATH": str(ROOT / "src"), "PATH": "/nonexistent"})
        result = setup("n\n\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Everyone who can see your activity", result.stdout)
        self.assertFalse(config.sharing())
        self.assertEqual(setup("y\nnot-an-id\n").returncode, 1)
        self.assertEqual(config.load()[0].application_id, ID)
        setup("y\n" + "2" * 18 + "\nyes\n")
        self.assertEqual((config.load()[0].application_id, config.sharing()), ("2" * 18, True))


if __name__ == "__main__":
    unittest.main()
