# Privacy policy

Last changed: December 16, 2026

Whistletune runs on your own computer. Its makers have no server and receive nothing: no songs, no statistics, no error reports.

## What it uses, and why

| What | Why | Where it goes |
|---|---|---|
| The song playing on music.apple.com: title, artist, album, year, cover address and average colour, link, length, position, playing or paused | To show it on your Discord profile | From the browser extension to the Whistletune program on the same computer, and from there to your Discord app. **Discord shows it to everyone who can see your activity.** |
| Whether the song is one of your favourites | Only if you turn on "Star on favourites" in the extension: to show a star on the card | The extension asks Apple from the open Apple Music page, with your normal sign-in there. The answer goes the same way as the song. **Discord shows the star to everyone who can see your activity** |
| The same song details from your browser's media information | Only when the extension isn't installed | Stays on your computer until it goes to your Discord app |
| Title, artist or album number, and the country in the page's address | Only without the extension: to find the cover, year and length | To Apple's public song search (itunes.apple.com). Turn it off with `lookup = false` |
| Your Discord Application ID | Discord needs it to know which application is talking | Saved in your settings file, which only you can read. Sent only to your Discord app |

When Discord shows a card, it loads the cover from Apple's picture server, and the pause icon and star from GitHub. Discord does that with its own servers.

Firefox and similar browsers regularly ask GitHub whether there is a newer version of the extension, as they do for every extension. No songs or settings are sent. You can turn this off for Whistletune in `about:addons`.

## What it never uses

- Your Discord password, token, messages, friends or servers. When a program connects, the Discord app sends your Discord name and picture as a greeting. Whistletune throws that away without using, saving or showing it.
- Your Apple account, library or listening history, except for the favourites star if you turn it on. It never changes anything there.
- Any website other than music.apple.com.
- Private (incognito) windows. The extension doesn't run there.

## How long it is kept

The current song is only in memory, and it is gone when you stop the music, close the tab, turn sharing off or stop the program. Nothing about songs is written to disk, except if you set `log_level = "debug"` yourself while looking for a problem.

Two small files stay on your computer: your settings (`~/.config/whistletune/`) and whether sharing is on (`~/.local/state/whistletune/`).

## Your choices

- **Nothing is shown until you turn sharing on.** Stop at any time with `whistletune off` or the switch in the extension. The card disappears from your profile.
- **Delete everything:** `~/.local/lib/whistletune/uninstall.sh --purge`, remove the extension from your browser, and delete your application in Discord's Developer Portal. There is nothing to ask us to delete, because we have nothing. For what Discord keeps, see [Discord's privacy policy](https://discord.com/privacy).

Like Discord itself, Whistletune isn't meant for children under 13, or under the minimum age for Discord in your country.

## Changes and questions

Changes to this page are listed in its [history](https://github.com/fugaiii/whistletune/commits/main/PRIVACY.md). Questions: [open an issue](https://github.com/fugaiii/whistletune/issues).
