import json
import os
import sys
import tempfile
import unittest
import urllib.error
from dataclasses import replace
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from whistletune import activity, colors, config, lookup, mpris  # noqa: E402
from whistletune.core import Core  # noqa: E402
from whistletune.model import State, Track, art_url, parse_state, song_url  # noqa: E402

URL = "https://music.apple.com/us/album/sulfur/1524813205?i=1524813577"
ART = "https://is1-ssl.mzstatic.com/image/thumb/x/1024x1024bb.jpg"
SONG = Track("Sulfur", "Slipknot", "All Hope Is Gone (Deluxe Edition)", "2008", ART, URL, 277.8)


def message(**changes):
    return {"state": "playing", "title": "Sulfur", "artist": "Slipknot", "album": "All Hope Is Gone", "released": "2008-07-07",
            "art": ART, "url": URL, "position": 10, "duration": 277.8, **changes}


class Messages(unittest.TestCase):
    def test_good_message(self):
        state = parse_state(message(), 1000)
        self.assertEqual((state.track.title, state.track.year, state.position, state.playing), ("Sulfur", "2008", 10.0, True))

    def test_stopped(self):
        self.assertIsNone(parse_state({"state": "stopped"}, 0))

    def test_nonsense_is_refused(self):
        for bad in (None, [], {}, {"state": "dancing"}, message(title=""), message(title=5), message(title="\n\t ")):
            with self.assertRaises(ValueError):
                parse_state(bad, 0)

    def test_bad_numbers_become_unknown(self):
        for bad in (-1, float("nan"), float("inf"), "12", True, None, 1e12):
            state = parse_state(message(position=bad, duration=bad), 0)
            self.assertIsNone(state.position)
            self.assertIsNone(state.track.duration)

    def test_position_never_passes_the_end(self):
        self.assertEqual(parse_state(message(position=999), 0).position, 277.8)

    def test_links_only_to_apple(self):
        for bad in ("http://music.apple.com/x", "https://evil.example/", "https://music.apple.com.evil.example/", "javascript:alert(1)",
                    "https://user@music.apple.com/", "https://music.apple.com:99/", "https://music.apple.com/a b", "https://[", 5, None):
            self.assertEqual(song_url(bad), "", bad)
        for bad in ("https://evil.example/a.jpg", "https://mzstatic.com.evil.example/a.jpg", "https://evilmzstatic.com/a.jpg", "file:///tmp/a.png"):
            self.assertEqual(art_url(bad), "", bad)
        self.assertEqual((song_url(URL), art_url(ART)), (URL, ART))

    def test_color(self):
        self.assertEqual(parse_state(message(color="5a6b4c"), 0).track.color, "5a6b4c")
        for bad in ("../../x", "5A6B4C", "5a6b4", 123456, None):
            self.assertEqual(parse_state(message(color=bad), 0).track.color, "")

    def test_radio_has_no_length(self):
        state = parse_state(message(live=True, duration=100, position=5), 0)
        self.assertEqual((state.track.duration, state.position, state.track.live), (None, None, True))


