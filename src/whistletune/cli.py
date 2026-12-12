"""The `whistletune` command."""

import argparse
import http.client
import json
import shutil
import subprocess
import sys

from . import REPO, VERSION, config
from .server import HEADER

SERVICE = "whistletune.service"
PORTAL = "https://discord.com/developers/applications"
GUIDE = f"{REPO}/blob/main/docs/discord-app.md"
PRIVACY = f"{REPO}/blob/main/PRIVACY.md"

WHAT_IS_SHARED = """\
When sharing is on, Whistletune changes what your Discord profile shows:
  - While a song plays on music.apple.com, your profile gets a "Listening to" card with the song's
    title, artist, album, year, cover, progress and a link to it on Apple Music.
  - Everyone who can see your activity on Discord can see that card.
  - It disappears when you stop the music, close the tab or run "whistletune off".
It never sees your Discord password or token, and it saves no list of your songs.
"""


def ask_program(method, path, data=None):
    """The running program's answer, or None when it isn't running."""
    connection = http.client.HTTPConnection("127.0.0.1", config.load()[0].port, timeout=3)
    try:
        body = None if data is None else json.dumps(data)
        connection.request(method, path, body, {HEADER: "1", "Content-Type": "application/json"})
        response = connection.getresponse()
        answer = json.loads(response.read(65536))
        return answer if response.status == 200 and isinstance(answer, dict) and "version" in answer else None
    except (OSError, ValueError, http.client.HTTPException):
        return None
    finally:
        connection.close()


def systemctl(*args):
    if not shutil.which("systemctl"):
        return False
    return subprocess.run(["systemctl", "--user", *args], capture_output=True).returncode == 0


def yes(question):
    try:
        return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def switch(on):
    if ask_program("POST", "/v1/sharing", {"on": on}) is None:
        config.set_sharing(on)
        if on:
            print("Sharing is on, but the program isn't running. Start it with: whistletune restart")
            return 1
    print("Sharing is on." if on else "Sharing is off. Nothing is shown on your Discord profile.")
    return 0


def cmd_setup(_args):
    settings, _ = config.load()
    print(WHAT_IS_SHARED)
    if settings.application_id and not yes("You already have an Application ID saved. Replace it?"):
        pass
    else:
        print(f"""
You need your own free Discord application (about 2 minutes). Discord's rules don't allow one to be
included in an open-source program, so everybody makes their own. Step by step, with every field explained:
  {GUIDE}

In short: open {PORTAL}
  1. "New Application", name it "Whistletune". (Not "Apple Music" or "Discord": those names aren't yours to use.)
  2. Copy the "Application ID" from the "General Information" page.
  3. On the same page, paste this into "Privacy Policy URL": {PRIVACY}
""")
        try:
            value = input("Application ID: ").strip()
        except EOFError:
            return 1
        if not config.valid_application_id(value):
            print("That isn't an Application ID: it should be 17 to 20 digits and nothing else. Nothing was saved.")
            return 1
        config.save_application_id(value)
        print(f"Saved in {config.config_file()} (only you can read that file).")
    on = yes("\nShow the music you play on your Discord profile?")
    config.set_sharing(on)
    running = systemctl("restart", SERVICE)
    print("Sharing is on." if on else 'Sharing stays off. Turn it on whenever you like: whistletune on')
    if not running:
        print("Start the program with: whistletune run")
    return 0


def cmd_on(_args):
    if not config.load()[0].application_id:
        print("Set it up first: whistletune setup")
        return 1
    return switch(True)


def cmd_off(_args):
    return switch(False)


DISCORD = {
    "connected": "connected",
    "idle": "ready (connects when a song plays)",
    "waiting": "can't find the Discord app. Is it open?",
    "rejected": "Discord refused your Application ID. Check it with: whistletune setup",
}


