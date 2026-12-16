# How Discord's rules are followed

Checked on December 12, 2026 against the [Developer Policy](https://support-dev.discord.com/hc/en-us/articles/8563934450327-Discord-Developer-Policy) and [Developer Terms](https://support-dev.discord.com/hc/en-us/articles/8562894815383-Discord-Developer-Terms-of-Service) (both effective July 8, 2024), the [Community Guidelines](https://discord.com/guidelines), the [brand rules](https://discord.com/branding) and the [developer documentation](https://docs.discord.com/developers/topics/rpc). This is our own reading, not legal advice and not an approval by Discord.

Where possible, a test (`tests/test_rules.py`) checks the rule on every change.

## Developer Policy

| Rule | What Whistletune does |
|---|---|
| 1, 2: Only change something or start something with clear permission | Sharing is **off** after installing. `setup` first explains what others will see, then asks. Pressing Enter means no. The star on favourites has its own switch, also off at first |
| 3: Don't get around privacy, safety or security features | It only hands the song to the Discord app. Discord's own settings ("Activity Privacy", "Invisible") decide whether anybody sees it |
| 4: Never ask for passwords or tokens | It needs neither, and there is no field to enter one |
| 5, 6, 7: No unwanted messages, no advertising | It can't send messages. The card only links to the song that is playing, never to Whistletune or anything else |
| 8, 10, 11: Nothing dangerous, illegal or against the Community Guidelines | It shows the name of a song |
| 9: Not for people under Discord's minimum age | Said in the [privacy policy](../PRIVACY.md) |
| 12: Don't pretend to be something else | Its own name and picture. The card says "Whistletune for Apple Music", never only "Apple Music", and the guide says not to give your application that name either |
| 13: No fake engagement | The card only shows a song while your player really plays it. A song that was never played isn't shown |
| 14: Don't come back after a ban | Doesn't apply |
| A way to report problems | Links to the issue page in the README, the extension and the command line |
| 15 to 21: Careful with data from Discord | The Discord app greets every program with the user's name and picture. They are dropped immediately: not used, saved, logged or sent |
| Limits | At most 4 updates in 20 seconds; Discord allows 5 |

## Developer Terms

| Section | What Whistletune does |
|---|---|
| 1(b): Honest information about the application | The [guide](discord-app.md) has an honest name and description to copy |
| 2(b): Only use the interfaces as documented | One documented command (`SET_ACTIVITY`) with documented fields. Discord's app isn't changed, and modified versions of it aren't supported |
| 2(d): Credentials, including the Application ID, may not be embedded in open-source projects | There is none in the code, the releases or the history. Everybody uses their own, saved in a file only they can read |
| 4: Respect other people's rights | Links go to the song on Apple Music. The cover is Apple's own, used only to show which song it is, and always links to that song. No Apple or Discord logos; the star is a plain star we drew ourselves |
| 5(a): A privacy policy that is easy to find | [PRIVACY.md](../PRIVACY.md), linked in the README and the extension, and entered in the Developer Portal |
| 5(b), (c): Keep and protect data | Nothing from Discord is kept, so there is nothing to lose |
| 8(c): Don't suggest that Discord supports this | "Not affiliated with Discord" in the README and the extension |

## Other rules

- **Testing:** Discord suggests testing with an account that is only in your own server, because cards are public. The automatic tests use a pretend Discord and never touch a real one.
- **Apple:** Its [trademark rules](https://www.apple.com/legal/intellectual-property/guidelinesfor3rdparties.html) don't allow "Apple" in a product's name, but do allow phrases like "for Apple Music" after it. The song search is only used without the extension, at most 10 times a minute (Apple allows about 20), and covers always link to the song on Apple Music.
- **Mozilla:** The extension says what it reads (`websiteContent`), has no minified or remote code and doesn't run in private windows.

## When changing something

Read the current rules again before you add a new field, command, link or kind of data, and update the date at the top.
