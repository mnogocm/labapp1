"""Обработка текстовых сообщений и сохранение личной настройки."""

import re
import sqlite3
from decimal import Decimal, ROUND_HALF_UP

from rates import RateError, today_rates

KEYBOARD = [["USD", "EUR", "CNY"], ["Моя валюта", "Все курсы"], ["Помощь"]]
HELP = (
    "Курсы Банка России на сегодня\n"
    "USD или /rate USD — курс одной валюты.\n"
    "100 USD — сумма в рублях.\n"
    "2500 RUB CNY — обмен между валютами.\n"
    "/fav EUR — сохранить валюту.\n"
    "/rate — показать сохранённую валюту.\n"
    "/all — все курсы за одну единицу."
)


def number(value):
    return format(value.normalize(), "f").replace(".", ",")


def reply(text, user, db, fetch=today_rates):
    """Один и тот же обработчик используется в Telegram и в тестах."""
    words = text.upper().split()
    if not words:
        return HELP
    cmd = words[0].split("@")[0]
    if cmd in ("/START", "/HELP", "ПОМОЩЬ"):
        return HELP
    if cmd == "/ALL" or words == ["ВСЕ", "КУРСЫ"]:
        action, codes = "all", []
    elif words == ["МОЯ", "ВАЛЮТА"] or (cmd == "/RATE" and len(words) == 1):
        row = db.execute("SELECT code FROM prefs WHERE user_id = ?",
                         (user,)).fetchone()
        if not row:
            return "Сначала выберите валюту, например /fav EUR."
        action, codes = "rate", [row[0]]
    elif cmd in ("/RATE", "/FAV") and len(words) == 2:
        action = "save" if cmd == "/FAV" else "rate"
        codes = words[1:]
    elif len(words) == 1:
        action, codes = "rate", words
    elif len(words) in (2, 3) and re.fullmatch(r"[0-9]{1,12}([.,][0-9]{1,6})?",
                                              words[0]):
        amount = Decimal(words[0].replace(",", "."))
        if amount <= 0:
            return "Сумма должна быть больше нуля."
        action = "convert"
        codes = [words[1], words[2] if len(words) == 3 else "RUB"]
    else:
        return "Введите код или сумму, например USD или 100 USD RUB. /help"
    if any(not re.fullmatch("[A-Z]{3}", code) for code in codes):
        return "Нужен трёхбуквенный код валюты, например USD. /help"
    since, rates = fetch()
    for code in codes:
        if code not in rates:
            return f"Валюта {code} отсутствует в таблице ЦБ. Список: /all"
    if action == "save":
        with db:
            db.execute("INSERT OR REPLACE INTO prefs VALUES (?, ?)",
                       (user, codes[0]))
        return f"Сохранено: {codes[0]}. Нажмите «Моя валюта»."
    if action == "convert":
        source, target = codes
        total = amount * rates[source] / rates[target]
        rounded = total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        result = f"{number(amount)} {source} = {rounded:.2f} {target}"
        result = result.replace(".", ",")
    else:
        if action == "all":
            codes = sorted(set(rates) - {"RUB"})
        result = "\n".join(f"1 {c} = {number(rates[c])} ₽" for c in codes)
    return f"{result}\nБанк России · действует с {since:%d.%m.%Y}"


def answer(text, user, db, fetch=today_rates):
    try:
        return reply(text, user, db, fetch)
    except RateError:
        return "Не удалось получить курсы ЦБ. Повторите запрос позже."
    except sqlite3.Error:
        return "Настройки сейчас недоступны. Повторите запрос позже."
