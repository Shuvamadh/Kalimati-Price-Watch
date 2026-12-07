"""Command line for the pipeline.

    python -m kalimati scrape     download missing raw pages
    python -m kalimati clean      raw pages -> data/processed/prices_clean.csv
    python -m kalimati load       cleaned CSV -> data/processed/kalimati.db
    python -m kalimati all        the three steps in order
"""

import argparse
import logging
from datetime import date

import pandas as pd

from . import cleaner, config, database, scraper


def main() -> None:
    parser = argparse.ArgumentParser(prog="kalimati", description="Kalimati Price Watch pipeline")
    parser.add_argument("step", choices=["scrape", "clean", "load", "all"])
    parser.add_argument("--start", type=date.fromisoformat, default=config.START_DATE,
                        help="first date to scrape, YYYY-MM-DD")
    parser.add_argument("--end", type=date.fromisoformat, default=config.END_DATE,
                        help="last date to scrape, YYYY-MM-DD")
    parser.add_argument("--force", action="store_true", help="download again even if the file exists")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        datefmt="%H:%M:%S")

    if args.step in ("scrape", "all"):
        summary = scraper.scrape(args.start, args.end, args.force)
        print(f"Scrape: {summary['downloaded']} downloaded, {summary['skipped']} already on disk, "
              f"{len(summary['empty'])} empty, {len(summary['failed'])} failed")
        if summary["empty"]:
            print("  No prices published for:", ", ".join(f"{d} ({l})" for l, d in summary["empty"]))
        if summary["failed"]:
            print("  Failed (run again to retry):", ", ".join(f"{d} ({l})" for l, d in summary["failed"]))

    if args.step in ("clean", "all"):
        df = cleaner.run()
        print(f"Clean: {len(df)} rows, {df['price_date'].nunique()} days, "
              f"{df['name_np'].nunique()} commodities -> {config.CLEAN_CSV}")

    if args.step in ("load", "all"):
        clean = pd.read_csv(config.CLEAN_CSV, encoding="utf-8-sig")
        counts = database.load(clean)
        print(f"Load: {counts['prices']} prices, {counts['commodities']} commodities, "
              f"{counts['festivals']} festivals -> {config.DB_PATH}")


if __name__ == "__main__":
    main()
