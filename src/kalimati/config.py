"""Project settings: dates, paths and festival windows.

Everything another module might want to change lives here, so nobody has to
hunt through the code for a hard-coded date or folder name.
"""

from datetime import date
from pathlib import Path

# --- Where things live -----------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"            # raw/np/2026-09-01.html, raw/en/...
PROCESSED_DIR = DATA_DIR / "processed"
CLEAN_CSV = PROCESSED_DIR / "prices_clean.csv"
DB_PATH = PROCESSED_DIR / "kalimati.db"
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"

# --- What we scrape ----------------------------------------------------------

BASE_URL = "https://kalimatimarket.gov.np"
PRICE_URL = f"{BASE_URL}/price"
LANGUAGES = ("np", "en")              # Nepali page is the source, English gives names

START_DATE = date(2026, 9, 1)
END_DATE = date(2026, 11, 30)

REQUEST_DELAY_SECONDS = 1.0           # be polite to a government server
REQUEST_TIMEOUT_SECONDS = 30
USER_AGENT = "KalimatiPriceWatch/0.1 (MDS student project)"

# --- Festivals (2083 BS) -----------------------------------------------------
# From press reports of the official calendar. Check against the Nepali
# calendar before the final report; fix here and re-run `load`.

FESTIVALS = [
    {
        "name": "Dashain",
        "start_date": date(2026, 10, 11),   # Ghatasthapana
        "main_day": date(2026, 10, 21),     # Vijaya Dashami
        "end_date": date(2026, 10, 25),     # Kojagrat Purnima
    },
    {
        "name": "Tihar",
        "start_date": date(2026, 11, 7),    # Kaag Tihar
        "main_day": date(2026, 11, 8),      # Laxmi Puja
        "end_date": date(2026, 11, 11),     # Bhai Tika
    },
]

# Days before a festival starts / after it ends used as the comparison baseline.
FESTIVAL_WINDOW_DAYS = 14
