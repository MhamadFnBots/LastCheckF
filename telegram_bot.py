import os
import logging
import json
from pathlib import Path
import time
import aiohttp
import asyncio
import random
import threading
import requests
import telebot
import telebot.apihelper as tele_apihelper
from io import BytesIO
from telebot import types
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, InputMediaPhoto
from PIL import Image, ImageDraw, ImageFont
from epic_auth import EpicUser, EpicGenerator, EpicEndpoints
from user import RiftUser
from cosmetic import FortniteCosmetic
from commands import (
    command_start,
    command_help,
    command_set_game_path,
    command_login,
    command_bp,
    command_theme,
    command_style,
    command_badges,
    command_stats,
    command_givebadge,
    send_theme_message,
    send_style_menu,
    send_badges_message,
    handle_menu_callback,
    handle_bp_callback,
    available_themes,
    available_styles,
)

import epic_auth
import cosmetic
import commands
import utils
from shop_tracker import start_auto_updater

tele_apihelper.READ_TIMEOUT = 90
tele_apihelper.CONNECT_TIMEOUT = 30

def _load_env_file(env_path: Path) -> None:
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        os.environ.setdefault(key, val)


_load_env_file(Path(__file__).resolve().parent / ".env")
TELEGRAM_API_TOKEN = (os.environ.get("TELEGRAM_API_TOKEN") or "").strip()

if not TELEGRAM_API_TOKEN:
    raise RuntimeError("Missing TELEGRAM_API_TOKEN in .env or environment variables.")

telegram_bot = telebot.TeleBot(TELEGRAM_API_TOKEN)

telegram_bot.set_my_commands(
    [
        telebot.types.BotCommand("login", "Skincheck your Epic Games account"),
        telebot.types.BotCommand("bp", "Bypass login (exchange link)"),
        telebot.types.BotCommand("start", "Main menu & saved accounts"),
        telebot.types.BotCommand("help", "Command list"),
        telebot.types.BotCommand("setgamepath", "Fortnite install folder for .bat"),
        telebot.types.BotCommand("theme", "Change the background colors"),
        telebot.types.BotCommand("style", "Change the rarity borders"),
        telebot.types.BotCommand("badges", "View your badges"),
        telebot.types.BotCommand("stats", "View your usage stats"),
    ]
)

auth_code = None


@telegram_bot.message_handler(commands=["start"])
def handle_start(message):
    command_start(telegram_bot, message)


@telegram_bot.message_handler(commands=["help"])
def handle_help(message):
    command_help(telegram_bot, message)


@telegram_bot.message_handler(commands=["setgamepath", "setfortnitepath"])
def handle_set_game_path(message):
    command_set_game_path(telegram_bot, message)


@telegram_bot.message_handler(commands=["login"])
def handle_login(message):
    asyncio.run(command_login(telegram_bot, message))


@telegram_bot.message_handler(commands=["bp"])
def handle_bp(message):
    command_bp(telegram_bot, message)


@telegram_bot.message_handler(commands=["theme"])
def handle_theme(message):
    asyncio.run(command_theme(telegram_bot, message))


@telegram_bot.message_handler(commands=["style"])
def handle_style(message):
    asyncio.run(command_style(telegram_bot, message))


@telegram_bot.message_handler(commands=["badges"])
def handle_badges(message):
    asyncio.run(command_badges(telegram_bot, message))


@telegram_bot.message_handler(commands=["stats"])
def handle_stats(message):
    asyncio.run(command_stats(telegram_bot, message))


@telegram_bot.message_handler(commands=["givebadge"])
def handle_givebadge(message):
    command_givebadge(telegram_bot, message)


@telegram_bot.callback_query_handler(func=lambda c: c.data == "deldoc")
def handle_delete_play_message(call):
    try:
        telegram_bot.delete_message(call.message.chat.id, call.message.message_id)
    except Exception:
        pass
    try:
        telegram_bot.answer_callback_query(call.id)
    except Exception:
        pass


@telegram_bot.callback_query_handler(
    func=lambda c: c.data in ("sav", "home", "hlp", "gph")
    or (c.data and len(c.data) == 33 and c.data[0] in ("M", "Z", "Y"))
    or (c.data and len(c.data) == 34 and c.data[0] in ("X", "C", "F"))
    or (c.data and len(c.data) == 35 and c.data[0] == "z")
)
def handle_saved_accounts_menu(call):
    handle_menu_callback(telegram_bot, call)


@telegram_bot.callback_query_handler(
    func=lambda c: bool(c.data) and (c.data.startswith("bp_"))
)
def handle_bp_menu(call):
    handle_bp_callback(telegram_bot, call)


