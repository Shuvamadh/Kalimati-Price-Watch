"""Chart functions shared by the notebooks and the report.

Each function returns the Matplotlib Axes so a notebook can tweak it further,
and `save` writes any figure into reports/figures/. Colours and fonts come
from style.py; do not hard-code them here or in notebooks.
"""

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from . import config, style

style.apply()


def shade_festivals(ax, festivals=config.FESTIVALS):
    """Tint the Dashain and Tihar spans on a time axis and name them at the top."""
    for festival in festivals:
        start, end = pd.Timestamp(festival["start_date"]), pd.Timestamp(festival["end_date"])
        colour = style.FESTIVAL_COLOURS.get(festival["name"], style.MUTED)
        ax.axvspan(start, end + pd.Timedelta(days=1), color=colour, alpha=style.FESTIVAL_ALPHA)
        ax.annotate(festival["name"].upper(), xy=(start, 1), xycoords=("data", "axes fraction"),
                    xytext=(3, -4), textcoords="offset points", va="top", ha="left",
                    fontsize=7.5, fontweight="bold", color=colour)
    return ax


def date_axis(ax):
    """Dates as '15 Oct', no axis title (the dates explain themselves)."""
    ax.xaxis.set_major_locator(mdates.DayLocator(bymonthday=(1, 15)))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.set_xlabel("")
    ax.margins(x=0.01)
    return ax


def items_per_day(prices: pd.DataFrame, ax=None):
    """How many commodities were reported each day: shows gaps in the data."""
    if ax is None:
        _, ax = plt.subplots(figsize=(10, 2.8))
    counts = prices.groupby("price_date").size()
    ax.plot(counts.index, counts.values, color=style.ACCENT)
    shade_festivals(ax)
    date_axis(ax)
    ax.set_ylabel("Commodities reported")
    return ax


def price_lines(prices: pd.DataFrame, names: list[str], ax=None):
    """Daily average price of the chosen commodities, festivals tinted."""
    if ax is None:
        _, ax = plt.subplots(figsize=(10, 4.6))
    for name in names:
        series = prices[prices["name_en"] == name].sort_values("price_date")
        ax.plot(series["price_date"], series["avg_price"], label=name)
    shade_festivals(ax)
    date_axis(ax)
    ax.set_ylabel("Average wholesale price (Rs per unit)")
    style.legend(ax, "Commodity", loc="upper left", bbox_to_anchor=(1.01, 1))
    return ax


def volatility_bars(volatility: pd.DataFrame, top: int = 15, ax=None):
    """Horizontal bars of the most volatile commodities, coloured by category."""
    if ax is None:
        _, ax = plt.subplots(figsize=(7.5, 0.32 * top + 1.2))
    data = volatility.head(top).sort_values("cv_pct")
    colours = data["category"].map(style.CATEGORY_COLOURS).fillna(style.MUTED)
    bars = ax.barh(data.index, data["cv_pct"], color=colours, height=0.68)
    ax.bar_label(bars, fmt="%.0f%%", padding=3, fontsize=8, color=style.MUTED)
    ax.set_xlabel("Coefficient of variation of daily average price (%)")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    ax.margins(x=0.08)

    present = [c for c in style.CATEGORY_COLOURS if c in set(data["category"])]
    handles = [plt.Rectangle((0, 0), 1, 1, color=style.CATEGORY_COLOURS[c]) for c in present]
    style.legend(ax, "Category", handles=handles,
                 labels=[c.replace("_", " / ") for c in present], loc="lower right")
    return ax


def category_index_lines(index: pd.DataFrame, ax=None):
    """Price index per category (100 = first week), festivals tinted."""
    if ax is None:
        _, ax = plt.subplots(figsize=(10, 4.6))
    for category in index.columns:
        ax.plot(index.index, index[category], label=category.replace("_", " / "),
                color=style.CATEGORY_COLOURS.get(category, style.MUTED))
    ax.axhline(100, color=style.ZERO_LINE, linewidth=0.9, linestyle=(0, (5, 3)))
    shade_festivals(ax)
    date_axis(ax)
    ax.set_ylabel("Price index (first week = 100)")
    style.legend(ax, "Category", loc="upper left", bbox_to_anchor=(1.01, 1))
    return ax


def save(fig, name: str):
    """Save a figure as reports/figures/<name>.png."""
    config.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    path = config.FIGURES_DIR / f"{name}.png"
    fig.savefig(path)
    return path
