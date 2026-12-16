# Help and questions

**First try `whistletune doctor`.** It checks everything and tells you how to fix what it finds.

## Add the extension to Chrome

This also works in Brave, Edge, Vivaldi and Opera.

1. Download `whistletune-chromium.zip` from the [newest release](https://github.com/fugaiii/whistletune/releases/latest) and unpack it.
2. Open `chrome://extensions` and turn on **Developer mode**.
3. Click **Load unpacked** and choose the unpacked folder. Keep the folder afterwards.

## Adding the extension doesn't work (Firefox, Zen)

1. Download `whistletune-firefox.xpi` from the [newest release](https://github.com/fugaiii/whistletune/releases/latest) (right-click, **Save Link As...**).
2. Open `about:addons` in the address bar.
3. Click the gear, then **Install Add-on From File...** and choose the file.

You need Firefox 140 or newer, or a browser based on it. The extension has no page on Firefox Add-ons, so you can't find it by searching there.

## Why does it want access to 127.0.0.1?

`127.0.0.1` is your own computer, not a website. The extension hands the song to the Whistletune program there, and the program gives it to your Discord app. "Collects website content" in the same window means the details of that song.

**Another program uses 127.0.0.1 too?** That's fine. Many programs do, and each has its own port, like apartments in one building. Whistletune uses port 47865.

Only two programs with the same port get in each other's way. Then `whistletune doctor` says that the program isn't running, and [its log](#see-what-the-program-is-doing) says `Address already in use`. To change the port:

1. Set another number in `~/.config/whistletune/config.toml`, for example `port = 47866`.
2. Run `whistletune restart`.
3. Enter the same number under **Port** in the extension's popup.

## Can the card just say "Listening to Apple Music"?

No. Discord doesn't allow an app to appear under another product's name, and Apple doesn't allow its name as the name of somebody else's app. "Whistletune for Apple Music" is fine, so that's what the card says. In the member list, your friends see the artist.

## Nothing shows up on my profile

1. Is the Discord **desktop app** open? Discord in a browser tab can't show this.
2. In Discord, open **User Settings > Activity Privacy** and allow sharing your activity. Whistletune respects that setting and can't get around it. If your status is "Invisible", nobody sees your activity either.
3. Did you install the extension while music.apple.com was already open? Reload that page.
4. Click the extension's button. It says what is missing.

## I don't see the button

Nobody sees the buttons on their own profile. Your friends do.

## Show a star on my favourites

Click the extension's button and turn on **Star on favourites**. While one of your favourite songs plays, a small star sits on the corner of the cover. You need the extension, and you have to be signed in on music.apple.com.

It's off at first, because everyone who can see your activity sees the star too. Discord has room for one small icon, so when you pause, the pause icon takes its place. Songs without a cover can't have a star.

## The progress bar is wrong or missing

Without the extension, the browser reports a wrong position for Apple Music, so Whistletune counts from the moment the song changed. If it didn't see the song start, it shows no bar. Install the extension for the exact position.

## The bar is full when I pause

Discord has no "paused" state, and it can't show a bar that stopped halfway. So the card says that the listening ended where you paused: both numbers show your position, and the bar is full. Point at the pause icon to see the length of the song too. To hide the card when you pause, set [`clear_paused_after = 0`](options.md).

## There is no cover

It didn't find the cover of exactly this release. It would rather show none than the cover of another album. Songs you uploaded yourself often have no public cover.

## It updates a few seconds late

Discord allows 5 updates in 20 seconds, and Whistletune stays below that. If you skip through many songs, only the last one is sent.

## Does it work with...

- **Discord from Flatpak or Snap:** yes.
- **Modified Discord apps:** no, and it won't. They are against Discord's terms.
- **Private windows:** no, on purpose.
- **The Apple Music app, Windows or macOS:** no.
- **Other programs that show something on Discord:** yes, each has its own connection. Discord decides which card it shows first.

## Update or remove it

- **Update:** run the install line again. In Firefox and Zen, the extension updates by itself.
- **Remove:** `~/.local/lib/whistletune/uninstall.sh` (add `--purge` to delete your settings too). Then remove the extension in your browser.

## See what the program is doing

```
journalctl --user -u whistletune -n 50
```

Song titles only appear there if you set `log_level = "debug"`.

## Still stuck, or something breaks a rule?

[Open an issue](https://github.com/fugaiii/whistletune/issues). Please leave out your Application ID.
