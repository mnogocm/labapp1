"""Проверки регулярного выражения, календаря и консольных сценариев."""

import io
import runpy
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import main
from utc_time import Occurrence, find_utc, is_utc


class UtcValidationTest(unittest.TestCase):
    def assert_valid_set(self, accepted, values):
        for value in values:
            with self.subTest(value=value):
                self.assertEqual(is_utc(value), accepted)

    def test_clock_endpoints(self):
        self.assert_valid_set(True, ["00:00:00Z", "23:59:59Z", "09:59:00Z"])

    def test_operating_range(self):
        self.assert_valid_set(False, [
            "24:00:00Z", "99:11:22Z", "15:60:00Z", "15:00:61Z",
            "14:25:60Z", "23:58:60Z",
        ])

    def test_utc_suffixes(self):
        self.assert_valid_set(True, [
            "14:25:30Z", "14:25:30z", "14:25:30+00:00",
            "14:25:30 UTC", "14:25:30\tutc",
        ])

    def test_unknown_or_nonzero_zone(self):
        self.assert_valid_set(False, [
            "14:25:30", "14:25:30+03:00", "14:25:30-01:30",
            "14:25:30-00:00", "14:25:30+0000", "14:25:30 GMT",
            "14:25:30 UTC+03:00", "UTC+00:00", "14:25:30\nUTC",
        ])

    def test_fraction(self):
        self.assert_valid_set(True, [
            "14:25:30.0Z", "14:25:30.123456789Z", "14:25:30.001 UTC",
        ])
        self.assert_valid_set(False, [
            "14:25:30.Z", "14:25:30,4Z", "14:25:30Z.4",
        ])

    def test_strict_shape(self):
        self.assert_valid_set(False, [
            "", " 14:25:30Z", "14:25:30Z\n", "5:25:30Z", "14:25Z",
            "142530Z", "текст 14:25:30Z", "14:2٥:30Z", "１２:２５:３０Z",
        ])

    def test_calendar(self):
        self.assert_valid_set(True, [
            "0001-01-01T00:00:00Z", "2000-02-29T14:25:30Z",
            "2024-02-29t14:25:30.1z", "9999-12-31T14:25:30+00:00",
        ])
        self.assert_valid_set(False, [
            "0000-01-01T14:25:30Z", "1900-02-29T14:25:30Z",
            "2026-02-29T14:25:30Z", "2024-13-01T14:25:30Z",
            "2024-04-31T14:25:30Z", "2024-01-00T14:25:30Z",
            "2024-02-29 14:25:30Z",
        ])

    def test_leap_second(self):
        self.assert_valid_set(True, [
            "23:59:60Z", "1972-06-30T23:59:60Z",
            "2016-12-31T23:59:60.5+00:00",
        ])
        self.assert_valid_set(False, [
            "23:59:61Z", "2016-12-30T23:59:60Z", "2026-12-31T23:59:60Z",
        ])


class UtcSearchTest(unittest.TestCase):
    def test_tracks_line_and_column(self):
        text = " 00:00:00Z\r\n\r\nт:12:00:00 UTC, 14:00:00+00:00"
        self.assertEqual(find_utc(text), [
            Occurrence("00:00:00Z", 1, 2),
            Occurrence("12:00:00 UTC", 3, 3),
            Occurrence("14:00:00+00:00", 3, 17),
        ])

    def test_keeps_whole_timestamp(self):
        value = "2024-02-29T14:25:30.501Z"
        self.assertEqual(find_utc(f"({value})"), [Occurrence(value, 1, 2)])

    def test_does_not_find_fragments(self):
        text = (
            "x14:25:30Z 14:25:30Zч 114:25:30Z "
            "-14:25:30Z 2.14:25:30Z 11:14:25:30Z 14:25:30Z:8 "
            "14:25:30+00:001 14:25:30Z.1 14:25:30 UTC+03:00 "
            "2026-02-29T14:25:30Z 2024-99-03T14:25:30Z "
            "2025-12-31T23:59:60Z"
        )
        self.assertEqual(find_utc(text), [])

    def test_repeated_values_are_kept(self):
        self.assertEqual(find_utc("12:00:00Z\n12:00:00Z"), [
            Occurrence("12:00:00Z", 1, 1), Occurrence("12:00:00Z", 2, 1),
        ])

    def test_empty_text(self):
        self.assertEqual(find_utc(""), [])


class ConsoleTest(unittest.TestCase):
    def output(self, *answers):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            with patch("builtins.input", side_effect=answers):
                main.main()
        return buffer.getvalue()

    def test_manual_input_and_corrections(self):
        result = self.output("7", "1", " 12:00:00Z ", "1", "24:00:00Z", "0")
        for expected in ("Введите 1, 2 или 0.", "Корректная запись",
                         "Некорректная запись", "Работа завершена."):
            self.assertIn(expected, result)

    def test_example_file(self):
        result = self.output("2", "", "0")
        self.assertIn("Найдено записей: 5", result)
        self.assertIn("3:22  2016-12-31T23:59:60Z", result)
        self.assertNotIn("24:00:00Z", result)

    def test_file_bom_and_quoted_path(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "файл журнала.txt"
            path.write_text("Время: 10:11:12Z\n", encoding="utf-8-sig")
            self.assertIn("1:8  10:11:12Z", self.output("2", f'"{path}"', "0"))

    def test_file_without_match(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "empty.txt"
            path.write_text("Время неизвестно.", encoding="utf-8")
            self.assertIn("не найдены", self.output("2", str(path), "0"))

    def test_read_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            invalid = Path(folder) / "wrong-encoding.txt"
            invalid.write_bytes(b"\xff")
            missing = Path(folder) / "no-such-file.txt"
            result = self.output("2", str(missing), "2", str(invalid), "0")
        self.assertIn("Не удалось прочитать файл", result)
        self.assertIn("Файл должен быть сохранён в UTF-8.", result)

    def test_console_interrupt(self):
        for exception in (EOFError(), KeyboardInterrupt()):
            with self.subTest(exception=type(exception)):
                self.assertIn("Работа завершена.", self.output(exception))

    def test_script_entrypoint(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            with patch("builtins.input", return_value="0"):
                runpy.run_path(main.__file__, run_name="__main__")
        self.assertIn("Работа завершена.", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
