"""Хранение заметок и настроек личного чата в SQLite."""

import sqlite3

PAGE_SIZE = 8


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.create_function("fold", 1, str.casefold)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner INTEGER NOT NULL,
            title TEXT NOT NULL,
            body TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS notes_owner ON notes(owner, id);
        CREATE TABLE IF NOT EXISTS settings (
            owner INTEGER PRIMARY KEY,
            ordering TEXT NOT NULL
        );
    """)
    return db


def add(db, owner, title, body):
    with db:
        cursor = db.execute(
            "INSERT INTO notes(owner, title, body) VALUES (?, ?, ?)",
            (owner, title, body),
        )
        return cursor.lastrowid


def get(db, owner, ident):
    return db.execute(
        "SELECT title, body FROM notes WHERE owner = ? AND id = ?",
        (owner, ident),
    ).fetchone()


def edit(db, owner, ident, title, body):
    with db:
        cursor = db.execute(
            "UPDATE notes SET title = ?, body = ? WHERE owner = ? AND id = ?",
            (title, body, owner, ident),
        )
        return bool(cursor.rowcount)


def delete(db, owner, ident):
    with db:
        cursor = db.execute(
            "DELETE FROM notes WHERE owner = ? AND id = ?", (owner, ident)
        )
        return bool(cursor.rowcount)


def set_order(db, owner, order):
    with db:
        db.execute(
            "INSERT INTO settings VALUES (?, ?) ON CONFLICT(owner) "
            "DO UPDATE SET ordering = excluded.ordering",
            (owner, order),
        )


def listing(db, owner, term, page):
    setting = db.execute(
        "SELECT ordering FROM settings WHERE owner = ?", (owner,)
    ).fetchone()
    order = ("fold(title), id" if setting and setting[0] == "title"
             else "id DESC")
    # Ищем буквальную подстроку без специальных символов LIKE.
    where = ("WHERE owner = ? AND (instr(fold(title), ?) > 0 "
             "OR instr(fold(body), ?) > 0)")
    params = (owner, term.casefold(), term.casefold())
    count = db.execute("SELECT COUNT(*) FROM notes " + where, params).fetchone()[0]
    rows = db.execute(
        f"SELECT id, title FROM notes {where} ORDER BY {order} LIMIT ? OFFSET ?",
        (*params, PAGE_SIZE, (page - 1) * PAGE_SIZE),
    ).fetchall()
    return rows, (count + PAGE_SIZE - 1) // PAGE_SIZE
