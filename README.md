# Whistletune

Shows the song you play on [music.apple.com](https://music.apple.com) on your Discord profile. For Linux.

<p align="center">
<img src="assets/card.png" width="705" alt="The card on a Discord profile: Listening to Whistletune for Apple Music, with cover, song, artist, album, year and a progress bar">
</p>

## How it works

A browser extension sees which song is playing and tells a small program on your computer. The program hands it to your Discord app, and Discord shows it on your profile. Your songs aren't saved. [Privacy](PRIVACY.md)

## Install

**1.** Install the program (needs Python 3.11 or newer):

```
curl -fsSL https://github.com/fugaiii/whistletune/releases/latest/download/install.sh | bash
```

**2.** Add the extension: **[Firefox, Zen](https://github.com/fugaiii/whistletune/releases/latest/download/whistletune-firefox.xpi)** or **[Chrome](docs/guide.md#add-the-extension-to-chrome)** ([why 127.0.0.1?](docs/guide.md#why-does-it-want-access-to-127001))

**3.** Connect it to the Discord desktop app:

```
whistletune setup
```

It asks for your own free Discord Application ID. [How to get one](docs/discord-app.md)

`whistletune off` hides your music, `whistletune on` shows it again.

[Help](docs/guide.md) · [Options](docs/options.md) · [Discord's rules](docs/rules.md) · [For developers](docs/developers.md) · [Report a problem](https://github.com/fugaiii/whistletune/issues)

<sub>Unofficial: not affiliated with, authorized, sponsored or approved by Apple Inc. or Discord Inc. Apple and Apple Music are trademarks of Apple Inc., registered in the U.S. and other countries and regions. Discord is a trademark of Discord Inc. License: [GPL-3.0](LICENSE)</sub>
