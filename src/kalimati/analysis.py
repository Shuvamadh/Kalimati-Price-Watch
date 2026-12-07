"""Stage 4: the measures used to answer the project question.

All functions take the DataFrame returned by database.read_prices() and work
on the daily average price (avg_price) of each commodity.
"""

import pandas as pd

from . import config


def coverage(prices: pd.DataFrame) -> pd.DataFrame:
    """How many days each commodity was reported, and what share of all days."""
    total_days = prices["price_date"].nunique()
    days = prices.groupby("name_en")["price_date"].nunique().rename("days_reported")
    result = days.to_frame()
    result["share_of_days"] = result["days_reported"] / total_days
    return result.sort_values("days_reported", ascending=False)


def well_covered(prices: pd.DataFrame, min_share: float = 0.8) -> pd.DataFrame:
    """Keep only commodities reported on at least `min_share` of the days.

    Volatility of an item seen on five days is not comparable with one seen
    on ninety, so the rankings use well-covered items only.
    """
    cover = coverage(prices)
    keep = cover.index[cover["share_of_days"] >= min_share]
    return prices[prices["name_en"].isin(keep)]


def volatility(prices: pd.DataFrame, min_share: float = 0.8) -> pd.DataFrame:
    """Rank commodities by how much their price moved over the whole period.

    cv_pct          standard deviation / mean. Scale-free, so Rs 20 and
                    Rs 2,000 items can be compared.
    range_pct       (highest - lowest) / median. The full size of the swing.
    net_change_pct  last 7 reported days vs first 7. Direction of travel.
    max_daily_move_pct  largest one-day change. Sudden shocks.
    """
    rows = []
    for (name, category), group in well_covered(prices, min_share).groupby(["name_en", "category"]):
        series = group.sort_values("price_date")["avg_price"]
        first, last = series.head(7).mean(), series.tail(7).mean()
        rows.append({
            "name_en": name,
            "category": category,
            "mean_price": series.mean(),
            "cv_pct": 100 * series.std() / series.mean(),
            "range_pct": 100 * (series.max() - series.min()) / series.median(),
            "net_change_pct": 100 * (last - first) / first,
            "max_daily_move_pct": 100 * series.pct_change().abs().max(),
        })
    return pd.DataFrame(rows).set_index("name_en").sort_values("cv_pct", ascending=False)


def festival_periods(festival: dict, window_days: int = config.FESTIVAL_WINDOW_DAYS) -> dict:
    """The before / during / after date ranges for one festival."""
    start = pd.Timestamp(festival["start_date"])
    end = pd.Timestamp(festival["end_date"])
    window = pd.Timedelta(days=window_days)
    one_day = pd.Timedelta(days=1)
    return {
        "before": (start - window, start - one_day),
        "during": (start, end),
        "after": (end + one_day, end + window),
    }


def festival_effect(prices: pd.DataFrame, festival: dict,
                    window_days: int = config.FESTIVAL_WINDOW_DAYS) -> pd.DataFrame:
    """Mean price of each commodity before, during and after a festival.

    during_vs_before_pct  how much dearer (or cheaper) the festival was than
                          the two weeks leading up to it
    after_vs_before_pct   whether prices came back down afterwards
    """
    means = {}
    for period, (first_day, last_day) in festival_periods(festival, window_days).items():
        in_period = prices[prices["price_date"].between(first_day, last_day)]
        means[period] = in_period.groupby(["name_en", "category"])["avg_price"].mean()

    result = pd.DataFrame(means).dropna(subset=["before", "during"])
    result["during_vs_before_pct"] = 100 * (result["during"] - result["before"]) / result["before"]
    result["after_vs_before_pct"] = 100 * (result["after"] - result["before"]) / result["before"]
    return result.reset_index().set_index("name_en").sort_values("during_vs_before_pct", ascending=False)


def category_index(prices: pd.DataFrame, min_share: float = 0.8) -> pd.DataFrame:
    """Daily price index per category, 100 = the average of the first 7 days.

    Each commodity is indexed to its own starting level first and the
    category index is the median of those, so one expensive item (parsley,
    shiitake) cannot dominate.
    """
    covered = well_covered(prices, min_share)
    wide = covered.pivot_table(index="price_date", columns="name_en", values="avg_price")
    indexed = 100 * wide / wide.head(7).mean()
    categories = covered.drop_duplicates("name_en").set_index("name_en")["category"]
    return indexed.T.groupby(categories).median().T
