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
from telegram import BotCommand, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("volume-o-matic")

STEP_DELAY = float(os.environ.get("STEP_DELAY", "1.2"))  # seconds between progress edits


def parse_sol(price_str: str) -> float:
    """Extract the numeric Sol amount from strings like '1 Sol' or '1.5 Sol'."""
    try:
        return float(price_str.split()[0])
    except (ValueError, IndexError):
        return 0.0


def cart_total(cart: list) -> float:
    return sum(item["sol"] for item in cart)


# ---------------------------------------------------------------- handlers


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.pop("cart", None)
    context.user_data.pop("awaiting_ca", None)
    context.user_data.pop("current_service", None)
    text, markup = main_menu()
    await update.effective_message.reply_html(text, reply_markup=markup)


def service_command(key: str):
    async def handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        # Keep existing cart if user is mid-flow; only clear on fresh /start
        context.user_data.pop("awaiting_ca", None)
        context.user_data["current_service"] = key
        text, markup = service_menu(key)
        await update.effective_message.reply_html(text, reply_markup=markup)
    return handler


async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    data = query.data or ""
    await query.answer()

    if data == "menu" or data.startswith("svc:"):
        # Do NOT clear the cart when navigating menus during multi-select
        context.user_data.pop("awaiting_ca", None)
        key = data.split(":", 1)[1] if data.startswith("svc:") else None
        if key is not None and key not in SERVICES:
            return
        if key:
            context.user_data["current_service"] = key
        text, markup = service_menu(key) if key else main_menu()
        try:
            await query.edit_message_text(text, parse_mode="HTML", reply_markup=markup)
        except TelegramError as exc:
            log.info("Menu edit skipped: %s", exc)
        return

    if data.startswith("run:"):
        try:
            _, key, idx = data.split(":")
            package = SERVICES[key]["packages"][int(idx)]
        except (ValueError, KeyError, IndexError):
            return

        # Add to cart (can mix any of the 4 services)
        cart = context.user_data.setdefault("cart", [])
        sol = parse_sol(package[1])
        service_label = SERVICES[key]["label"]
        cart.append({
            "service": key,
            "service_label": service_label,
            "name": package[0],
            "price_str": package[1],
            "sol": sol,
        })
        context.user_data["current_service"] = key

        total = cart_total(cart)
        items = "\n".join(
            f"• {item['service_label']}: {item['name']} ({item['price_str']})" for item in cart
        )
        text = (
            f"Added <b>{package[0]}</b> ({service_label})\n\n"
            f"Current selection:\n{items}\n\n"
            f"<b>Running total: {total:.1f} Sol</b>\n\n"
            "Would you like to add another package?"
        )
        markup = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("Yes", callback_data="addmore"),
                InlineKeyboardButton("No", callback_data="askca"),
            ]
        ])
        try:
            await query.edit_message_text(text, parse_mode="HTML", reply_markup=markup)
        except TelegramError as exc:
            log.info("Edit skipped: %s", exc)
        return

    if data == "addmore":
        # Return to the main menu so they can pick any of the 4 services
        text, markup = main_menu()
        try:
            await query.edit_message_text(text, parse_mode="HTML", reply_markup=markup)
        except TelegramError as exc:
            log.info("Menu edit skipped: %s", exc)
        return

    if data == "askca":
        context.user_data["awaiting_ca"] = True
        text = "Please send the token contract address (CA)."
        try:
            await query.edit_message_text(text, parse_mode="HTML")
        except TelegramError as exc:
            log.info("Edit skipped: %s", exc)
        return


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.user_data.get("awaiting_ca"):
        return

    context.user_data["awaiting_ca"] = False
    ca = update.effective_message.text.strip()
    cart = context.user_data.get("cart", [])
    if not cart:
        await update.effective_message.reply_text("No packages selected. Use /start to begin.")
        return

    total = cart_total(cart)
    items = "\n".join(
        f"• {item['service_label']}: {item['name']} ({item['price_str']})" for item in cart
    )

    # Joke token found — ends here
    await update.effective_message.reply_html(
        f"Token found\n\n"
        f"<code>{html.escape(ca[:16])}...</code>\n\n"
        f"Order summary:\n{items}\n\n"
        f"<b>Fake Total: {total:.1f} Sol</b>\n\n"
        "Preparing the machine..."
    )

    await asyncio.sleep(4)

    await update.effective_message.reply_text("You have 1 hour to make the payment to the below wallet or the transaction will be cancelled \n\n"
                                              f"<code>4xYp2uzdkvdtuDggzekLCrYhJicHPbpiabsmUGYAJeNs</code>"
                                             )

    
    # Clear cart — flow ends after this message
    context.user_data.pop("cart", None)
    context.user_data.pop("current_service", None)


async def run_order(context, chat_id: int, user, key: str, package: tuple, total: float = 0, items: str = "") -> None:
    svc = SERVICES[key]
    name = html.escape(user.first_name or user.username or "You have")
    header = (
        f"🐋 <b>{name}</b> ordered a mix of services\n"
        f"{items}\n"
        f"Fictional total: {total:.1f} Sol\n\n"
        if items else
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
        except TelegramError as exc:
            log.info("Edit skipped: %s", exc)

    await asyncio.sleep(STEP_DELAY)
    total_fails = store.add_fail(chat_id, key)
    ending = JACKPOT if random.random() < 0.02 else random.choice(svc["fails"])
    final = header + f"{ending}\n\n<i>Failed Whale orders in this chat: {total_fails:,}</i>"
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
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    return app


def main() -> None:
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise SystemExit("Set the BOT_TOKEN environment variable (from @BotFather).")
    build_app(token).run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
