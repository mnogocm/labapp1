"""Поиск статей и получение ссылок через MediaWiki Action API."""

import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = "https://ru.wikipedia.org/w/api.php"
AGENT = "StudyNotesBot/1.0 (educational use; urllib)"
ARTICLE = "https://ru.wikipedia.org/?curid="


def query(**params):
    url = API + "?" + urlencode({"action": "query", "format": "json",
                                "formatversion": 2, **params})
    req = Request(url, headers={"User-Agent": AGENT})
    with urlopen(req, timeout=8) as response:
        payload = json.load(response)
    return payload["query"]


def search(term):
    result = query(list="search", srsearch=term, srlimit=3, srnamespace=0)
    return [(page["pageid"], page["title"]) for page in result["search"]]


def article(ident):
    page = query(pageids=ident)["pages"][0]
    if page.get("missing") or page.get("invalid") or page.get("ns") != 0:
        return None
    return page["title"], f"{ARTICLE}{page['pageid']}"
