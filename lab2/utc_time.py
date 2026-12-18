"""Проверка записей UTC и поиск совпадений в тексте."""

import re
from dataclasses import dataclass
from datetime import date

# Дни добавления секунды по таблице IERS, бюллетень C 72.
LEAP_DAYS = frozenset({
    "1972-06-30", "1972-12-31", "1973-12-31", "1974-12-31",
    "1975-12-31", "1976-12-31", "1977-12-31", "1978-12-31",
    "1979-12-31", "1981-06-30", "1982-06-30", "1983-06-30",
    "1985-06-30", "1987-12-31", "1989-12-31", "1990-12-31",
    "1992-06-30", "1993-06-30", "1994-06-30", "1995-12-31",
    "1997-06-30", "1998-12-31", "2005-12-31", "2008-12-31",
    "2012-06-30", "2015-06-30", "2016-12-31",
})

DATE = r"(?P<day>[0-9]{4}-[0-9]{2}-[0-9]{2})[Tt]"
CLOCK = r"(?:(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]|(?P<leap>23:59:60))"
ZONE = r"(?:[Zz]|\+00:00|[ \t]+(?i:UTC))"
UTC_PATTERN = rf"(?:{DATE})?{CLOCK}(?:\.[0-9]+)?{ZONE}"
VALIDATION = re.compile(UTC_PATTERN)

# Границы не дают вырезать время из слова, числа или длинной записи.
SEARCH = re.compile(
    rf"(?<![\w+-])(?<![0-9][:.]){UTC_PATTERN}(?![\w+-]|[:.][0-9])"
)


@dataclass(frozen=True)
class Occurrence:
    value: str
    line: int
    column: int


def _valid_date(match: re.Match[str]) -> bool:
    day = match["day"]
    if day is None:
        return True
    try:
        date.fromisoformat(day)
    except ValueError:
        return False
    return match["leap"] is None or day in LEAP_DAYS


def is_utc(value: str) -> bool:
    """Проверить строку целиком и при наличии даты проверить календарь."""
    match = VALIDATION.fullmatch(value)
    return match is not None and _valid_date(match)


def find_utc(text: str) -> list[Occurrence]:
    """Вернуть записи в порядке появления. Нумерация начинается с единицы."""
    found = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        for match in SEARCH.finditer(line):
            if _valid_date(match):
                found.append(Occurrence(match[0], line_no, match.start() + 1))
    return found