@telegram_bot.callback_query_handler(
    func=lambda call: call.data.startswith("tnav_") or call.data.startswith("tsel_")
)
def handle_theme_navigation(call):
    data = call.data
    user = RiftUser(call.from_user.id, call.from_user.username)
    user_data = user.load_data()

    if not user_data:
        telegram_bot.reply_to(
            call.message,
            "You haven't setup your user yet, please use /start before skinchecking!",
        )
        return

    if data.startswith("tnav_"):
        new_index = int(data.split("_")[1])
        telegram_bot.delete_message(call.message.chat.id, call.message.message_id)
        send_theme_message(telegram_bot, call.message.chat.id, new_index)

    elif data.startswith("tsel_"):
        selected_index = int(data.split("_")[1])
        selected = available_themes[selected_index]
        user_data["theme"] = selected["ID"]
        user.update_data()
        telegram_bot.send_message(
            call.message.chat.id, f"✅ Theme {selected['name']} selected."
        )


@telegram_bot.callback_query_handler(
    func=lambda call: call.data.startswith("snav_") or call.data.startswith("ssel_")
)
def handle_style_navigation(call):
    data = call.data
    user = RiftUser(call.from_user.id, call.from_user.username or "")
    user_data = user.load_data()

    if not user_data:
        telegram_bot.answer_callback_query(call.id, "Use /start first.", show_alert=True)
        return

    if data.startswith("snav_"):
        new_index = int(data.split("_")[1])
        try:
            telegram_bot.delete_message(call.message.chat.id, call.message.message_id)
        except Exception:
            pass
        send_style_menu(telegram_bot, call.message.chat.id, new_index)

    elif data.startswith("ssel_"):
        selected_index = int(data.split("_")[1])
        selected = available_styles[selected_index]
        user_data["style"] = selected_index
        user.update_data()
        telegram_bot.answer_callback_query(
            call.id, f"✅ Style set to {selected['name']}!"
        )
        telegram_bot.edit_message_caption(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            caption=f"✅ You have selected <b>{selected['name']}</b>.\nIt will be used on your next /login.",
            parse_mode="HTML",
            reply_markup=None,
        )


@telegram_bot.callback_query_handler(func=lambda call: call.data.startswith("badge_"))
def handle_badge_navigation(call):
    data = call.data
    tg_user = RiftUser(call.from_user.id, call.from_user.username or "")
    user_data = tg_user.load_data()

    if not user_data:
        telegram_bot.reply_to(
            call.message,
            "You haven't setup your user yet, please use /start before skinchecking!",
        )
        return

    new_index = int(data.split("_")[1])
    try:
        telegram_bot.delete_message(call.message.chat.id, call.message.message_id)
    except Exception:
        pass
    send_badges_message(telegram_bot, call.message.chat.id, new_index, user_data)

@telegram_bot.callback_query_handler(func=lambda call: call.data.startswith("toggle_badge_"))
def handle_badge_toggle(call):
    data = call.data
    tg_user = RiftUser(call.from_user.id, call.from_user.username or "")
    user_data = tg_user.load_data()

    if not user_data:
        telegram_bot.answer_callback_query(call.id, "Use /start first.", show_alert=True)
        return

    badge_index = int(data.split("_")[-1])
    unlocked_badges = [
        Path(str(b)).name
        for b in (user_data.get("badges") or [])
        if str(b).strip()
    ]
    
    if badge_index < 0 or badge_index >= len(unlocked_badges):
        telegram_bot.answer_callback_query(call.id, "Badge not found.", show_alert=True)
        return
        
    badge_file = unlocked_badges[badge_index]
    active_badges = user_data.get("active_badges")
    if active_badges is None:
        active_badges = list(unlocked_badges)
        
    if badge_file in active_badges:
        active_badges.remove(badge_file)
        status = "Hidden"
    else:
        active_badges.append(badge_file)
        status = "Shown"
        
    user_data["active_badges"] = active_badges
    tg_user.user_data = user_data
    tg_user.update_data()
    
    telegram_bot.answer_callback_query(call.id, f"Badge {status} on image!")
    try:
        telegram_bot.delete_message(call.message.chat.id, call.message.message_id)
    except Exception:
        pass
    send_badges_message(telegram_bot, call.message.chat.id, badge_index, user_data)

start_auto_updater()
print("bot starting...")
if __name__ == "__main__":
    while True:
        try:
            telegram_bot.infinity_polling(
                timeout=50,
                long_polling_timeout=50,
                skip_pending=True,
            )
        except KeyboardInterrupt:
            raise
        except (requests.exceptions.ReadTimeout, requests.exceptions.ConnectionError) as exc:
            print(f"Telegram API network timeout, retrying in 3s: {exc!r}")
            time.sleep(3)
        except Exception as exc:
            logging.exception("Unexpected polling exception, retrying in 3s: %r", exc)
            time.sleep(3)