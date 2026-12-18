"""Запуск Telegram-бота через Bot API и длинный опрос."""

import json
import os
import sqlite3
import time
from getpass import getpass
from http.client import HTTPException
from pathlib import Path
from urllib.request import Request, urlopen

from bot import KEYBOARD, answer


def telegram(token, method, **params):
    url = f"https://api.telegram.org/bot{token}/{method}"
    request = Request(url, data=json.dumps(params).encode(),
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=40) as response:
        payload = json.load(response)
    if not payload.get("ok"):
        raise OSError("Ошибка Telegram API")
    return payload["result"]


def open_db(path):
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS prefs "
               "(user_id INTEGER PRIMARY KEY, code TEXT NOT NULL)")
    return db


def poll(token, db):
    offset = 0
    while True:
        current_id = None
        try:
            updates = telegram(token, "getUpdates", offset=offset,
                               timeout=25, allowed_updates=["message"])
            for update in updates:
                current_id = update["update_id"]
                msg = update.get("message", {})
                # Бот предназначен для личных чатов.
                if msg.get("chat", {}).get("type") == "private":
                    user = msg["from"]["id"]
                    text = answer(msg.get("text", ""), user, db)
                    telegram(token, "sendMessage", chat_id=msg["chat"]["id"],
                             text=text, reply_markup={"keyboard": KEYBOARD,
                                                      "resize_keyboard": True})
                offset = current_id + 1
        except (OSError, HTTPException, ValueError) as error:
            status = getattr(error, "code", None)
            if status in (401, 404, 409):
                print("Проверьте токен и отсутствие второй копии бота.")
                return
            if status in (400, 403) and current_id is not None:
                offset = current_id + 1
            print("Ошибка связи с Telegram. Повтор через 5 секунд.")
            time.sleep(5)


def main():
    token = os.getenv("BOT_TOKEN") or getpass("Токен от @BotFather: ")
    token = token.strip()
    if not token:
        print("Для запуска нужен токен Telegram.")
        return
    try:
        db = open_db(Path(__file__).with_name("settings.sqlite3"))
        try:
            poll(token, db)
        finally:
            db.close()
    except sqlite3.Error:
        print("Не удалось открыть базу настроек. Проверьте права на папку.")
    except KeyboardInterrupt:
        print("Бот остановлен.")


if __name__ == "__main__":
    main()
