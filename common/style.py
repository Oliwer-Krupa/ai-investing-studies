"""One look for every chart: light surface, thin marks, text in ink colours, validated colour order."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SURFACE, INK, MUTED, GRID = "#ffffff", "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
BLUES = ["#ffffff", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 12, "text.color": INK, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": GRID, "axes.facecolor": SURFACE,
    "figure.facecolor": SURFACE, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 1, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "xtick.major.size": 0,
    "ytick.major.size": 0, "savefig.dpi": 160, "lines.linewidth": 2, "lines.solid_capstyle": "round"})


def titles(fig, title: str, subtitle: str, note: str) -> None:
    fig.text(0.05, 0.955, title, fontsize=17, fontweight="bold", va="top")
    fig.text(0.05, 0.885, subtitle, fontsize=12, color=MUTED, va="top")
    fig.text(0.05, 0.025, note, fontsize=9, color=MUTED, va="bottom")
