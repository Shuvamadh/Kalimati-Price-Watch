"""House style for every chart in the project.

One look everywhere: white canvas, near-black text, hairline grey grid,
a single steel-blue accent, flat colours, Segoe UI, legends in a thin
rounded panel. Call `style.apply()` once (plots.py does it on import) and
take colours from here instead of typing hex codes in notebooks.
"""

import matplotlib as mpl
from cycler import cycler

# --- Neutrals ----------------------------------------------------------------
TEXT = "#1F2328"        # titles, tick labels
MUTED = "#55606C"       # axis labels, notes
BORDER = "#D0D4D9"      # axes frame, legend frame
GRID = "#E1E4E8"        # grid lines
PANEL = "#F5F6F8"       # soft fills
ZERO_LINE = "#8C9BAC"   # reference lines (index = 100, zero)

# --- Accent and status -------------------------------------------------------
ACCENT = "#2F5D8C"      # the one emphasis colour; single-series charts use it
OK = "#28783C"
WARN = "#B36919"

# --- Series colours, in the order to use them --------------------------------
SERIES = [
    "#305DBE",  # blue
    "#CD3030",  # red
    "#28914F",  # green
    "#D2A400",  # amber
    "#8454A0",  # purple
    "#0082B4",  # teal
]

# Fixed colour per category, so a category looks the same on every chart.
CATEGORY_COLOURS = {
    "vegetable": "#28914F",
    "fruit": "#D2A400",
    "spice_herb": "#CD3030",
    "fish": "#305DBE",
    "other": "#8454A0",
}

# Festival bands: a light tint behind the lines, never a strong fill.
FESTIVAL_COLOURS = {"Dashain": ACCENT, "Tihar": WARN}
FESTIVAL_ALPHA = 0.12


def apply() -> None:
    """Set the Matplotlib defaults for the whole session."""
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI", "Inter", "Helvetica Neue", "Arial", "DejaVu Sans"],
        "font.size": 9,
        "text.color": TEXT,

        "figure.facecolor": "white",
        "figure.dpi": 110,
        "savefig.facecolor": "white",
        "savefig.dpi": 200,
        "savefig.bbox": "tight",

        "axes.facecolor": "white",
        "axes.edgecolor": BORDER,
        "axes.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titlesize": 10.5,
        "axes.titleweight": "semibold",
        "axes.titlelocation": "left",
        "axes.titlepad": 10,
        "axes.labelsize": 9,
        "axes.labelcolor": MUTED,
        "axes.axisbelow": True,
        "axes.prop_cycle": cycler(color=SERIES),
        "axes.grid": True,

        "grid.color": GRID,
        "grid.linewidth": 0.7,

        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.labelcolor": TEXT,
        "ytick.labelcolor": TEXT,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "xtick.major.size": 3,
        "ytick.major.size": 3,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,

        "lines.linewidth": 1.5,
        "lines.solid_capstyle": "round",
        "patch.linewidth": 0,

        "legend.frameon": True,
        "legend.fancybox": True,
        "legend.framealpha": 0.95,
        "legend.facecolor": "white",
        "legend.edgecolor": BORDER,
        "legend.fontsize": 8.5,
        "legend.title_fontsize": 8,
        "legend.borderpad": 0.7,
        "legend.handlelength": 1.6,
    })


def legend(ax, title: str | None = None, **kwargs):
    """A legend in the house panel style, with an optional small caps header."""
    box = ax.legend(title=title.upper() if title else None, alignment="left", **kwargs)
    box.get_frame().set_linewidth(0.8)
    if title:
        box.get_title().set_fontweight("bold")
        box.get_title().set_color(MUTED)
    return box
