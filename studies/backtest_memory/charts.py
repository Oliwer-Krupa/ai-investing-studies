"""Draw the charts of study 3 from results.json.

    python -m studies.backtest_memory.charts
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from matplotlib.colors import LinearSegmentedColormap

from common.style import BLUE, BLUES, INK, MUTED, ORANGE, SURFACE, plt, titles
from studies.backtest_memory.analyze import TRAINING_END
from studies.backtest_memory.build_items import PERIODS

HERE = Path(__file__).parent
NAMES = {"claude-haiku-4-5": "Haiku 4.5", "claude-opus-4-6": "Opus 4.6", "claude-opus-4-8": "Opus 4.8",
         "claude-opus-5": "Opus 5", "claude-haiku-5-5": "Haiku 5.5", "claude-opus-5-6": "Opus 5.6"}
WINDOWS = {"2023-02": "Feb-Mar\n2023", "2024-02": "Feb-Mar\n2024", "2025-02": "Feb-Mar\n2025", "2025-09": "Sep-Dec\n2025",
           "2026-02": "Feb-Mar\n2026", "2026-07": "Jul-Sep\n2026", "2026-11": "Nov-Dec\n2026"}


def staircase(results: dict) -> None:
    models = [m for m in TRAINING_END if m in results["models"]]
    fig, ax = plt.subplots(figsize=(10, 6.4))
    fig.subplots_adjust(left=0.24, right=0.95, top=0.72, bottom=0.12)
    ramp = LinearSegmentedColormap.from_list("blues", BLUES)
    edge = []
    for y, model in enumerate(models):
        windows = results["models"][model]["recall_by_window"]
        for x, window in enumerate(PERIODS):
            value = windows[window]["mean"]
            shown = 0 if value is None else value
            ax.add_patch(plt.Rectangle((x + 0.015, y + 0.03), 0.97, 0.94, facecolor=ramp(shown), edgecolor="#e6e6e6",
                                       linewidth=1))
            colour = SURFACE if shown > 0.5 else INK
            ax.text(x + 0.5, y + 0.42, "" if value is None else f"{100 * value:.0f}%", ha="center", va="center", fontsize=15, color=colour)
            forced = results["models"][model]["recall_forced_by_window"][window]["exact"]["mean"]
            ax.text(x + 0.5, y + 0.76, f"must answer: {100 * forced:.0f}%", ha="center", va="center", fontsize=8.5, color=colour)
        end = TRAINING_END[model]
        edge.append(sum(stop <= end for _, stop in PERIODS.values()))
        ax.text(-0.15, y + 0.38, NAMES[model], ha="right", va="center", fontsize=13)
        ax.text(-0.15, y + 0.68, f"trained up to {date.fromisoformat(end):%b %Y}", ha="right", va="center", fontsize=10,
                color=MUTED)
    xs, ys = [edge[0]], [0]
    for y, x in enumerate(edge):
        xs += [x, x]
        ys += [y, y + 1]
    ax.plot(xs, ys, color=INK, linewidth=2.5, solid_joinstyle="miter", clip_on=False)
    ax.set(xlim=(0, len(PERIODS)), ylim=(len(models), 0), xticks=[x + 0.5 for x in range(len(PERIODS))], yticks=[])
    ax.set_xticklabels(WINDOWS.values())
    ax.xaxis.tick_top()
    ax.grid(visible=False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.text(0.24, 0.80, "When the annual report was filed", fontsize=11, color=MUTED)
    titles(fig, "The model has already read next year's results",
           "Share of companies whose annual revenue a Claude model states from memory, within 0.5%",
           "The black line marks the end of each model's training data. 638 US company-years, large, mid and small companies "
           "counted equally.\nNo tools, no web access, no figures in the prompt. Large number: the model may answer \"I do not know\". "
           "Small number: it must give a figure.")
    fig.savefig(HERE / "recall.png")


def unmasked(results: dict) -> None:
    entry = results["models"]["claude-opus-5-6"]
    groups = {"large": "Large\nrevenue from \\$10B", "mid": "Mid-size\n\\$1B to \\$10B", "small": "Small\n\\$100M to \\$1B"}
    fig, ax = plt.subplots(figsize=(10, 5.6))
    fig.subplots_adjust(left=0.08, right=0.95, top=0.70, bottom=0.21)
    for x, size in enumerate(groups):
        for side, (arm, colour) in enumerate((("identify_by_size", BLUE), ("identify_scaled_by_size", ORANGE))):
            found, at = entry[arm][size], x + (side - 0.5) * 0.34
            low, high = (100 * v for v in found["interval"])
            ax.bar(at, 100 * found["mean"], width=0.3, color=colour, zorder=2)
            if high > low:
                ax.plot([at, at], [low, high], color=INK, linewidth=1.2, zorder=3)
            ax.annotate(f"{100 * found['mean']:.0f}%", (at, high), xytext=(0, 5), textcoords="offset points", ha="center", fontsize=14)
    ax.set(xlim=(-0.6, 2.6), ylim=(0, 100), xticks=range(3), yticks=range(0, 101, 25))
    ax.set_xticklabels(groups.values(), color=INK)
    ax.grid(visible=False, axis="x")
    ax.set_yticklabels([f"{y}%" for y in range(0, 101, 25)])
    for x, (colour, label) in zip((0.08, 0.27), ((BLUE, "real amounts"), (ORANGE, "amounts multiplied by a random factor"))):
        fig.patches.append(plt.Rectangle((x, 0.752), 0.014, 0.022, transform=fig.transFigure, facecolor=colour))
        fig.text(x + 0.02, 0.762, label, va="center", fontsize=11)
    titles(fig, "Hiding the company's name is not enough",
           "Share of companies that Opus 5.6 names after seeing nothing but four annual revenue figures",
           "638 US company-years. No name, no dates, no industry, no tools. Black lines: 95% interval.")
    fig.savefig(HERE / "unmasked.png")


def main() -> None:
    results = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
    staircase(results)
    unmasked(results)


if __name__ == "__main__":
    main()
