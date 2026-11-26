# DISHA AI — Discord Social Entertainment Bot

Cute + Funny Hinglish companion powered by Gemini, `discord.py`, and SQLite.

## Included
- Gemini AI chat: `/ai`, `/resetchat`
- Fun: `/joke`, `/fact`, `/riddle`, `/truth`, `/dare`, `/quiz`, `/love`, `/compliment`, `/roast`
- XP/levels: `/rank`, `/leaderboard`
- Coins: `/daily`, `/balance`, `/work`, `/pay`
- Welcome system: `/setwelcome`, `/setwelcomemessage`, `/welcometest`
- Moderation: `/warn`, `/warnings`, `/clear`, `/timeout`, `/untimeout`
- Community: `/poll`, `/serverinfo`, `/avatar`, `/ping`, `/help`
- SQLite persistence for settings, XP, coins, warnings, and recent AI chat history

## 1. Create Discord application
1. Visit https://discord.com/developers/applications and create an application named **DISHA**.
2. Open **Bot** and create/reset the bot token. Keep it secret.
3. Under **OAuth2 → URL Generator**, select scopes `bot` and `applications.commands`.
4. Grant only the permissions needed: View Channels, Send Messages, Embed Links, Read Message History, Manage Messages, Moderate Members. Add Manage Roles only if you later implement role automation.
5. Invite the bot using the generated URL.
6. Under **Bot → Privileged Gateway Intents**, enable **Server Members Intent** for automatic join welcomes. If you enable message mention-chat, also enable **Message Content Intent**.

## 2. Create Gemini API key
1. Visit https://aistudio.google.com/app/apikey.
2. Create an API key and copy it privately.
3. Do not put keys in source code, Discord messages, screenshots, or GitHub.

## 3. Local setup
Python 3.12 recommended.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env`, fill in `DISCORD_TOKEN` and `GEMINI_API_KEY`, then run:

```bash
python bot.py
```

The bot syncs global slash commands at startup. New commands can take a little time to appear; reload Discord if needed.

## 4. Railway deployment
1. Push this folder to a GitHub repository.
2. In Railway, create a project → **Deploy from GitHub Repo** and select it.
3. Add these Variables in the bot service:
   - `DISCORD_TOKEN` — Discord bot token
   - `GEMINI_API_KEY` — Google AI Studio key
   - `GEMINI_MODEL` — `gemini-2.5-flash` (or a model currently available to your API key)
   - `ENABLE_MEMBER_INTENT` — `true`
   - `ENABLE_MESSAGE_CONTENT` — `false` (recommended; slash commands work without it)
   - `OWNER_IDS` — your Discord user ID (optional)
4. Set the Start Command to `python bot.py` if Railway does not detect the included Procfile.
5. Deploy as a continuously running worker. No public domain or inbound port is required.
6. Check Deploy Logs for `DISHA is online` and `Synced ... global slash commands`.

### Persistent database warning
SQLite is stored in the service filesystem. Attach a Railway Volume and mount it at `/data`, then set `DB_PATH=/data/disha.sqlite3` to preserve data across redeploys/restarts. Without a volume, the database may be lost when Railway replaces the container.

## 5. Configure welcome messages
In your server:
1. Run `/setwelcome` and choose a text channel.
2. Optional: run `/setwelcomemessage` with a message such as:
   `Hey {mention}! Welcome to **{server}**! 🎀 Make yourself comfy!`
3. Run `/welcometest`.

Placeholders: `{mention}`, `{user}`, `{server}`.

## 6. Permissions & safety
- Admin/moderator slash commands are protected by Discord permission checks.
- `/timeout` is capped at 7 days and Discord role hierarchy still applies.
- AI is rate-limited per user and stores only the latest 10 chat turns per server/user pair.
- The bot never takes autonomous destructive moderation actions. “High autonomy” means proactive conversation and community participation; moderation stays command-based and permission-gated.
- `/poll` in this starter records button clicks only as acknowledgements; it does not yet calculate or display a public vote tally.
- XP is awarded for each server message event. If message content intent is disabled, XP still works with the default message event metadata in most Discord guild configurations; if not, enable the intent and the matching Developer Portal switch.
- This starter does not include music playback or YouTube upload notifications.

## Troubleshooting
- `Missing DISCORD_TOKEN` / `Missing GEMINI_API_KEY`: add the missing Railway variables and redeploy.
- Commands missing: check logs for sync errors, confirm `applications.commands` scope, and reload Discord.
- Welcome messages not firing: enable Server Members Intent in both code variables and Discord Developer Portal; check the bot can view/send in the selected channel.
- AI unavailable: check Gemini key, quota, and model access; inspect Railway logs.
- Moderation fails: ensure the bot role is above the target member's role and has the required permission.

## References
- Google Gen AI Python SDK: https://googleapis.github.io/python-genai/
- discord.py: https://discordpy.readthedocs.io/
- Railway Discord bot deployment guide: https://railway.com/guides/ai-discord-telegram-bot
