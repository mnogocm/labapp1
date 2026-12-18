"""Проверки заметок, изоляции и сценариев Telegram."""

import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from bot import KEYBOARD, answer
from main import poll
from storage import connect


class NotesTest(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)

    def send(self, command, user=1):
        return answer(command, user, self.db)

    def test_create_read_edit_delete(self):
        self.assertIn("№1 сохранена", self.send("/add Лекция | Тезисы"))
        self.assertEqual(self.send("/show 1"), "№1 — Лекция\n\nТезисы")
        self.assertIn("обновлена", self.send("/edit 1 План | Сдать работу"))
        self.assertIn("План", self.send("Список"))
        self.assertIn("удалена", self.send("/del 1"))
        self.assertIn("не найдена", self.send("/show 1"))

    def test_privacy(self):
        self.send("/add Личное | Текст")
        for cmd in ("/show 1", "/edit 1 Чужое | Нет", "/del 1"):
            self.assertIn("не найдена", self.send(cmd, user=2))
        self.assertIn("Совпадений нет", self.send("/find личное", user=2))
        self.assertIn("Личное", self.send("/show 1"))

    def test_search_case_insensitive(self):
        self.send("/add Математика | ТЕМА: Предел")
        self.assertIn("Математика", self.send("/find предел"))
        self.assertIn("Математика", self.send("/find МАТЕМАТИКА"))
        self.assertIn("Совпадений нет", self.send("/find %"))

    def test_pagination(self):
        for i in range(10):
            self.send(f"/add Запись {i} | Текст")
        self.assertIn("Страница 1/2", self.send("/list"))
        page2 = self.send("/list 2")
        self.assertIn("№1 — Запись 0", page2)
        self.assertNotIn("Запись 9", page2)
        self.assertIn("Такой страницы нет", self.send("/list 3"))

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "notes.sqlite3"
            with closing(connect(path)) as db:
                answer("/add А | Один", 1, db)
                answer("/add Я | Два", 1, db)
                answer("/sort title", 1, db)
            with closing(connect(path)) as db:
                response = answer("/list", 1, db)
                self.assertLess(response.index("№1"), response.index("№2"))
                self.assertIn("Список пуст", answer("/list", 2, db))

    def test_bad_input(self):
        for text in ("/add | abc", "/add abc", "/edit 1", "Новая заметка"):
            self.assertIn("Текст", self.send(text))
        for text in ("/del -1", "/show nope", "/list 0"):
            self.assertIn("номер", self.send(text))
        self.assertIn("2500", self.send("/add А | " + "x" * 2501))

    @patch("wiki.query")
    def test_wiki(self, query):
        query.side_effect = [
            {"search": [{"pageid": 123, "title": "Судоку"}]},
            {"pages": [{"pageid": 123, "ns": 0, "title": "Судоку"}]},
        ]
        self.assertIn("/clip 123", self.send("/wiki Судоку"))
        self.assertIn("сохранена", self.send("/clip 123"))
        self.assertIn("ru.wikipedia.org/?curid=123", self.send("/show 1"))

    @patch("wiki.urlopen", side_effect=TimeoutError)
    def test_timeout(self, _):
        self.assertIn("Попробуйте позже", self.send("/wiki Судоку"))
        self.assertIn("сохранена", self.send("/add После сбоя | Ок"))

    @patch("main.time.sleep")
    @patch("main.telegram")
    def test_poll_retries_delivery_without_duplicate(self, api, _):
        message = {"chat": {"type": "private", "id": 5},
                   "from": {"id": 5}, "text": "/add План | Готово"}
        api.side_effect = [[{"update_id": 41, "message": message}],
                           TimeoutError(), {}, KeyboardInterrupt()]
        with self.assertRaises(KeyboardInterrupt):
            poll("test", self.db)
        self.assertEqual(api.call_args_list[1], api.call_args_list[2])
        self.assertEqual(api.call_args_list[2].kwargs["reply_markup"]["keyboard"],
                         KEYBOARD)
        self.assertEqual(api.call_args.kwargs["offset"], 42)
        self.assertEqual(self.send("/list", user=5).count(" — План"), 1)


if __name__ == "__main__":
    unittest.main()
