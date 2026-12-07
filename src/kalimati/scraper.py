"""Stage 1: download one raw HTML page per day and language.

The price page shows today's prices. Older dates come from the form on the
page: a POST with a hidden `_token` and `datePricing=YYYY-MM-DD`. The site has
a Nepali and an English view of the same table; we keep both, untouched, in
data/raw/<lang>/<date>.html so cleaning never needs the website again.
"""

import logging
import time
from datetime import date, timedelta
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from . import config

log = logging.getLogger(__name__)


def date_range(start: date, end: date):
    """Yield every date from start to end, both included."""
    day = start
    while day <= end:
        yield day
        day += timedelta(days=1)


def raw_path(day: date, lang: str) -> Path:
    return config.RAW_DIR / lang / f"{day.isoformat()}.html"


def count_price_rows(html: str) -> int:
    """How many commodity rows the price table in this page has."""
    table = BeautifulSoup(html, "lxml").find("table", id="commodityPriceParticular")
    if table is None or table.tbody is None:
        return 0
    return len(table.tbody.find_all("tr"))


class KalimatiClient:
    """A browser-like session for one language of the site."""

    def __init__(self, lang: str):
        if lang not in config.LANGUAGES:
            raise ValueError(f"lang must be one of {config.LANGUAGES}")
        self.lang = lang
        self.session = requests.Session()
        self.session.headers["User-Agent"] = config.USER_AGENT
        self.token = None

    def _get(self, url: str) -> requests.Response:
        response = self.session.get(url, timeout=config.REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
        return response

    def start(self) -> None:
        """Pick the language and read the hidden form token."""
        self._get(f"{config.BASE_URL}/lang/{self.lang}")
        page = self._get(config.PRICE_URL)
        field = BeautifulSoup(page.text, "lxml").find("input", {"name": "_token"})
        if field is None:
            raise RuntimeError("No _token field on the price page; has the site changed?")
        self.token = field["value"]

    def fetch(self, day: date) -> str:
        """Return the HTML of the price page for one day."""
        if self.token is None:
            self.start()
        form = {"_token": self.token, "datePricing": day.isoformat()}
        response = self.session.post(
            config.PRICE_URL, data=form, timeout=config.REQUEST_TIMEOUT_SECONDS
        )
        if response.status_code == 419:  # token expired: get a new one and retry once
            self.start()
            form["_token"] = self.token
            response = self.session.post(
                config.PRICE_URL, data=form, timeout=config.REQUEST_TIMEOUT_SECONDS
            )
        response.raise_for_status()
        response.encoding = "utf-8"
        return response.text


def scrape(start: date = config.START_DATE, end: date = config.END_DATE,
           force: bool = False) -> dict:
    """Download every missing day. Returns counts of what happened."""
    summary = {"downloaded": 0, "skipped": 0, "empty": [], "failed": []}

    for lang in config.LANGUAGES:
        client = KalimatiClient(lang)
        (config.RAW_DIR / lang).mkdir(parents=True, exist_ok=True)

        for day in date_range(start, end):
            path = raw_path(day, lang)
            if path.exists() and not force:
                summary["skipped"] += 1
                continue
            try:
                html = client.fetch(day)
            except requests.RequestException as error:
                log.warning("%s %s failed: %s", lang, day, error)
                summary["failed"].append((lang, day.isoformat()))
                time.sleep(config.REQUEST_DELAY_SECONDS)
                continue

            path.write_text(html, encoding="utf-8")
            rows = count_price_rows(html)
            summary["downloaded"] += 1
            if rows == 0:
                summary["empty"].append((lang, day.isoformat()))
            log.info("%s %s: %d rows", lang, day, rows)
            time.sleep(config.REQUEST_DELAY_SECONDS)

    return summary
