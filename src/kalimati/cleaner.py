"""Stage 2: turn the raw HTML pages into one tidy table.

Problems in the raw data that this module fixes:
  * prices are text like "रू १,०००.००" (Devanagari digits, currency, commas)
  * the same unit is spelled many ways ("के.जी.", "केजी", "के जी", ...)
  * commodity names are Nepali only; the English page supplies English names
  * there is no category column
"""

import logging
import re
from datetime import date
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

from . import config

log = logging.getLogger(__name__)

# --- Small text helpers ------------------------------------------------------

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
INVISIBLE_CHARS = dict.fromkeys(map(ord, "​‌‍﻿"))  # zero-width junk


def to_ascii_digits(text: str) -> str:
    """'१२३' -> '123'. Other characters are left alone."""
    return text.translate(DEVANAGARI_DIGITS)


def tidy_text(text: str) -> str:
    """Drop zero-width characters and collapse runs of spaces."""
    return re.sub(r"\s+", " ", text.translate(INVISIBLE_CHARS)).strip()


def parse_price(text: str) -> float | None:
    """'रू १,०००.५०' or 'Rs 1,000.50' -> 1000.5. Returns None if there is no number."""
    cleaned = to_ascii_digits(text).replace(",", "")
    match = re.search(r"\d+(?:\.\d+)?", cleaned)
    return float(match.group()) if match else None


def normalise_unit(text: str) -> str:
    """Map every spelling of a unit to 'kg', 'dozen' or 'piece'."""
    key = re.sub(r"[\s.]", "", tidy_text(text)).lower()
    if key in {"केजी", "kg"}:
        return "kg"
    if key in {"दर्जन", "doz", "dozen", "perdozen"}:
        return "dozen"
    if key in {"प्रतिगोटा", "गोटा", "1pc", "pc", "piece"}:
        return "piece"
    return key or "unknown"


# --- Categories --------------------------------------------------------------
# The site has no category column, so we assign one from the English name.
# Checked top to bottom; the first group with a matching keyword wins and
# anything unmatched is a vegetable (the bulk of the list).

CATEGORY_KEYWORDS = {
    "fish": ["fish"],
    "fruit": [
        "apple", "banana", "lime", "pomegranate", "grapes", "orange", "mandarin",
        "water melon", "watermelon", "pineapple", "lemon", "pear", "papaya",
        "guava", "mombin", "strawberry", "kiwi", "sarifa", "avocado", "amla",
        "coconut", "dragon fruit", "mango", "litchi", "jack fruit", "sugarcane",
        "musk melon", "persimmon", "plum", "peach", "apricot",
    ],
    "spice_herb": [
        "ginger", "chilli", "garlic", "coriander", "clive", "chive", "mint",
        "parsley", "celery", "fennel", "tamarind",
    ],
    "other": ["tofu", "gundruk", "bamboo shoot", "maize", "sweet corn"],
}


def categorise(name_en: str | None) -> str:
    if not name_en:
        return "unknown"
    name = name_en.lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(word in name for word in keywords):
            return category
    return "vegetable"


# --- Reading the raw pages ---------------------------------------------------

def parse_price_table(html: str) -> list[list[str]]:
    """Return the price table as rows of 5 cell texts: name, unit, min, max, avg."""
    table = BeautifulSoup(html, "lxml").find("table", id="commodityPriceParticular")
    if table is None or table.tbody is None:
        return []
    rows = []
    for tr in table.tbody.find_all("tr"):
        cells = [tidy_text(td.get_text()) for td in tr.find_all("td")]
        if len(cells) == 5:
            rows.append(cells)
    return rows


def read_day(day: date, raw_dir: Path = config.RAW_DIR) -> pd.DataFrame:
    """One day's prices as a DataFrame, from the Nepali page plus English names."""
    np_file = raw_dir / "np" / f"{day.isoformat()}.html"
    en_file = raw_dir / "en" / f"{day.isoformat()}.html"
    np_rows = parse_price_table(np_file.read_text(encoding="utf-8"))
    en_rows = parse_price_table(en_file.read_text(encoding="utf-8")) if en_file.exists() else []

    frame = pd.DataFrame(np_rows, columns=["name_np", "unit_raw", "min_raw", "max_raw", "avg_raw"])
    frame.insert(0, "price_date", day.isoformat())

    # The two pages list the same rows in the same order. Only trust the
    # English names when the row counts agree.
    if len(en_rows) == len(np_rows):
        frame["name_en"] = [row[0] for row in en_rows]
    else:
        if en_rows:
            log.warning("%s: %d Nepali rows but %d English rows", day, len(np_rows), len(en_rows))
        frame["name_en"] = None
    return frame


# --- The cleaning itself -----------------------------------------------------

def clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Raw text columns in, typed and checked columns out."""
    df = raw.copy()
    df["price_date"] = pd.to_datetime(df["price_date"])
    df["unit"] = df["unit_raw"].map(normalise_unit)
    for column in ("min", "max", "avg"):
        df[f"{column}_price"] = df[f"{column}_raw"].map(parse_price)

    # One English name per Nepali name: the most common pairing across all days,
    # so a day whose English page was missing still gets a name.
    known = df.dropna(subset=["name_en"])
    name_map = known.groupby("name_np")["name_en"].agg(lambda names: names.mode().iat[0])
    df["name_en"] = df["name_np"].map(name_map)
    df["category"] = df["name_en"].map(categorise)

    before = len(df)
    df = df.dropna(subset=["min_price", "max_price", "avg_price"])
    df = df[(df["min_price"] > 0) & (df["max_price"] > 0) & (df["avg_price"] > 0)]
    df = df.drop_duplicates(subset=["price_date", "name_np"], keep="first")
    if len(df) < before:
        log.warning("Dropped %d rows with missing, zero or duplicate prices", before - len(df))

    # Flag rather than drop: the reader of the report should know about these.
    df["range_ok"] = (df["min_price"] <= df["avg_price"]) & (df["avg_price"] <= df["max_price"])

    columns = ["price_date", "name_np", "name_en", "category", "unit",
               "min_price", "max_price", "avg_price", "range_ok"]
    return df[columns].sort_values(["price_date", "name_np"]).reset_index(drop=True)


def build_clean_table(raw_dir: Path = config.RAW_DIR) -> pd.DataFrame:
    """Read every raw Nepali page that exists and return the cleaned table."""
    files = sorted((raw_dir / "np").glob("*.html"))
    if not files:
        raise FileNotFoundError(f"No raw pages in {raw_dir / 'np'}. Run the scraper first.")
    days = [read_day(date.fromisoformat(f.stem), raw_dir) for f in files]
    return clean(pd.concat(days, ignore_index=True))


def run(raw_dir: Path = config.RAW_DIR, out_csv: Path = config.CLEAN_CSV) -> pd.DataFrame:
    """Clean everything and save the result as CSV."""
    df = build_clean_table(raw_dir)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv, index=False, encoding="utf-8-sig")  # utf-8-sig so Excel shows Nepali
    return df
