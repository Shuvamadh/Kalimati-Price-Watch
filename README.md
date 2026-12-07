# Kalimati Price Watch

**Which vegetable prices rise and fall the most, and how do prices change around Dashain and Tihar?**

MDS 2nd semester Python project. We scrape three months of daily wholesale prices from the
[Kalimati Fruits and Vegetable Market](https://kalimatimarket.gov.np/price) (1 September to
30 November 2026), clean them, store them in SQLite and analyse how prices moved around the two festivals.

Group: Saurav Khatiwada, Shuvam Adhikari, Prashant Bhusal, Sajal Shrestha.

## Get started

You need Python 3.10 or newer and Git.

```bash
git clone https://github.com/Shuvamadh/Kalimati-Price-Watch.git
cd Kalimati-Price-Watch

python -m venv .venv
.venv\Scripts\activate            # Windows.  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

python -m kalimati all            # scrape (skips days already saved), clean, load
pytest                            # 28 tests should pass
jupyter notebook notebooks/01_first_look.ipynb
```

The raw pages for all 91 days are already in the repository, so `python -m kalimati all`
does not hit the website again. It only rebuilds the cleaned CSV and the database.

## How it works

```
kalimatimarket.gov.np ──▶ scraper.py ──▶ data/raw/{np,en}/YYYY-MM-DD.html
                                              │
                                         cleaner.py ──▶ data/processed/prices_clean.csv
                                              │
                                         database.py ──▶ data/processed/kalimati.db
                                              │
                          analysis.py + plots.py ──▶ notebooks/ ──▶ reports/figures/
```

| Command | What it does |
| --- | --- |
| `python -m kalimati scrape` | Posts each date to the site's date form and saves the returned page, in Nepali and in English. One second between requests; days already on disk are skipped. |
| `python -m kalimati clean` | Parses the saved pages. Converts Devanagari digits (`रू १,०००.००` → `1000.0`), merges unit spellings (`के.जी.`, `केजी`, `के जी` → `kg`), adds English names and a category, drops duplicates. |
| `python -m kalimati load` | Rebuilds the SQLite database from the cleaned CSV. |
| `python -m kalimati all` | All three, in order. |

Options for `scrape`: `--start 2026-09-01 --end 2026-09-07` for a shorter range, `--force` to download again.

## Project layout

```
src/kalimati/
    config.py       dates, paths, festival dates: change settings here
    scraper.py      stage 1: website -> raw HTML
    cleaner.py      stage 2: raw HTML -> tidy table
    database.py     stage 3: tidy table -> SQLite, plus read helpers
    analysis.py     volatility and festival measures
    plots.py        chart functions
    style.py        house chart style: fonts, colours, legend panel
    __main__.py     the command line
data/raw/           one untouched page per day and language (do not edit by hand)
data/processed/     prices_clean.csv (in Git) and kalimati.db (rebuilt locally)
notebooks/          exploration and analysis
reports/figures/    charts exported for the report and slides
tests/              unit tests for the cleaner
```

## The database

`data/processed/kalimati.db`, prices in Nepali rupees per unit.

| Table | Columns |
| --- | --- |
| `commodities` | `commodity_id`, `name_np`, `name_en`, `category` (vegetable, fruit, spice_herb, fish, other), `unit` (kg, dozen, piece) |
| `prices` | `price_date`, `commodity_id`, `min_price`, `max_price`, `avg_price`, `range_ok` |
| `festivals` | `name`, `start_date`, `main_day`, `end_date` |
| `daily_prices` (view) | `prices` joined to `commodities`: start here |

```python
from kalimati import database
prices = database.read_prices()        # a pandas DataFrame, one row per commodity per day
```

Current contents: 9,950 price rows, 128 commodities, 90 of 91 days (29 October 2026 has no prices published).

## Working together

- Work on your own branch (`git checkout -b cleaning`) and open a pull request into `main`.
- Reusable code goes in `src/kalimati/`; notebooks import it instead of copying it.
- Never edit files in `data/raw/` by hand. They change only by re-running the scraper.
- Charts use the shared style in `src/kalimati/style.py`; take colours from there, not hex codes in notebooks.
- Run `pytest` before you push.

## Things still to decide

- Festival dates in `config.py` come from press reports; confirm them against the official calendar.
- Many prices do not move for weeks. Decide whether that is real or a quote nobody updated, and say so in the report.
- Categories are assigned from keywords in the English name (`cleaner.CATEGORY_KEYWORDS`); check the list.

## Limits of the data

One season of one year, wholesale prices only, quoted as a min/max/average with no quantity sold.
The results describe what happened in autumn 2026; they cannot prove that a festival caused a change.
