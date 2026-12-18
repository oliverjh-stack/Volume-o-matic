# The Whale's Volume-o-Matic 3000

A parody bot for Whale Heist Crew HQ. It looks like a pump-services bot, but
every order the Whale takes fails in a funny way.

It never trades, never takes payments, never asks for a wallet and never posts
real-looking buys, holders or market cap. Package "prices" are in fish, and
every menu warns people that anyone selling real boosts for SOL is a scammer.

## How it works

`/start` opens a menu with four buttons:

| Service | The joke |
|---|---|
| 📊 Volume Boost | The Whale's broken volume machine |
| 👥 Increase Holders | Seagulls, the Whale's mum, photocopies of the Whale |
| 📈 MC Boost | Bicycle pumps, crayons and sticky notes on the chart |
| 📣 Call Outs | Callers who call their mum, a parrot that shills the wrong coin |

Each service has three packages (Starter, Pro, Whale). Tapping one posts a
progress bar that climbs, then a random failure. There is a 2% chance of a
fake "IT WORKED?!" that turns out to be nothing. Each person can order once
every 30 seconds.

Shortcut commands: `/volume`, `/holders`, `/mc`, `/callouts`.

## 1. Create the bot (you do this in Telegram)

1. Message **@BotFather** and send `/newbot`.
2. Name it (e.g. `Volume-o-Matic 3000`) and pick a username ending in `bot`.
3. Copy the token it gives you. Keep it secret: don't post it in chat or commit it to GitHub.
4. Optional: `/setuserpic` for a Whale picture, `/setdescription` for the intro text.

## 2. Run it locally (to test)

```bash
pip install -r requirements.txt
export BOT_TOKEN="123456:your-token-here"   # Windows PowerShell: $env:BOT_TOKEN="..."
python bot.py
```

Then message your bot `/start` in Telegram.

## 3. Host it so it runs 24/7

Any always-on host that runs Python works. With Railway:

1. Put these files in a new private GitHub repo.
2. In Railway: New Project → Deploy from GitHub repo → pick the repo.
3. Variables → add `BOT_TOKEN` with your token.
4. It starts with `python bot.py` (from the `Procfile`).

The failed-order counter is saved in `crew_data.json`. On most hosts this file is wiped
on redeploy. To keep it, attach a volume (Railway: add a Volume mounted at
`/data`) and set `DATA_FILE=/data/crew_data.json`.

## 4. Add it to Crew HQ

Add the bot to the group like any member. It doesn't need admin rights. Commands
work with BotFather's default privacy mode on.

## Settings (optional environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `ORDER_COOLDOWN` | 30 | Seconds between orders per person |
| `STEP_DELAY` | 1.2 | Seconds between progress bar updates |
| `DATA_FILE` | crew_data.json | Where the failed-order counter is saved |

## Adding jokes

Everything lives in `SERVICES` near the top of `bot.py`. Each service has
`packages` (name and fish price), `steps` (progress messages) and `fails`
(endings). Add new lines in the same format and restart the bot.