class Card(unittest.TestCase):
    def test_playing(self):
        self.assertEqual(activity.build(State(SONG, True, 10.0, 1000.0)), {
            "name": "Whistletune for Apple Music", "type": 2, "status_display_type": 1, "details": "Sulfur", "details_url": URL, "state": "Slipknot", "instance": False,
            "timestamps": {"start": 990000, "end": 1267800},
            "assets": {"large_image": ART, "large_text": "All Hope Is Gone (Deluxe Edition) · 2008", "large_url": URL},
            "buttons": [{"label": "Listen on Apple Music", "url": URL}]})

    def test_paused(self):
        card = activity.build(State(SONG, False, 108.4, 1000.0))
        self.assertEqual(card["timestamps"], {"start": 891600, "end": 1000000})  # it has ended, so the counter stands still
        self.assertEqual(activity.build(State(SONG, False, 0.0, 1000.0))["timestamps"], {"start": 999000, "end": 1000000})
        self.assertIsNone(activity.build(State(SONG, False, None, 1000.0)))
        self.assertEqual(card["assets"]["small_text"], "Paused at 1:48 / 4:37")
        self.assertTrue(card["assets"]["small_image"].endswith("/pause.png"))

    def test_pause_icon_fits_the_cover(self):
        self.assertEqual([colors.shade(c) for c in ("000000", "ffffff", "808080", "cc2020", "20cc20", "2030cc", "6b7a55", "5e6256", "010000")],
                         ["grey-l12", "grey-l27", "grey-l27", "h000-s65-l27", "h120-s65-l27", "h240-s65-l27", "h080-s20-l27", "h080-s20-l27", "grey-l12"])
        card = activity.build(State(replace(SONG, color="cc2020"), False, 1.0, 0.0))
        self.assertTrue(card["assets"]["small_image"].endswith("/assets/discord/pause/h000-s65-l27.png"))

    def test_every_icon_exists(self):
        for kind in ("pause", "star"):
            pictures = {p.stem for p in (ROOT / "assets/discord" / kind).iterdir()}
            self.assertEqual(pictures, {shade[0] for shade in colors.every_shade()})
            for value in range(0, 1 << 24, 4999):
                self.assertIn(colors.shade(f"{value:06x}"), pictures)
            self.assertTrue((ROOT / "assets/discord" / activity.icon(kind, "").rsplit("/", 1)[1]).is_file())

    def test_star_on_favourites(self):
        song = replace(SONG, color="cc2020", favourite=True)
        playing = activity.build(State(song, True, 1.0, 0.0))["assets"]
        self.assertTrue(playing["small_image"].endswith("/assets/discord/star/h000-s65-l27.png"))
        self.assertEqual(playing["small_text"], "One of my favourites")
        self.assertIn("/pause/", activity.build(State(song, False, 1.0, 0.0))["assets"]["small_image"])  # there is room for one icon
        self.assertNotIn("small_image", activity.build(State(SONG, True, 1.0, 0.0))["assets"])
        self.assertNotIn("assets", activity.build(State(Track("Demo", favourite=True), True, 1.0, 0.0)))

    def test_only_a_clear_yes_is_a_favourite(self):
        for value, expected in ((True, True), (False, False), (None, False), (1, False), ("true", False)):
            self.assertIs(parse_state({"state": "playing", "title": "x", "favourite": value}, 0.0).track.favourite, expected)

    def test_options(self):
        card = activity.build(State(SONG, True, 1.0, 0.0), show_year=False, button=False)
        self.assertEqual(card["assets"]["large_text"], "All Hope Is Gone (Deluxe Edition)")
        self.assertNotIn("buttons", card)
        self.assertNotIn("large_text", activity.build(State(SONG, True, 1.0, 0.0), show_year=False, show_album=False)["assets"])

    def test_little_information(self):
        card = activity.build(State(Track("7"), True, None, 0.0))
        self.assertEqual(card["details"], "7\u200b")
        self.assertNotIn("assets", card)
        for missing in ("state", "timestamps", "buttons", "details_url"):
            self.assertNotIn(missing, card)

    def test_without_a_cover_there_is_no_stand_in_picture(self):
        song = replace(SONG, art="")
        self.assertEqual(activity.build(State(song, True, 1.0, 0.0))["assets"], {"large_text": "All Hope Is Gone (Deluxe Edition) · 2008"})
        paused = activity.build(State(song, False, 1.0, 0.0))["assets"]
        self.assertEqual(paused["large_image"], activity.icon("pause", ""))  # Discord only shows the small picture on top of a large one
        self.assertNotIn("small_image", paused)

    def test_the_member_list_shows_the_artist(self):
        for playing in (True, False):
            self.assertEqual(activity.build(State(SONG, playing, 1.0, 0.0))["status_display_type"], 1)  # 1 = "state", the artist
        self.assertEqual(activity.build(State(Track("7"), True, None, 0.0))["status_display_type"], 2)  # no artist: the song

    def test_radio(self):
        self.assertEqual(activity.build(State(Track("Apple Music 1", live=True), True, None, 0.0))["state"], "Live radio")

    def test_long_and_foreign_text(self):
        card = activity.build(State(Track("Ї" * 300, "👩‍🎤 Океан Ельзи", "Без меж - Single"), True, None, 0.0))
        self.assertEqual((len(card["details"]), card["details"][-1]), (128, "…"))
        self.assertEqual(card["state"], "👩‍🎤 Океан Ельзи")
        self.assertEqual(card["assets"]["large_text"], "Без меж")

    def test_clock(self):
        self.assertEqual([activity.clock(n) for n in (0, 61.9, 3661)], ["0:00", "1:01", "1:01:01"])

    def test_small_drift_is_the_same_card(self):
        one = activity.build(State(SONG, True, 10.0, 1000.0))
        self.assertTrue(activity.same(one, activity.build(State(SONG, True, 16.5, 1005.0))))
        self.assertFalse(activity.same(one, activity.build(State(SONG, True, 60.0, 1005.0))))
        self.assertFalse(activity.same(one, activity.build(State(SONG, False, 15.0, 1005.0))))
        self.assertFalse(activity.same(one, None))
        self.assertTrue(activity.same(None, None))