def cmd_status(_args):
    status = ask_program("GET", "/v1/status")
    if status is None:
        print("Whistletune isn't running. Start it with: whistletune restart")
        return 1
    print(f"Whistletune {status['version']}")
    if not status["ready"]:
        print("Setup:   not done yet, run: whistletune setup")
    print(f"Sharing: {'on' if status['sharing'] else 'off (turn it on with: whistletune on)'}")
    print(f"Discord: {DISCORD.get(status['discord'], status['discord'])}")
    if status["problem"] and status["discord"] == "connected":
        print(f"         Discord's last complaint: {status['problem']}")
    if song := status["song"]:
        by = f" by {song['artist']}" if song["artist"] else ""
        print(f"Song:    {song['title']}{by}{'' if song['playing'] else ' (paused)'}")
        print(f"From:    {'the browser extension' if status['source'] == 'extension' else 'the browser (no extension, so the progress is a guess)'}")
    else:
        print("Song:    nothing")
    return 0


def cmd_doctor(_args):
    from .discord import find_sockets
    from .mpris import read_players

    good = True

    def line(ok, message, fix=""):
        nonlocal good
        good = good and ok
        print(f"{'OK ' if ok else '!! '} {message}" + (f"\n    -> {fix}" if fix and not ok else ""))

    settings, problems = config.load()
    for problem in problems:
        line(False, f"Settings: {problem}", f"fix it in {config.config_file()}, then: whistletune restart")
    line(bool(settings.application_id), "Application ID is saved" if settings.application_id else "No Application ID yet",
         "whistletune setup")
    status = ask_program("GET", "/v1/status")
    line(status is not None, "The program is running" if status else "The program isn't running",
         f"whistletune restart. If that doesn't help, see why: journalctl --user -u {SERVICE} -n 20")
    sharing = status["sharing"] if status else config.sharing()
    line(sharing, "Sharing is on" if sharing else "Sharing is off", "whistletune on")
    line(bool(find_sockets()), "Discord is open" if find_sockets() else "The Discord desktop app isn't open",
         "open Discord's desktop app (Discord in a browser tab can't show this)")
    if status:
        if status["discord"] == "rejected":
            line(False, f"Discord refused the connection: {status['problem']}", "whistletune setup")
        seen = status["extension"]
        line(seen is not None, "The browser extension has been heard from" if seen is not None
             else "Nothing from the browser extension since the program started",
             "play a song on music.apple.com; if this stays, check that the extension is installed and reload the page")
    try:
        players = read_players()
        print(f"OK  The browser shows {len(players)} Apple Music player(s) to your desktop")
    except Exception as error:
        print(f"--  The fallback without the extension doesn't work here ({type(error).__name__})")
    print("\nAlso check in Discord: User Settings > Activity Privacy > share your activity is on."
          f"\nStill stuck? {REPO}/issues")
    return 0 if good else 1


def cmd_restart(_args):
    if systemctl("restart", SERVICE):
        print("Restarted.")
        return 0
    print("The background service isn't installed. You can run it in this window with: whistletune run")
    return 1


def cmd_run(_args):
    from .daemon import run
    return run()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="whistletune", description="Shows what you play on Apple Music (web) on your Discord profile.",
                                     epilog=f"Not made by or connected to Apple or Discord. Help and problems: {REPO}/issues")
    parser.add_argument("--version", action="version", version=f"whistletune {VERSION}")
    commands = parser.add_subparsers(metavar="command", required=True)
    for name, function, explanation in (
        ("setup", cmd_setup, "connect it to your own Discord application and choose whether to share"),
        ("on", cmd_on, "show your music on Discord"),
        ("off", cmd_off, "stop showing it"),
        ("status", cmd_status, "what is happening right now"),
        ("doctor", cmd_doctor, "find out why it doesn't work"),
        ("restart", cmd_restart, "restart the background program (after changing settings)"),
        ("run", cmd_run, "run in this window (the background service does this for you)"),
    ):
        commands.add_parser(name, help=explanation, description=explanation).set_defaults(function=function)
    args = parser.parse_args(argv)
    try:
        return args.function(args)
    except KeyboardInterrupt:
        return 130
