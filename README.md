<img src="assets/icon.png" alt="" width="96" align="right">

# Whistletune

Shows what you play on **Apple Music in your browser** on your Discord profile, as "Listening to Whistletune for Apple Music": song, artist, album, year, cover and a progress bar. For Linux.

<img src="assets/card.png" alt="The card on a Discord profile: Listening to Whistletune for Apple Music, with song, artist, album, year and a progress bar" width="431">

- **Doesn't touch your Discord account.** No password, no token, no modified Discord. It uses the [official connection](https://docs.discord.com/developers/topics/rpc) that the Discord app offers to programs on your computer.
- **Off until you turn it on**, and off again with one click.
- **Keeps nothing.** No account, no tracking, no list of your songs. See [PRIVACY.md](PRIVACY.md).

## Install

You need Linux, Python 3.11 or newer, the Discord desktop app, and Firefox, Zen, Chrome or a similar browser.

### 1. Install the program

```
curl -fsSL https://github.com/fugaiii/whistletune/releases/latest/download/install.sh | bash
```

### 2. Add the browser extension

- **Firefox, Zen and similar:** in that browser, click **[add the extension](https://github.com/fugaiii/whistletune/releases/latest/download/whistletune-firefox.xpi)**, then confirm. Mozilla checked and signed it, and it updates by itself. [Doesn't work?](docs/guide.md#adding-the-extension-doesnt-work-firefox-zen)
- **Chrome and similar:** download `whistletune-chromium.zip` from the [newest release](https://github.com/fugaiii/whistletune/releases/latest) and unpack it. Open `chrome://extensions`, turn on **Developer mode**, click **Load unpacked** and choose the unpacked folder.

It works without the extension too, but then the progress bar is a guess.

### 3. Connect it to Discord

```
whistletune setup
```

This asks for your own free Discord Application ID. Making one takes about 2 minutes: [here is how](docs/discord-app.md). (Discord's rules don't allow us to include one.)

Now play something on [music.apple.com](https://music.apple.com).

## Everyday use

| | |
|---|---|
| `whistletune off` / `on` | stop or start showing your music (also in the extension's popup) |
| `whistletune status` | what is happening right now |
| `whistletune doctor` | find out why something doesn't work |

More: [all options](docs/options.md) · [help and questions](docs/guide.md) · [how Discord's rules are followed](docs/rules.md) · [for developers](docs/developers.md)

**Remove it:** `~/.local/lib/whistletune/uninstall.sh` (add `--purge` to delete your settings too).

## Something wrong?

[Report a problem](https://github.com/fugaiii/whistletune/issues), also if you think the program or somebody using it breaks a rule. Every report gets read.

---

Whistletune is an independent, unofficial project. It is not affiliated with, authorized, sponsored or approved by Apple Inc. or Discord Inc. Apple and Apple Music are trademarks of Apple Inc., registered in the U.S. and other countries and regions. Discord is a trademark of Discord Inc.

License: [GPL-3.0](LICENSE)
