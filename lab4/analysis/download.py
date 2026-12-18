"""Получить дневные просмотры статьи Note-taking из Wikimedia."""

import csv
import json
from pathlib import Path
from urllib.request import Request, urlopen

URL = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
       "en.wikipedia/all-access/user/Note-taking/daily/20260921/20261213")
FILE = Path(__file__).with_name("pageviews.csv")


def download():
    req = Request(URL, headers={"User-Agent": "StudyNotesBot/1.0 (educational use)"})
    with urlopen(req, timeout=15) as response:
        items = json.load(response)["items"]
    with FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["date_utc", "views"])
        for item in items:
            writer.writerow([item["timestamp"][:8], item["views"]])


if __name__ == "__main__":
    download()
