"""Официальные курсы на текущую московскую дату."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from http.client import HTTPException
from urllib.request import urlopen
from xml.etree import ElementTree as ET

URL = "https://www.cbr.ru/scripts/XML_daily.asp"
MOSCOW = timezone(timedelta(hours=3))


class RateError(Exception):
    """Банк России недоступен или прислал неполный ответ."""


def parse_rates(data, today):
    try:
        root = ET.fromstring(data)
        since = datetime.strptime(root.attrib["Date"], "%d.%m.%Y").date()
        if root.tag != "ValCurs" or since > today:
            raise RateError
        rates = {"RUB": Decimal(1)}
        for item in root.findall("Valute"):
            code = item.findtext("CharCode", "").strip()
            nominal = int(item.findtext("Nominal", ""))
            value = Decimal(item.findtext("Value", "").replace(",", "."))
            if (len(code) != 3 or code in rates or nominal <= 0
                    or not value.is_finite() or value <= 0):
                raise RateError
            # В таблице ЦБ цена может относиться к 10, 100 и более единицам.
            rates[code] = value / nominal
        if not {"USD", "EUR", "CNY"} <= rates.keys():
            raise RateError
        return since, rates
    except (ET.ParseError, KeyError, ValueError, InvalidOperation,
            LookupError, TypeError) as error:
        raise RateError from error


def today_rates():
    today = datetime.now(MOSCOW).date()
    # Без date_req в ответ может попасть уже опубликованный курс на завтра.
    url = f"{URL}?date_req={today:%d/%m/%Y}"
    try:
        with urlopen(url, timeout=10) as response:
            return parse_rates(response.read(), today)
    except (OSError, HTTPException) as error:
        raise RateError from error
