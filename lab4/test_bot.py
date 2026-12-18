"""Проверки на данных дневной таблицы ЦБ без сети и токена."""

import csv
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from bot import answer
from main import open_db, poll
from rates import RateError, parse_rates, today_rates

DAY = date(2026, 12, 10)


def fixture():
    # Из чисел таблицы собираем минимальный XML для проверки парсера.
    path = Path(__file__).parent / "analysis" / "cbr_2026-12-10.csv"
    with path.open(encoding="utf-8") as file:
        items = [
            f"<Valute><CharCode>{code}</CharCode><Nominal>{nominal}</Nominal>"
            f"<Value>{value.replace('.', ',')}</Value></Valute>"
            for _, code, nominal, value in list(csv.reader(file))[1:]
        ]
    return ('<ValCurs Date="10.12.2026">' + "".join(items) + "</ValCurs>").encode()


class BotTest(unittest.TestCase):
    def setUp(self):
        self.db = open_db(":memory:")
        self.addCleanup(self.db.close)
        self.xml = fixture()
        self.rates = parse_rates(self.xml, DAY)

    def send(self, message, user=1):
        return answer(message, user, self.db, lambda: self.rates)

    def test_nominal(self):
        self.assertEqual(self.rates[1]["JPY"], Decimal("0.514517"))
        self.assertIn("0,0000415182", self.send("IRR"))

    def test_input(self):
        self.assertEqual(self.send("usd"), self.send("/rate USD"))
        self.assertIn("82,7961", self.send("USD"))
        self.assertIn("10.12.2026", self.send("EUR"))

    def test_list(self):
        self.assertEqual(len(self.send("Все курсы").splitlines()), 55)

    def test_convert(self):
        self.assertIn("8279,61 RUB", self.send("100 USD"))
        self.assertIn("1,00 USD", self.send("82,7961 RUB USD"))
        self.assertIn("51,45 RUB", self.send("100 JPY"))
        self.assertIn("0,01 RUB", self.send("0.005 RUB RUB"))

    def test_invalid_input(self):
        self.assertIn("отсутствует", self.send("XYZ"))
        self.assertIn("больше нуля", self.send("0 USD"))
        self.assertIn("Введите", self.send("-10 EUR"))
        self.assertIn("Введите", self.send("USD 10.12.2025"))

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.sqlite3"
            db = open_db(path)
            answer("/fav CNY", 1, db, lambda: self.rates)
            db.close()
            db = open_db(path)
            try:
                self.assertIn("12,3507", answer("/rate", 1, db, lambda: self.rates))
                self.assertIn("Сначала", answer("/rate", 2, db, lambda: self.rates))
            finally:
                db.close()

    def test_bad_xml(self):
        for data in (b"broken", self.xml.replace(b"2026", b"2027"),
                     self.xml.replace(b"<Nominal>1<", b"<Nominal>0<")):
            with self.assertRaises(RateError):
                parse_rates(data, DAY)

    @patch("rates.urlopen", side_effect=TimeoutError)
    def test_timeout(self, request):
        self.assertIn("позже", answer("EUR", 1, self.db, today_rates))

    @patch("main.telegram")
    def test_poll(self, api):
        msg = {"chat": {"type": "private", "id": 3},
               "from": {"id": 3}, "text": "/start"}
        api.side_effect = [[{"update_id": 41, "message": msg}], {}, KeyboardInterrupt]
        with self.assertRaises(KeyboardInterrupt):
            poll("test", self.db)
        self.assertEqual(api.call_args_list[1].kwargs["chat_id"], 3)
        self.assertEqual(api.call_args.kwargs["offset"], 42)


if __name__ == "__main__":
    unittest.main()
