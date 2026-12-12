# Make your own Discord application

Every program that shows something on a Discord profile needs an "application" at Discord. It is free and takes about 2 minutes.

**Why can't Whistletune bring its own?** Discord's [Developer Terms](https://support-dev.discord.com/hc/en-us/articles/8562894815383-Discord-Developer-Terms-of-Service), section 2(d), count the Application ID as a credential and say that credentials "may not be embedded in open source projects". So everybody uses their own.

## Steps

1. Open <https://discord.com/developers/applications> and log in with your normal Discord account.
2. Click **New Application**.
   - **Name:** `Whistletune`. The card itself says "Whistletune for Apple Music", and in the member list your friends see the song. You can choose another name that is yours. Don't use "Apple Music", "Spotify", "Discord" or any other product's name: Discord doesn't allow applications to pretend to be something else.
   - Accept Discord's developer terms. They are an agreement between you and Discord, so do read them.
3. On the **General Information** page, fill in:

   | Field | What to enter |
   |---|---|
   | App Icon | optional: [this whistle](../assets/icon.png) |
   | Description | `Shows what I play on Apple Music (web) on my Discord profile. Unofficial, not affiliated with Apple.` |
   | Privacy Policy URL | `https://github.com/fugaiii/whistletune/blob/main/PRIVACY.md` |

   Click **Save Changes**.
4. Copy the **Application ID** on the same page.
5. Run `whistletune setup` and paste it.

You don't need a bot, a "client secret", a public key or any pictures under "Rich Presence". If some page ever asks you for a token, don't enter it: Whistletune never needs one.

## Good to know

- **Keep the ID to yourself.** It isn't a password, but Discord's terms ask you to treat it as confidential. Don't post it in screenshots or bug reports.
- **You are the developer of your application** in Discord's eyes, so Discord's [Developer Policy](https://support-dev.discord.com/hc/en-us/articles/8563934450327-Discord-Developer-Policy) applies to you. What Whistletune does to follow it is listed in [rules.md](rules.md).
- **Don't need it any more?** Delete the application on the same website.