class Rules(unittest.TestCase):
    TAB, OTHER, BROWSER = ("extension", "a", 1), ("extension", "a", 2), ("mpris", "firefox")

    def state(self, playing=True, at=0.0, position=0.0, title="Sulfur"):
        return State(Track(title, "Slipknot"), playing, position, at)

    def test_pause_shows_then_clears(self):
        core = Core(clear_paused_after=1800)
        core.update(self.TAB, self.state(at=0), 0)
        core.update(self.TAB, self.state(False, 60, 60.0), 60)
        for now in range(90, 1860, 30):
            core.update(self.TAB, self.state(False, now, 60.4), now)
            self.assertEqual(core.current(now)[0].position, 60.0)  # the card doesn't change while paused
        core.update(self.TAB, self.state(False, 1861, 60.0), 1861)
        self.assertIsNone(core.current(1861)[0])
        core.update(self.TAB, self.state(True, 1900, 60.0), 1900)
        self.assertTrue(core.current(1900)[0].playing)

    def test_never_played_is_not_shown(self):
        core = Core()
        core.update(self.TAB, self.state(False), 0)
        self.assertIsNone(core.current(1)[0])

    def test_closed_or_silent_tab(self):
        core = Core()
        core.update(self.TAB, self.state(), 0)
        core.update(self.TAB, None, 5)
        self.assertIsNone(core.current(5)[0])
        core.update(self.TAB, self.state(), 10)
        self.assertIsNone(core.current(31)[0])
        core.forget_dead(200)
        self.assertEqual(core.entries, {})

    def test_newest_playing_tab_wins(self):
        core = Core()
        core.update(self.TAB, self.state(title="first"), 0)
        core.update(self.OTHER, self.state(title="second"), 3)
        core.update(self.TAB, self.state(title="first"), 5)
        self.assertEqual(core.current(6)[0].track.title, "second")
        core.update(self.OTHER, self.state(False, title="second"), 8)
        self.assertEqual(core.current(8)[0].track.title, "first")

    def test_extension_beats_the_browser(self):
        core = Core()
        core.update(self.BROWSER, self.state(title="guess"), 0)
        self.assertEqual(core.current(1), (core.entries[self.BROWSER].state, "mpris"))
        core.update(self.TAB, self.state(title="exact"), 2)
        self.assertEqual(core.current(3)[1], "extension")
        core.update(self.TAB, None, 4)
        self.assertIsNone(core.current(5)[0])  # closed is closed
        self.assertTrue(core.fallback_allowed(700))


