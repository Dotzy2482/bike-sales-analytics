"""Shared chart style so every figure uses the same palette, fonts and number format."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from src.clean import ROOT

FIGURES_DIR = ROOT / "reports" / "figures"

BLUE = "#2a78d6"
ORANGE = "#eb6834"
AQUA = "#1baf7a"
VIOLET = "#6250d6"
YELLOW = "#eda100"
LIGHT_BLUE = "#9ec5f4"
DARK_BLUE = "#1c5cab"
GREY = "#a3a29c"
TEXT = "#0b0b0b"
TEXT_MUTED = "#52514e"
GRID = "#e4e3df"

CATEGORY_COLORS = {"Bikes": ORANGE, "Accessories": BLUE, "Clothing": AQUA}
GENDER_COLORS = {"F": VIOLET, "M": YELLOW}
REVENUE_COLOR = LIGHT_BLUE
PROFIT_COLOR = DARK_BLUE
REVENUE_LINE = "#6da7ec"
PROFIT_LINE = "#104281"


def use_style() -> None:
    plt.rcParams.update(
        {
            "figure.dpi": 100,
            "savefig.dpi": 200,
            "savefig.bbox": "tight",
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.labelsize": 10,
            "axes.labelcolor": TEXT_MUTED,
            "axes.edgecolor": GRID,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "axes.axisbelow": True,
            "xtick.color": TEXT_MUTED,
            "ytick.color": TEXT_MUTED,
            "legend.frameon": False,
            "text.color": TEXT,
        }
    )


def money(value: float, _pos=None) -> str:
    """Axis label in USD with thousands separators, shortened to K / M."""
    sign = "-" if value < 0 else ""
    value = abs(value)
    if value >= 1_000_000:
        return f"{sign}${value / 1_000_000:,.1f}M"
    if value >= 1_000:
        return f"{sign}${value / 1_000:,.0f}K"
    return f"{sign}${value:,.0f}"


def thousands(value: float, _pos=None) -> str:
    return f"{value:,.0f}"


def percent(value: float, _pos=None) -> str:
    return f"{value:.0f}%"


MONEY = FuncFormatter(money)
THOUSANDS = FuncFormatter(thousands)
PERCENT = FuncFormatter(percent)


def save(fig, name: str) -> Path:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    path = FIGURES_DIR / f"{name}.png"
    fig.savefig(path)
    return path
