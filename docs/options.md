# Options

The settings file is `~/.config/whistletune/config.toml`. `whistletune setup` creates it. After a change, run `whistletune restart`. A wrong value is ignored, and `whistletune doctor` tells you about it.

| Option | Default | What it does |
|---|---|---|
| `application_id` | `""` | Your own Discord Application ID, see [how to get it](discord-app.md) |
| `show_album` | `true` | Show the album |
| `show_year` | `true` | Show the year the song came out |
| `button` | `true` | The "Listen on Apple Music" button. **You can't see buttons on your own profile**, only others can; that is how Discord works |
| `clear_paused_after` | `30` | Minutes until a paused song disappears. `0` hides it as soon as you pause |
| `browser_fallback` | `true` | Without the extension, use what your browser tells the desktop about the song |
| `lookup` | `true` | Without the extension, ask Apple's public song search for the cover, year and length |
| `port` | `47865` | Where the extension reaches the program. Change it in the extension's popup too |
| `log_level` | `"info"` | `"debug"` writes more to the log, **including song titles** |

## Commands

| Command | What it does |
|---|---|
| `whistletune setup` | save your Application ID and choose whether to share |
| `whistletune on` / `off` | start or stop showing your music; it remembers your choice |
| `whistletune status` | what is happening right now |
| `whistletune doctor` | check everything and say how to fix what's wrong |
| `whistletune restart` | restart the background program |
| `whistletune run` | run it in this window instead (for systems without systemd) |
