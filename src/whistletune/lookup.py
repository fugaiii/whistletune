"""Asks Apple's public song search for a cover, year and length.

Only used when the browser extension isn't installed: the extension already knows all of this.
Apple allows about 20 questions a minute; we ask at most 10. Answers are kept in memory only, so there is
no list of the songs you played anywhere on disk.
"""

import json
import logging
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import OrderedDict

from . import VERSION
from .model import art_url, song_url, year

log = logging.getLogger(__name__)
API = "https://itunes.apple.com/"
GAP = 6.0  # seconds between two questions
KEEP = 200


def plain(value):
    """Makes titles comparable: no case, accents, punctuation or "(feat. ...)"."""
    value = re.sub(r"\s*[(\[](?:feat|ft|with)\b[^)\]]*[)\]]", "", value or "", flags=re.I)
    value = re.sub(r"\s+-\s+(?:Single|EP)$", "", value, flags=re.I)
    value = unicodedata.normalize("NFKD", value.casefold())
    return "".join(c for c in value if c.isalnum())


def page_info(url):
    """(country, album id or None) from an Apple Music address."""
    parts = urllib.parse.urlsplit(url or "")
    country = re.match(r"/([a-z]{2})(?:/|$)", parts.path)
    album = re.match(r"/[a-z]{2}/album/(?:[^/]+/)?(\d+)$", parts.path)
    return country.group(1) if country else "us", album.group(1) if album else None


def pick(results, title, artist, album):
    """The result that is this exact release. A wrong cover is worse than none, so no guessing by title alone."""
    for item in results:
        if not isinstance(item, dict) or item.get("kind") != "song":
            continue
        if plain(item.get("trackName")) != plain(title) or not plain(title):
            continue
        if not plain(album) or plain(item.get("collectionName")) != plain(album):
            continue
        ours, theirs = plain(artist), plain(item.get("artistName"))
        if ours and theirs and ours not in theirs and theirs not in ours:
            continue
        return item
    return None


def details(item):
    art = item.get("artworkUrl100")
    length = item.get("trackTimeMillis")
    link = item.get("trackViewUrl")
    return {
        "art": art_url(re.sub(r"/100x100bb\.(\w+)$", r"/1024x1024bb.\1", art)) if isinstance(art, str) else "",
        "year": year(item.get("releaseDate")),
        "duration": length / 1000 if isinstance(length, int) and length > 0 else None,
        "url": song_url(re.sub(r"&uo=\d+$", "", link)) if isinstance(link, str) else "",
    }


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": f"Whistletune/{VERSION}"})
    with urllib.request.urlopen(request, timeout=5) as response:
        return json.loads(response.read(2 << 20))


class Lookup:
    def __init__(self, get=fetch, clock=time.monotonic, sleep=time.sleep):
        self.get, self.clock, self.sleep = get, clock, sleep
        self.known = OrderedDict()
        self.last = None
        self.blocked_until = 0.0

    def _ask(self, kind, **query):
        if self.last is not None and (wait := self.last + GAP - self.clock()) > 0:
            self.sleep(wait)
        self.last = self.clock()
        data = self.get(API + kind + "?" + urllib.parse.urlencode(query))
        results = data.get("results") if isinstance(data, dict) else None
        return results if isinstance(results, list) else []

    def find(self, title, artist, album, page):
        """A dict with art, year, duration and url, or None."""
        key = (title, artist, album)
        if key in self.known:
            self.known.move_to_end(key)
            return self.known[key]
        if self.clock() < self.blocked_until:
            return None
        country, album_id = page_info(page)
        try:
            item = None
            if album_id:
                item = pick(self._ask("lookup", id=album_id, entity="song", country=country, limit=200), title, artist, album)
            if item is None:
                term = f"{title} {artist}".strip()[:200]
                item = pick(self._ask("search", term=term, media="music", entity="song", limit=25, country=country), title, artist, album)
        except urllib.error.HTTPError as error:
            if error.code in (403, 429):
                self.blocked_until = self.clock() + 600
            log.info("Apple's song search answered with error %s", error.code)
            return None
        except (OSError, ValueError) as error:
            log.info("Apple's song search can't be reached (%s)", type(error).__name__)
            self.blocked_until = self.clock() + 30
            return None
        self.known[key] = found = details(item) if item else None
        while len(self.known) > KEEP:
            self.known.popitem(last=False)
        return found