class Settings(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patch = mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": folder.name, "XDG_STATE_HOME": folder.name + "/state"})
        patch.start()
        self.addCleanup(patch.stop)

    def test_template_is_the_defaults(self):
        config.config_file().parent.mkdir(parents=True)
        config.config_file().write_text(config.TEMPLATE)
        self.assertEqual(config.load(), (config.Config(), []))
        for name in config.Config().__dict__:
            self.assertIn(f"\n{name} = ", config.TEMPLATE)

    def test_bad_values_fall_back(self):
        config.config_file().parent.mkdir(parents=True)
        config.config_file().write_text('port = 80\nbutton = "yes"\napplication_id = "123"\nshow_year = false\nnew = 1\n')
        settings, problems = config.load()
        self.assertEqual(settings, config.Config(show_year=False))
        self.assertEqual(len(problems), 4)
        self.assertNotIn("123", " ".join(problems))
        config.config_file().write_text("port = = 5")
        self.assertEqual(len(config.load()[1]), 1)

    def test_saving_the_id_keeps_the_rest_and_is_private(self):
        config.save_application_id("1" * 18)
        config.config_file().write_text(config.config_file().read_text().replace("show_year = true", "show_year = false"))
        config.save_application_id("2" * 19)
        self.assertEqual(config.load(), (config.Config(application_id="2" * 19, show_year=False), []))
        self.assertEqual(config.config_file().stat().st_mode & 0o777, 0o600)
        for bad in ("", "abc", "1" * 16, "1" * 21, '1"\nport = 1', "１" * 18):
            with self.assertRaises(ValueError):
                config.save_application_id(bad)

    def test_sharing_is_off_until_turned_on(self):
        self.assertFalse(config.sharing())
        config.set_sharing(True)
        self.assertTrue(config.sharing())
        config.switch_file().write_text("broken")
        self.assertFalse(config.sharing())


class AppleSearch(unittest.TestCase):
    ALBUM = json.loads((ROOT / "tests/fixtures/album.json").read_text())
    PAGE = "https://music.apple.com/ua/album/all-hope-is-gone-deluxe-edition/1524813205"
    NAME = "All Hope Is Gone (Deluxe Edition)"

    def setUp(self):
        self.asked = []
        self.time = 0.0

    def lookup(self, answer):
        def get(url):
            self.asked.append(url)
            if isinstance(answer, Exception):
                raise answer
            return answer(url) if callable(answer) else answer

        def sleep(seconds):
            self.time += seconds
        return lookup.Lookup(get, lambda: self.time, sleep)

    def test_album_page(self):
        finder = self.lookup(self.ALBUM)
        found = finder.find("Sulfur", "Slipknot", self.NAME, self.PAGE)
        self.assertEqual((found["year"], found["duration"]), ("2008", 277.8))
        self.assertTrue(found["art"].endswith("/1024x1024bb.jpg"))
        self.assertTrue(found["url"].startswith("https://music.apple.com/us/album/"))
        self.assertNotIn("uo=", found["url"])
        self.assertIn("country=ua", self.asked[0])
        finder.find("Sulfur", "Slipknot", self.NAME, self.PAGE)
        self.assertEqual(len(self.asked), 1)

    def test_never_the_cover_of_another_release(self):
        self.assertIsNone(self.lookup(self.ALBUM).find("Sulfur", "Slipknot", "Sulfur - Single", self.PAGE))
        self.assertIsNone(self.lookup(self.ALBUM).find("Sulfur", "Somebody Else", self.NAME, self.PAGE))
        self.assertIsNone(self.lookup(self.ALBUM).find("Sulfur", "Slipknot", "", self.PAGE))

    def test_playlist_page_uses_search(self):
        self.lookup(self.ALBUM).find("Sulfur", "Slipknot", self.NAME, "https://music.apple.com/us/playlist/x/pl.123")
        self.assertIn("/search?term=Sulfur+Slipknot", self.asked[0])

    def test_stays_below_apples_limit_and_backs_off(self):
        finder = self.lookup({"results": []})
        for n in range(10):
            finder.find(f"song {n}", "x", "y", self.PAGE)
        self.assertGreaterEqual(self.time, 19 * lookup.GAP)
        finder = self.lookup(urllib.error.HTTPError("u", 429, "slow down", {}, None))
        finder.find("a", "b", "c", self.PAGE)
        before = len(self.asked)
        finder.find("d", "e", "f", self.PAGE)
        self.assertEqual(len(self.asked), before)

    def test_broken_answers(self):
        for broken in (None, [], {"results": 5}, {"results": [None, {"kind": "song"}]}, OSError("offline"), ValueError("html")):
            self.assertIsNone(self.lookup(broken).find("a", "b", "c", self.PAGE))

    def test_titles(self):
        self.assertEqual(lookup.plain("Héllo, World! (feat. Somebody)"), "helloworld")
        self.assertEqual(lookup.plain("Song - Single"), "song")
        self.assertNotEqual(lookup.plain("Song (Remix)"), lookup.plain("Song"))


class BrowserMedia(unittest.TestCase):
    PAGE = "https://music.apple.com/us/album/x/1"

    def players(self, status="Playing", page=PAGE, title="Sulfur", name="org.mpris.MediaPlayer2.firefox.instance_1_2"):
        def call(*args):
            if args[-1] == "ListNames":
                return [{"data": [["org.freedesktop.DBus", name]]}]
            return [{"type": "s", "data": status}, {"type": "a{sv}", "data": {
                "xesam:title": {"type": "s", "data": title}, "xesam:artist": {"type": "as", "data": ["Slipknot"]},
                "xesam:album": {"type": "s", "data": "Album"}, "xesam:url": {"type": "s", "data": page}}}]
        return mpris.read_players(call)

    def test_only_apple_music_in_browsers(self):
        self.assertEqual(list(self.players().values()), [("Sulfur", "Slipknot", "Album", self.PAGE, "Playing")])
        self.assertEqual(self.players(page="https://www.youtube.com/watch?v=1"), {})
        self.assertEqual(self.players(page="https://music.apple.com.evil.example/"), {})
        self.assertEqual(self.players(name="org.mpris.MediaPlayer2.vlc"), {})
        self.assertEqual(self.players(title=""), {})

    def test_progress_is_counted(self):
        songs = [("one", "Playing")]
        watcher = mpris.Watcher(None, lambda: {"p": (songs[0][0], "a", "b", self.PAGE, songs[0][1])})
        position = lambda now: watcher.poll(now)["p"][0].position
        self.assertIsNone(position(0))  # started in the middle of a song: unknown
        songs[0] = ("two", "Playing")
        self.assertEqual(position(10), 0)
        self.assertEqual(position(40), 30)
        songs[0] = ("two", "Paused")
        self.assertEqual(position(50), 40)
        self.assertEqual(position(90), 40)
        songs[0] = ("two", "Playing")
        self.assertEqual(position(100), 40)
        self.assertEqual(position(105), 45)
        songs[0] = ("two", "Stopped")
        self.assertEqual(watcher.poll(110), {})

    def test_repeat_drops_the_bar(self):
        guess = mpris.Guess()
        guess.see("a", True, 0, 100)
        guess.see("b", True, 10, 100)
        guess.see("b", True, 100, 100)
        self.assertEqual(guess.position(100), 90)
        guess.see("b", True, 130, 100)
        self.assertIsNone(guess.position(130))

    def test_lookup_fills_the_gaps_once(self):
        finder = mock.Mock()
        finder.find.return_value = {"art": ART, "year": "2008", "duration": 100.0, "url": URL}
        watcher = mpris.Watcher(finder, lambda: {"p": ("one", "a", "b", self.PAGE, "Playing")})
        self.assertTrue(watcher.enrich(watcher.poll(0)))
        states = watcher.poll(1)
        self.assertEqual((states["p"][0].track.art, states["p"][0].track.duration), (ART, 100.0))
        self.assertFalse(watcher.enrich(states))
        finder.find.assert_called_once()


if __name__ == "__main__":
    unittest.main()
