"""Helpers for the Volume-o-Matic 3000: counter storage, cooldowns and menus."""

import json
import logging
import os
import time
from pathlib import Path

from jokes import DISCLAIMER, SERVICES
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

log = logging.getLogger("volume-o-matic")

DATA_FILE = Path(os.environ.get("DATA_FILE", "crew_data.json"))
ORDER_COOLDOWN = int(os.environ.get("ORDER_COOLDOWN", "30"))  # seconds per user

# ---------------------------------------------------------------- storage


class Store:
    """Tiny JSON store: failed orders per chat and per service."""

    def __init__(self, path: Path):
        self.path = path
        self.data = {"chats": {}}
        if path.exists():
            try:
                self.data = json.loads(path.read_text())
            except (OSError, json.JSONDecodeError):
                log.warning("Couldn't read %s, starting fresh", path)

    def add_fail(self, chat_id: int, service: str) -> int:
        chat = self.data["chats"].setdefault(str(chat_id), {})
        chat[service] = chat.get(service, 0) + 1
        try:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, indent=2))
            tmp.replace(self.path)
        except OSError as exc:
            log.warning("Couldn't save %s: %s", self.path, exc)
        return sum(chat.values())


store = Store(DATA_FILE)
_last_order: dict = {}  # (chat_id, user_id) -> timestamp


def cooldown_left(chat_id: int, user_id: int) -> int:
    """Return seconds still to wait, or 0 and start a new cooldown."""
    key = (chat_id, user_id)
    now = time.monotonic()
    wait = ORDER_COOLDOWN - (now - _last_order.get(key, -1e9))
    if wait > 0:
        return int(wait) + 1
    _last_order[key] = now
    return 0


def progress_bar(pct: int) -> str:
    filled = pct // 10
    return "▰" * filled + "▱" * (10 - filled) + f" {pct}%"


# ---------------------------------------------------------------- menus


def main_menu() -> tuple[str, InlineKeyboardMarkup]:
    text = (
        "🐋 <b>Boost Your Token</b>\n\n"
        "Choose an option below to get started. "
        "We charge a 0.1 Sol fee on every purchase. Everything else is used on your token.\n\n"
        f"{DISCLAIMER}"
    )
    keys = list(SERVICES)
    rows = [
        [InlineKeyboardButton(SERVICES[k]["label"], callback_data=f"svc:{k}") for k in keys[i:i + 2]]
        for i in range(0, len(keys), 2)
    ]
    return text, InlineKeyboardMarkup(rows)


def service_menu(key: str) -> tuple[str, InlineKeyboardMarkup]:
    svc = SERVICES[key]
    # Text shows only the package names (e.g. "Starter - $3k") without Sol prices
    lines = [name for name, price in svc["packages"]]
    text = (
        f"<b>{svc['label']}</b>\n{svc['pitch']}\n\n"
        "Pick a package. Prices are in Sol.\n\n"
        + "\n".join(lines)
        + f"\n\n{DISCLAIMER}"
    )
    # Buttons show short name + Sol amount (e.g. "Starter 1 Sol")
    rows = [
        [InlineKeyboardButton(f"{name.split(' - ')[0]} {price}", callback_data=f"run:{key}:{i}")]
        for i, (name, price) in enumerate(svc["packages"])
    ]
    rows.append([InlineKeyboardButton("⬅️ Back", callback_data="menu")])
    return text, InlineKeyboardMarkup(rows)
