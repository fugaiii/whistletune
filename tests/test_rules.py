"""Checks the promises in docs/rules.md, so that a later change can't break Discord's rules by accident."""

import json
import re
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from whistletune import activity, discord  # noqa: E402
from tests.test_parts import SONG  # noqa: E402

CODE = [p for folder in ("src", "extension", "packaging") for p in (ROOT / folder).rglob("*")
        if p.suffix in (".py", ".js", ".html", ".json", ".sh", ".service")]


def tracked():
    """Every text file that is, or is about to be, in the public repository."""
    names = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
    for name in names:
        path = ROOT / name
        if path.is_file() and path.suffix not in (".png", ".xpi", ".zip"):
            yield name, path.read_text(encoding="utf-8")


class DiscordRules(unittest.TestCase):
    def test_no_application_id_in_the_project(self):
        # Developer Terms 2(d): credentials, including the Application ID, may not be embedded in open source projects
        for name, content in tracked():
            self.assertIsNone(re.search(r"(?<![0-9])[0-9]{17,20}(?![0-9])", content), f"{name} contains something like an Application ID")

    def test_only_one_documented_command(self):
        sent = set(re.findall(r'"cmd": ?"(\w+)"', (ROOT / "src/whistletune/discord.py").read_text()))
        self.assertEqual(sent, {"SET_ACTIVITY"})

    def test_only_documented_fields(self):
        # https://docs.discord.com/developers/events/gateway-events#activity-object
        fields = {"name", "type", "status_display_type", "timestamps", "details", "details_url", "state", "state_url", "assets", "buttons", "instance"}
        assets = {"large_image", "large_text", "large_url", "small_image", "small_text", "small_url"}
        for playing in (True, False):
            card = activity.build(activity_state(playing))
            self.assertLessEqual(set(card), fields)
            self.assertLessEqual(set(card["assets"]), assets)
            self.assertIn(card["type"], (0, 2, 3, 5))

    def test_stays_below_the_update_limit(self):
        self.assertLess(discord.LIMIT_COUNT, 5)
        self.assertGreaterEqual(discord.LIMIT_WINDOW, 20)

    def test_no_logins_and_no_modified_discord_apps(self):
        for path in CODE:
            content = path.read_text().lower()
            for word in ("authorize", "client_secret", "access_token", "webpack", "vesktop", "vencord", "betterdiscord", "api/v9", "api/v10"):
                self.assertNotIn(word, content, path.name)

    def test_the_card_only_links_to_the_song(self):
        # Developer Policy 6: no advertising, not even for this program
        text = repr(activity.build(activity_state(True)))
        links = set(re.findall(r"https://([^/]+)/", text))
        self.assertEqual(links, {"music.apple.com", "is1-ssl.mzstatic.com"})

    def test_the_title_is_our_own_name(self):
        # Developer Policy 12 and Developer Terms 1(b): no impersonation, no hidden identity
        for playing in (True, False):
            self.assertTrue(activity.build(activity_state(playing))["name"].startswith("Whistletune"))

    def test_people_can_find_help_and_the_privacy_policy(self):
        readme = (ROOT / "README.md").read_text()
        self.assertIn("PRIVACY.md", readme)
        self.assertIn("/issues", readme)
        self.assertIn("not affiliated with", readme)
        popup = (ROOT / "extension/popup.html").read_text()
        self.assertIn("PRIVACY.md", popup)
        self.assertIn("/issues", popup)

    def test_never_in_private_windows(self):
        for name in ("firefox", "chromium"):
            self.assertIn('"incognito": "not_allowed"', (ROOT / f"extension/manifest.{name}.json").read_text())


class Releases(unittest.TestCase):
    def test_the_version_is_in_the_changelog(self):
        from whistletune import VERSION
        notes = subprocess.run([ROOT / "packaging/release-notes.sh", VERSION], capture_output=True, text=True)
        self.assertEqual(notes.returncode, 0, notes.stderr)

    def test_the_signed_extension_is_the_current_one(self):
        # Fails after a change in extension/? Raise "version" in both manifests and run packaging/sign.sh
        with zipfile.ZipFile(ROOT / "extension/whistletune-firefox.xpi") as signed:
            self.assertIn("META-INF/mozilla.rsa", signed.namelist())
            manifests = [json.loads((ROOT / f"extension/manifest.{name}.json").read_text()) for name in ("firefox", "chromium")]
            self.assertEqual(json.loads(signed.read("manifest.json")), manifests[0])
            self.assertEqual(manifests[0]["version"], manifests[1]["version"])
            files = [p for p in (ROOT / "extension").rglob("*") if p.suffix in (".js", ".html", ".css", ".png")]
            self.assertGreater(len(files), 6)
            for path in files:
                self.assertEqual(signed.read(str(path.relative_to(ROOT / "extension"))), path.read_bytes(), path.name)

    def test_every_option_is_explained(self):
        from whistletune.config import Config
        options = (ROOT / "docs/options.md").read_text()
        for name in Config().__dict__:
            self.assertIn(f"| `{name}` |", options)


def activity_state(playing):
    from whistletune.model import State
    return State(SONG, playing, 10.0, 1000.0)


if __name__ == "__main__":
    unittest.main()
