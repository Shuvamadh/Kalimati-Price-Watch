"""Stage 3: store the cleaned table in SQLite and read it back.

Three tables:
  commodities  one row per item (Nepali name, English name, category, unit)
  prices       one row per item per day (min, max, avg)
  festivals    Dashain and Tihar dates from config.py
"""

import sqlite3
from pathlib import Path

import pandas as pd

from . import config

SCHEMA = """
CREATE TABLE commodities (
    commodity_id INTEGER PRIMARY KEY,
    name_np      TEXT NOT NULL UNIQUE,
    name_en      TEXT,
    category     TEXT NOT NULL,
    unit         TEXT NOT NULL
);

CREATE TABLE prices (
    price_date   TEXT    NOT NULL,          -- ISO date, e.g. 2026-10-15
    commodity_id INTEGER NOT NULL REFERENCES commodities(commodity_id),
    min_price    REAL    NOT NULL,          -- Nepali rupees per unit
    max_price    REAL    NOT NULL,
    avg_price    REAL    NOT NULL,
    range_ok     INTEGER NOT NULL,          -- 1 if min <= avg <= max
    PRIMARY KEY (price_date, commodity_id)
);

CREATE TABLE festivals (
    name       TEXT PRIMARY KEY,
    start_date TEXT NOT NULL,
    main_day   TEXT NOT NULL,
    end_date   TEXT NOT NULL
);

CREATE VIEW daily_prices AS
SELECT p.price_date, c.name_en, c.name_np, c.category, c.unit,
       p.min_price, p.max_price, p.avg_price, p.range_ok
FROM prices p JOIN commodities c USING (commodity_id);
"""


def connect(db_path: Path = config.DB_PATH) -> sqlite3.Connection:
    connection = sqlite3.connect(db_path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def load(clean: pd.DataFrame, db_path: Path = config.DB_PATH) -> dict:
    """Rebuild the database from the cleaned table. Safe to run again and again."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    # A commodity keeps the unit it is most often quoted in.
    commodities = (
        clean.groupby("name_np")
        .agg(name_en=("name_en", "first"),
             category=("category", "first"),
             unit=("unit", lambda units: units.mode().iat[0]))
        .reset_index()
        .sort_values("name_en", na_position="last")
        .reset_index(drop=True)
    )
    commodities.insert(0, "commodity_id", commodities.index + 1)

    prices = clean.merge(commodities[["commodity_id", "name_np"]], on="name_np")
    prices = prices[["price_date", "commodity_id", "min_price", "max_price", "avg_price", "range_ok"]].copy()
    prices["price_date"] = pd.to_datetime(prices["price_date"]).dt.strftime("%Y-%m-%d")
    prices["range_ok"] = prices["range_ok"].astype(int)

    festivals = pd.DataFrame(config.FESTIVALS).astype(str)

    with connect(db_path) as connection:
        connection.executescript(SCHEMA)
        commodities.to_sql("commodities", connection, if_exists="append", index=False)
        prices.to_sql("prices", connection, if_exists="append", index=False)
        festivals.to_sql("festivals", connection, if_exists="append", index=False)
    connection.close()

    return {"commodities": len(commodities), "prices": len(prices), "festivals": len(festivals)}


def read_prices(db_path: Path = config.DB_PATH) -> pd.DataFrame:
    """All prices joined to commodity details, ready for analysis."""
    connection = connect(db_path)
    try:
        return pd.read_sql("SELECT * FROM daily_prices", connection, parse_dates=["price_date"])
    finally:
        connection.close()


def read_festivals(db_path: Path = config.DB_PATH) -> pd.DataFrame:
    connection = connect(db_path)
    try:
        return pd.read_sql("SELECT * FROM festivals", connection,
                           parse_dates=["start_date", "main_day", "end_date"])
    finally:
        connection.close()
