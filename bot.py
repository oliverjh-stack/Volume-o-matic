"""
The Whale's Volume-o-Matic 3000 - a parody Telegram bot for Whale Heist Crew HQ.

It looks like a pump-services bot (Volume Boost, Increase Holders, MC Boost,
Call Outs) but it is a joke. It never trades, never takes payments, never asks
for a wallet and never posts real-looking buys, holders or market cap. Every
order ends with the Whale failing in a funny way. Package "prices" are in fish.
"""

import asyncio
import html
import logging
import os
import random

from core import cooldown_left, main_menu, progress_bar, service_menu, store
from jokes import JACKPOT, SERVICES
from telegram import BotCommand, Update
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("volume-o-matic")

STEP_DELAY = float(os.environ.get("STEP_DELAY", "1.2"))  # seconds between progress edits

# ---------------------------------------------------------------- handlers


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text, markup = main_menu()
    await update.effective_message.reply_html(text, reply_markup=markup)


def service_command(key: str):
    async def handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        text, markup = service_menu(key)
        await update.effective_message.reply_html(text, reply_markup=markup)
    return handler


async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    data = query.data or ""

    if data == "menu" or data.startswith("svc:"):
        await query.answer()
        key = data.split(":", 1)[1] if data.startswith("svc:") else None
        if key is not None and key not in SERVICES:
            return
        text, markup = service_menu(key) if key else main_menu()
        try:
            await query.edit_message_text(text, parse_mode="HTML", reply_markup=markup)
        except TelegramError as exc:  # e.g. "message is not modified"
            log.info("Menu edit skipped: %s", exc)
        return

    if data.startswith("run:"):
        try:
            _, key, idx = data.split(":")
            package = SERVICES[key]["packages"][int(idx)]
        except (ValueError, KeyError, IndexError):
            await query.answer()
            return
        chat = update.effective_chat
        wait = cooldown_left(chat.id, query.from_user.id)
        if wait:
            await query.answer(f"The Whale is still recovering. Try again in {wait}s.")
            return
        await query.answer("Order placed. The Whale is on it. Sort of.")
        await run_order(context, chat.id, query.from_user, key, package)
        return

    await query.answer()


async def run_order(context, chat_id: int, user, key: str, package: tuple) -> None:
    svc = SERVICES[key]
    name = html.escape(user.first_name or user.username or "A crew member")
    header = (
        f"🐋 <b>{name}</b> ordered <b>{svc['label']}</b> "
        f"({package[0]} package, paid in {package[1]})\n\n"
    )
    steps = random.sample(svc["steps"], 3)
    percents = sorted(random.sample(range(12, 96), 2))

    sent = await context.bot.send_message(
        chat_id, header + f"{steps[0]}\n{progress_bar(0)}", parse_mode="HTML"
    )
    for step, pct in zip(steps[1:], percents):
        await asyncio.sleep(STEP_DELAY)
        try:
            await sent.edit_text(header + f"{step}\n{progress_bar(pct)}", parse_mode="HTML")
        except TelegramError as exc:  # message deleted, rate limited, etc.
            log.info("Edit skipped: %s", exc)

    await asyncio.sleep(STEP_DELAY)
    total = store.add_fail(chat_id, key)
    ending = JACKPOT if random.random() < 0.02 else random.choice(svc["fails"])
    final = header + f"{ending}\n\n<i>Failed Whale orders in this chat: {total:,}</i>"
    try:
        await sent.edit_text(final, parse_mode="HTML")
    except TelegramError:
        await context.bot.send_message(chat_id, final, parse_mode="HTML")


# ---------------------------------------------------------------- app


async def post_init(app: Application) -> None:
    await app.bot.set_my_commands(
        [
            BotCommand("start", "Open the Whale's services menu"),
            BotCommand("volume", "Volume Boost"),
            BotCommand("holders", "Increase Holders"),
            BotCommand("mc", "MC Boost"),
            BotCommand("callouts", "Call Outs"),
        ]
    )


def build_app(token: str) -> Application:
    app = Application.builder().token(token).post_init(post_init).build()
    app.add_handler(CommandHandler(["start", "help", "menu"], start))
    app.add_handler(CommandHandler("volume", service_command("volume")))
    app.add_handler(CommandHandler("holders", service_command("holders")))
    app.add_handler(CommandHandler("mc", service_command("mc")))
    app.add_handler(CommandHandler("callouts", service_command("callouts")))
    app.add_handler(CallbackQueryHandler(on_button, block=False))
    return app


def main() -> None:
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise SystemExit("Set the BOT_TOKEN environment variable (from @BotFather).")
    build_app(token).run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
