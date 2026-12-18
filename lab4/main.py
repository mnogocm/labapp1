"""Запуск Telegram-бота. Зависимости входят в стандартную библиотеку."""

import json
import os
import sqlite3
import time
from contextlib import closing
from getpass import getpass
from http.client import HTTPException
from pathlib import Path
from urllib.request import Request, urlopen

from bot import KEYBOARD, answer
from storage import connect


def telegram(token, method, **params):
    req = Request(
        f"https://api.telegram.org/bot{token}/{method}",
        data=json.dumps(params).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=40) as response:
        payload = json.load(response)
    if not payload.get("ok"):
        raise OSError("Telegram вернул ошибку.")
    return payload["result"]


def poll(token, db):
    offset = 0
    while True:
        try:
            updates = telegram(token, "getUpdates", offset=offset,
                               timeout=25, allowed_updates=["message"])
        except (OSError, HTTPException, ValueError) as error:
            if getattr(error, "code", None) in (401, 404, 409):
                print("Проверьте токен, webhook и запущенные копии бота.")
                return
            print("Telegram временно недоступен. Повтор через 5 секунд.")
            time.sleep(5)
            continue

        for update in updates:
            message = update.get("message", {})
            chat = message.get("chat", {})
            user = message.get("from", {}).get("id")
            if chat.get("type") == "private" and user is not None:
                text = answer(message.get("text", ""), user, db)
                # При сбое отправки повторяем ответ, не выполняя команду заново.
                while True:
                    try:
                        telegram(token, "sendMessage", chat_id=chat["id"],
                                 text=text, reply_markup={"keyboard": KEYBOARD,
                                                          "resize_keyboard": True})
                        break
                    except (OSError, HTTPException, ValueError) as error:
                        code = getattr(error, "code", None)
                        if code in (400, 403):
                            break
                        if code in (401, 404, 409):
                            print("Telegram отклонил токен или подключение.")
                            return
                        print("Ответ не доставлен. Повтор через 5 секунд.")
                        time.sleep(5)
            offset = update["update_id"] + 1


def main():
    try:
        token = (os.getenv("BOT_TOKEN") or getpass("Токен от @BotFather: ")).strip()
        if not token:
            print("Нужен токен Telegram.")
            return
        with closing(connect(Path(__file__).with_name("notes.sqlite3"))) as db:
            print("Бот запущен. Для остановки нажмите Ctrl+C.")
            poll(token, db)
    except (EOFError, KeyboardInterrupt):
        print("Бот остановлен.")
    except sqlite3.Error:
        print("Не удалось открыть базу заметок. Проверьте права на папку.")


if __name__ == "__main__":
    main()
