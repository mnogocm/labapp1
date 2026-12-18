"""Команды, клавиатура и обработка ошибок."""

import re
import sqlite3
from http.client import HTTPException

import storage
import wiki

KEYBOARD = [["Список", "Новая заметка"], ["Помощь"]]
ADD = "Отправьте: /add Название | Текст"
HELP = """Личные заметки
/add Название | Текст — создать.
/list [страница] — список.
/show 1 — открыть запись №1.
/edit 1 Название | Текст — изменить.
/del 1 — удалить.
/find слово — поиск по заголовкам и тексту.
/sort new или /sort title — порядок списка.
/wiki запрос — поиск статей. /clip 123 — сохранить ссылку из выдачи."""


class InputError(Exception):
    """Пользователь получил подсказку вместо аварийного завершения."""


def identifier(value):
    if not re.fullmatch(r"[1-9][0-9]{0,17}", value):
        raise InputError("Нужен положительный номер, например /show 1.")
    return int(value)


def contents(value):
    title, separator, body = value.partition("|")
    title = " ".join(title.split())
    body = body.strip()
    if not separator or not title or not body:
        raise InputError(ADD)
    if len(title) > 60 or len(body) > 2500:
        raise InputError("Заголовок — до 60 символов, текст — до 2500.")
    return title, body


def index(db, owner, term="", page=1):
    rows, pages = storage.listing(db, owner, term, page)
    if not pages:
        return "Совпадений нет." if term else "Список пуст. " + ADD
    if not rows:
        return f"Такой страницы нет. Доступно: {pages}."
    lines = [f"Страница {page}/{pages}"]
    lines += [f"№{row['id']} — {row['title']}" for row in rows]
    lines.append("Открыть запись: /show номер")
    if pages > page:
        lines.append("Уточните запрос для других совпадений." if term
                     else f"Следующая страница: /list {page + 1}")
    return "\n".join(lines)


def reply(text, owner, db):
    key, *rest = text.strip().split(maxsplit=1)
    args = rest[0] if rest else ""
    command = key.split("@", 1)[0].lower()
    if command in ("/start", "/help") or text == "Помощь":
        return HELP
    if text == "Новая заметка":
        return ADD
    if command == "/add":
        ident = storage.add(db, owner, *contents(args))
        return f"Заметка №{ident} сохранена. Открыть: /show {ident}"
    if command == "/list" or text == "Список":
        return index(db, owner, page=identifier(args) if args else 1)
    if command == "/find":
        if not args or len(args) > 100:
            raise InputError("Введите запрос до 100 символов: /find лекция.")
        return index(db, owner, term=args)
    if command == "/sort":
        if args not in ("new", "title"):
            raise InputError("Выберите /sort new или /sort title.")
        storage.set_order(db, owner, args)
        label = "сначала новые" if args == "new" else "по заголовку"
        return f"Сортировка сохранена: {label}."
    if command in ("/show", "/edit", "/del"):
        number, *tail = args.split(maxsplit=1) if args else [""]
        ident = identifier(number)
        if command == "/show" and not tail:
            row = storage.get(db, owner, ident)
            if row:
                return f"№{ident} — {row['title']}\n\n{row['body']}"
        elif command == "/del" and not tail:
            if storage.delete(db, owner, ident):
                return f"Заметка №{ident} удалена."
        elif command == "/edit":
            if not tail:
                raise InputError("Формат: /edit 1 Название | Текст")
            if storage.edit(db, owner, ident, *contents(tail[0])):
                return f"Заметка №{ident} обновлена."
        else:
            raise InputError(f"Формат: {command} 1")
        return f"Заметка №{ident} не найдена."
    if command == "/wiki":
        if not args or len(args) > 100:
            raise InputError("Введите тему до 100 символов: /wiki Судоку.")
        hits = wiki.search(args)
        return ("Статьи Википедии\n" + "\n".join(
            f"{title}\n{wiki.ARTICLE}{ident} · сохранить: /clip {ident}"
            for ident, title in hits
        )) if hits else "Статьи не найдены."
    if command == "/clip":
        article = wiki.article(identifier(args))
        if article is None:
            return "Статья не найдена."
        title, link = article
        ident = storage.add(db, owner, title[:60], link)
        return f"Заметка №{ident} сохранена. Открыть: /show {ident}"
    return "Выберите команду. " + ADD


def answer(text, owner, db):
    if not text or not text.strip():
        return HELP
    try:
        return reply(text.strip(), owner, db)
    except InputError as error:
        return str(error)
    except sqlite3.Error:
        return "База заметок сейчас недоступна. Попробуйте позже."
    except (OSError, HTTPException, KeyError, ValueError, TypeError, IndexError):
        return "Не удалось получить данные Википедии. Попробуйте позже."
