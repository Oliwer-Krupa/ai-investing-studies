"""Draw the chart of study 1 from results.json.

    python -m studies.thesis_half_life.charts
"""

from __future__ import annotations

import json
from pathlib import Path

from common.style import AQUA, BLUE, INK, MUTED, ORANGE, SURFACE, YELLOW, plt, titles

HERE = Path(__file__).parent
LINES = (("profitable", "makes an operating profit", BLUE), ("margin20", "operating margin of 20%+", ORANGE),
         ("growing", "revenue grows", AQUA), ("growth20", "revenue grows 20%+", YELLOW))
YEARS = 7


def main() -> None:
    results = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(10, 6.2))
    fig.subplots_adjust(left=0.08, right=0.74, top=0.79, bottom=0.17)
    for code, label, color in LINES:
        entry = results["main"][code]
        xs = range(YEARS + 1)
        ys = [100] + [100 * entry["curve"][str(t)] for t in xs if t]
        low = [100] + [100 * entry["interval"][str(t)][0] for t in xs if t]
        high = [100] + [100 * entry["interval"][str(t)][1] for t in xs if t]
        ax.fill_between(xs, low, high, color=color, alpha=0.12, linewidth=0)
        ax.plot(xs, ys, color=color, marker="o", markersize=8, markeredgecolor=SURFACE, markeredgewidth=1.5, clip_on=False)
        ax.annotate(f"{label}: {ys[-1]:.0f}%", (YEARS, ys[-1]), xytext=(14, 0), textcoords="offset points", va="center",
                    color=INK, annotation_clip=False)
    ax.axhline(50, color=MUTED, linewidth=1.5, linestyle=(0, (4, 2.7)), zorder=1)
    ax.annotate("half are gone: 50%", (YEARS, 50), xytext=(14, 0), textcoords="offset points", va="center", color=MUTED,
                annotation_clip=False)
    ax.set(xlim=(0, YEARS), ylim=(0, 100), xlabel="years later", xticks=range(YEARS + 1), yticks=range(0, 101, 25))
    ax.set_yticklabels([f"{y}%" for y in range(0, 101, 25)])
    ax.grid(axis="x", visible=False)
    universe = results["universe"]
    titles(fig, "\"It grows 20% a year\" usually stops being true within a year",
           "Share of companies for which the thesis has stayed true every single year since",
           f"SEC annual reports, fiscal years 2010-2025: {universe['companies']:,} US-listed non-financial companies with revenue of "
           "at least $100M.\nCompanies that stopped reporting are censored. Shading: 95% interval, resampling companies.")
    fig.savefig(HERE / "half_life.png")


if __name__ == "__main__":
    main()
