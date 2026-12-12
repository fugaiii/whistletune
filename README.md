<h1 align="center">Whistletune</h1>

<p align="center">
Shows what you play on <b>Apple Music in your browser</b> on your Discord profile. For Linux.
</p>

<p align="center">
<a href="#install"><b>Install</b></a> ·
<a href="docs/guide.md">Guide</a> ·
<a href="docs/options.md">All options</a> ·
<a href="CHANGELOG.md">What's new</a>
</p>

<p align="center">
<img src="assets/card.png" width="640" alt="The card on a Discord profile: Listening to Whistletune for Apple Music, with cover, song, artist, album, year and a progress bar">
</p>
<p align="center"><i>How it looks on your Discord profile</i></p>

## Why Whistletune?

- 🔒 **Stays out of your Discord account.** No password, no token, no modified Discord. It uses the
  [official connection](https://docs.discord.com/developers/topics/rpc) that the Discord app offers to programs on your computer.
- 🎵 **The real position.** The bar follows when you skip ahead, and the card stands still when you pause.
- 👋 **Off until you turn it on**, and off again with one click.
- 🧹 **Keeps nothing.** No account, no tracking, no list of your songs. [Privacy](PRIVACY.md)
- 📜 **Made to follow Discord's rules for apps.** [Every rule, and how](docs/rules.md)
- 💗 **Free and open source.** No ads, no paid version. Anyone can read [the code](src) and check all of this.

## Install

You need **Linux**, Python 3.11 or newer, the Discord **desktop app**, and Firefox, Zen, Chrome or a similar browser.

### 1. Install the program

Copy this line into a terminal:

```bash
curl -fsSL https://github.com/fugaiii/whistletune/releases/latest/download/install.sh | bash
```

### 2. Add the browser extension

**Firefox, Zen, LibreWolf, Floorp, Waterfox:** in that browser, open
**[whistletune-firefox.xpi](https://github.com/fugaiii/whistletune/releases/latest/download/whistletune-firefox.xpi)** and
click **Add**. It's signed by Mozilla and updates by itself.

**Chrome, Brave, Edge, Vivaldi, Opera:**
1. Download **`whistletune-chromium.zip`** from the [**Releases page**](https://github.com/fugaiii/whistletune/releases/latest)
   and unpack it.
2. Open **`chrome://extensions`** and turn on **Developer mode**.
3. Click **Load unpacked** and choose that folder. Keep the folder afterwards.

It works without the extension too, but then the progress bar is a guess.
[Something not working?](docs/guide.md#adding-the-extension-doesnt-work-firefox-zen)

### 3. Connect it to Discord

```bash
whistletune setup
```

This asks for your own free Discord Application ID. Making one takes about 2 minutes: [here is how](docs/discord-app.md).
(Discord's rules don't allow us to include one.)

Now play something on [music.apple.com](https://music.apple.com).

## Using it

| Command | What it does |
|---|---|
| `whistletune on` / `off` | Start or stop showing your music (also in the extension's popup) |
| `whistletune status` | What is happening right now |
| `whistletune doctor` | Find out why something doesn't work |

**Updating:** run the install line again (the Firefox extension updates by itself) ·
**Uninstalling:** `~/.local/lib/whistletune/uninstall.sh` (add `--purge` to delete your settings too) ·
**[Troubleshooting](docs/guide.md)**

## Help and license

Found a bug, have an idea, or think that the program or somebody using it breaks a rule?
[Open an issue](https://github.com/fugaiii/whistletune/issues). Every report gets read.
Want to work on the code? See [For developers](docs/developers.md).

Whistletune is free software under the [GPL-3.0](LICENSE): use it, change it and share it, as long as shared versions stay open source.

It is an independent, unofficial project, not affiliated with, authorized, sponsored or approved by Apple Inc. or Discord Inc.
Apple and Apple Music are trademarks of Apple Inc., registered in the U.S. and other countries and regions. Discord is a trademark of Discord Inc.
