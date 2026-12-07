"""Chart functions shared by the notebooks and the report.

Each function returns the Matplotlib Axes so a notebook can tweak it further,
and `save` writes any figure into reports/figures/.
"""

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from . import config

FESTIVAL_COLOURS = {"Dashain": "tab:red", "Tihar": "tab:orange"}


def shade_festivals(ax, festivals=config.FESTIVALS):
    """Shade the Dashain and Tihar spans on a time axis."""
    for festival in festivals:
        ax.axvspan(pd.Timestamp(festival["start_date"]), pd.Timestamp(festival["end_date"]),
                   color=FESTIVAL_COLOURS.get(festival["name"], "grey"), alpha=0.15,
                   label=festival["name"])
    return ax


def price_lines(prices: pd.DataFrame, names: list[str], ax=None):
    """Daily average price of the chosen commodities, festivals shaded."""
    if ax is None:
        _, ax = plt.subplots(figsize=(11, 5))
    for name in names:
        series = prices[prices["name_en"] == name].sort_values("price_date")
        ax.plot(series["price_date"], series["avg_price"], label=name)
    shade_festivals(ax)
    ax.set_ylabel("Average wholesale price (Rs per unit)")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.legend(ncol=2, fontsize=9)
    ax.grid(alpha=0.3)
    return ax


def volatility_bars(volatility: pd.DataFrame, top: int = 15, ax=None):
    """Horizontal bars of the most volatile commodities (by cv_pct)."""
    if ax is None:
        _, ax = plt.subplots(figsize=(8, 6))
    data = volatility.head(top)["cv_pct"].sort_values()
    ax.barh(data.index, data.values, color="tab:blue")
    ax.set_xlabel("Coefficient of variation of daily average price (%)")
    ax.set_title(f"{top} most volatile commodities")
    ax.grid(axis="x", alpha=0.3)
    return ax


def category_index_lines(index: pd.DataFrame, ax=None):
    """Price index per category (100 = first week), festivals shaded."""
    if ax is None:
        _, ax = plt.subplots(figsize=(11, 5))
    index.plot(ax=ax)
    shade_festivals(ax)
    ax.axhline(100, color="black", linewidth=0.8)
    ax.set_ylabel("Price index (first week = 100)")
    ax.set_xlabel("")
    ax.legend(ncol=3, fontsize=9)
    ax.grid(alpha=0.3)
    return ax


def save(fig, name: str):
    """Save a figure as reports/figures/<name>.png."""
    config.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    path = config.FIGURES_DIR / f"{name}.png"
    fig.savefig(path, dpi=200, bbox_inches="tight")
    return path
