# For developers

```
music.apple.com tab
  page.js        reads Apple's player (MusicKit), runs in the page
  content.js     passes messages on
  background.js  POST http://127.0.0.1:47865/v1/state
        |
whistletune (Python, no dependencies, systemd user service)
  server.py      takes messages from the extension, refuses websites
  mpris.py       fallback: the browser's media info on D-Bus, through busctl
  lookup.py      fallback: cover, year and length from Apple's song search
  core.py        decides what counts as "now playing"
  activity.py    builds the card
  colors.py      picks the pause icon that fits the cover
  discord.py     sends it to the Discord app, below the update limit
```

## Try it

```
python3 -m unittest discover -s tests -t .
node --test tests/extension.test.mjs
packaging/install.sh        # installs this folder's version for you
packaging/build.sh          # builds dist/ and the unpacked extensions in build/
```

Tests never talk to a real Discord: `WHISTLETUNE_DISCORD_DIR` points the program at the pretend one in `tests/fake_discord.py`.

`python3 tests/firefox_check.py` plays real songs in a throwaway Firefox with a pretend Discord and prints the cards. Run it after changing `page.js`, because Apple can change its player at any time.

To load the extension in Firefox for a try: `packaging/build.sh`, then open `about:debugging#/runtime/this-firefox`, **Load Temporary Add-on**, and choose `build/firefox/manifest.json`. Firefox forgets it when you close it.

Firefox only keeps extensions signed by Mozilla. After a change in `extension/`, raise the version in both manifests, run `packaging/sign.sh` (needs your own Mozilla API keys) and commit `extension/whistletune-firefox.xpi`. A test checks this.

## Local connection

Every request needs the header `X-Whistletune: 1`. A website can't send it without asking first, and the program always says no. The `Host` and `Origin` headers are checked too. Links are only accepted if they lead to `music.apple.com`, covers only from `*.mzstatic.com`.

- `POST /v1/state`: `{"tab": 1, "state": "playing" | "paused" | "stopped", "title": ..., "artist": ..., "album": ..., "released": "2008-07-07", "art": ..., "color": "5a6b4c", "url": ..., "position": 8, "duration": 277.8, "live": false}`
- `POST /v1/sharing`: `{"on": true}`
- `GET /v1/status`

## Rules

- **Read [rules.md](rules.md) before changing what is sent to Discord.** Never commit an Application ID, not even in a test or a screenshot. `tests/test_rules.py` looks for them.
- Every fix gets a test, and every release a part at the top of `CHANGELOG.md`.
- The program's version is in `src/whistletune/__init__.py`. The extension has its own in both manifests, raised only when the extension changes. A tag `v1.2.3` makes the release.
