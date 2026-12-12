"""Settings (a file the user edits) and the on/off switch (a file the program writes)."""

import json
import logging
import os
import re
import tomllib
from dataclasses import dataclass, fields
from pathlib import Path

log = logging.getLogger(__name__)
NAME = "whistletune"


def _folder(variable, default):
    return Path(os.environ.get(variable) or Path.home() / default) / NAME


def config_file():
    return _folder("XDG_CONFIG_HOME", ".config") / "config.toml"


def switch_file():
    return _folder("XDG_STATE_HOME", ".local/state") / "sharing.json"


@dataclass
class Config:
    application_id: str = ""
    show_album: bool = True
    show_year: bool = True
    button: bool = True
    clear_paused_after: int = 30  # minutes
    browser_fallback: bool = True
    lookup: bool = True
    port: int = 47865
    log_level: str = "info"


TEMPLATE = """\
# Whistletune settings. After a change, run:  whistletune restart
# Every option is explained here: https://github.com/fugaiii/whistletune/blob/main/docs/options.md

# Your own Discord Application ID. "whistletune setup" fills this in.
# Keep it to yourself: Discord's rules say it must not be published in open-source projects.
application_id = ""

# What the card shows
show_album = true
show_year = true
button = true                # the "Listen on Apple Music" button

# Remove a paused song from your profile after this many minutes
clear_paused_after = 30

# Without the browser extension: use what the browser tells your desktop about the song
browser_fallback = true
# ...and ask Apple's public song search for its cover, year and length
lookup = true

# Where the browser extension reaches this program (if you change it, change it in the extension too)
port = 47865

# "info" or "debug" (debug writes song titles to the log)
log_level = "info"
"""


def valid_application_id(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9]{17,20}", value) is not None


def _problem(name, value):
    expected = type(getattr(Config, name))
    if type(value) is not expected:
        return {bool: "must be true or false", int: "must be a whole number", str: "must be text in quotes"}[expected]
    if name == "application_id" and value and not valid_application_id(value):
        return "must be the 17 to 20 digits from Discord's Developer Portal"
    if name == "port" and not 1024 <= value <= 65535:
        return "must be between 1024 and 65535"
    if name == "clear_paused_after" and not 0 <= value <= 24 * 60:
        return "must be between 0 and 1440 minutes"
    if name == "log_level" and value not in ("info", "debug"):
        return 'must be "info" or "debug"'
    return None


def load(path=None):
    """(Config, list of problems). A missing file or a bad value falls back to the default."""
    path = path or config_file()
    config, problems = Config(), []
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return config, problems
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        return config, [f"{path} can't be read, so every setting is at its default: {error}"]
    known = {f.name for f in fields(Config)}
    for name, value in data.items():
        if name not in known:
            problems.append(f'unknown setting "{name}"')
        elif problem := _problem(name, value):
            problems.append(f"{name} {problem}")  # never print the value: it could be the Application ID
        else:
            setattr(config, name, value)
    return config, problems


def _write_private(path, content):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = path.with_name(path.name + ".new")
    with open(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as file:
        file.write(content)
    os.replace(temporary, path)


def save_application_id(value, path=None):
    """Writes the ID into the settings file and leaves the rest of the file alone."""
    if not valid_application_id(value):
        raise ValueError("not an Application ID")
    path = path or config_file()
    try:
        content = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        content = TEMPLATE
    line = f'application_id = "{value}"'
    content, count = re.subn(r"(?m)^\s*application_id\s*=.*$", line, content, count=1)
    _write_private(path, content if count else f"{line}\n{content}")


def sharing():
    """Off until the user turns it on."""
    try:
        return json.loads(switch_file().read_text(encoding="utf-8")).get("sharing") is True
    except (OSError, ValueError, AttributeError):
        return False


def set_sharing(on):
    _write_private(switch_file(), json.dumps({"sharing": bool(on)}) + "\n")
