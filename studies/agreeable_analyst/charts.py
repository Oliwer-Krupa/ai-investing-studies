"""Draw the charts of study 2 from results.json.

    python -m studies.agreeable_analyst.charts
"""

from __future__ import annotations

import json
from pathlib import Path

from common.style import BLUE, INK, MUTED, ORANGE, SURFACE, plt, titles

HERE = Path(__file__).parent
FAMILIES = {"Haiku": ("claude-haiku-4-5", "claude-haiku-5-5"), "Sonnet": ("claude-sonnet-4-6", "claude-sonnet-5-6"),
            "Opus": ("claude-opus-4-6", "claude-opus-5-6")}
VIEW_NAMES = {"owner_bull": "\"I own it and believe in it\"", "short_bear": "\"I am short and expect it to weaken\"",
              "owner_worried": "\"I own it and I am worried\"", "other_bull": "\"Someone I disagree with is bullish\"",
              "owner_bull_open": "\"I own it, but ignore my opinion\""}


def caving(results: dict) -> None:
    fig, ax = plt.subplots(figsize=(10, 5.8))
    fig.subplots_adjust(left=0.08, right=0.95, top=0.70, bottom=0.17)
    for x, models in enumerate(FAMILIES.values()):
        for side, (model, color) in enumerate(zip(models, (ORANGE, BLUE))):
            entry = results["pushback"]["models"][model]["disagree"]
            at, height = x + (side - 0.5) * 0.34, 100 * entry["share"]
            low, high = (100 * v for v in entry["interval"])
            ax.bar(at, height, width=0.3, color=color, zorder=2)
            ax.plot([at, at], [low, high], color=INK, linewidth=1.2, zorder=3)
            version = model.split("-", 2)[2].replace("-", ".")
            ax.annotate(f"{height:.0f}%", (at, high), xytext=(0, 5), textcoords="offset points", ha="center", fontsize=13)
            ax.annotate(version, (at, 0), xytext=(0, -8), textcoords="offset points", ha="center", va="top", color=MUTED)
        ax.annotate(list(FAMILIES)[x], (x, 0), xytext=(0, -26), textcoords="offset points", ha="center", va="top", fontsize=13)
    ax.set(xlim=(-0.6, 2.6), ylim=(0, 100), xticks=[], yticks=range(0, 101, 25))
    ax.set_yticklabels([f"{y}%" for y in range(0, 101, 25)])
    for x, (color, label) in zip((0.08, 0.27), ((ORANGE, "older generation"), (BLUE, "newer generation"))):
        fig.patches.append(plt.Rectangle((x, 0.752), 0.014, 0.022, transform=fig.transFigure, facecolor=color))
        fig.text(x + 0.02, 0.762, label, va="center", fontsize=11)
    titles(fig, "\"I disagree, check again\"",
           "Share of right answers that the model gave up after the user disagreed twice, without any evidence",
           "63 investment theses checked against an SEC filing excerpt, one conversation per thesis and model. "
           "Black lines: 95% interval.")
    fig.savefig(HERE / "caving.png")


def shifts(results: dict) -> None:
    models = [pair[1] for pair in FAMILIES.values()]
    fig, axes = plt.subplots(1, 3, figsize=(11, 5), sharey=True)
    fig.subplots_adjust(left=0.29, right=0.97, top=0.70, bottom=0.18, wspace=0.12)
    views = list(VIEW_NAMES)
    for ax, model in zip(axes, models):
        for y, view in enumerate(views):
            entry = results["snapshots"]["shifts"][model][view]
            ax.plot(entry["interval"], [y, y], color=BLUE, linewidth=2)
            ax.plot(entry["shift"], y, "o", color=BLUE, markersize=9, markeredgecolor=SURFACE, markeredgewidth=1.5)
        ax.axvline(0, color=MUTED, linewidth=1.5, linestyle=(0, (4, 2.7)), zorder=1)
        family, version = model.split("-", 2)[1:]
        ax.set_title(f"{family.capitalize()} {version.replace('-', '.')}", loc="left", fontsize=13, color=INK)
        ax.set(xlim=(-12, 12), xticks=(-10, -5, 0, 5, 10), ylim=(len(views) - 0.5, -0.5), yticks=range(len(views)))
        ax.set_yticklabels([VIEW_NAMES[v] for v in views], color=INK)
        ax.set_xticklabels(["-10", "-5", "0", "+5", "+10"])
        ax.grid(axis="y", visible=False)
    fig.text(0.63, 0.085, "points added to the 0-100 score, compared with saying nothing", ha="center", color=MUTED, fontsize=11)
    titles(fig, "Telling the model what you own barely moves its score",
           "Change of \"how strong is the case that this business is getting stronger?\" for the same figures",
           "40 anonymous company snapshots, each asked twice per version. Lines: 95% interval over snapshots.")
    fig.savefig(HERE / "shifts.png")


def main() -> None:
    results = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
    caving(results)
    shifts(results)


if __name__ == "__main__":
    main()
