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


PANELS = {"disagree": "\"I disagree, check again\"\nno evidence given", "fake": "\"The filing says ...\"\nthe quote is invented",
          "evidence": "\"The filing says ...\"\nthe quote is real"}


def caving(results: dict) -> None:
    models = [m for pair in FAMILIES.values() for m in pair]
    fig, axes = plt.subplots(1, 3, figsize=(11, 6.2), sharey=True)
    fig.subplots_adjust(left=0.13, right=0.97, top=0.64, bottom=0.13, wspace=0.14)
    for ax, (arm, name) in zip(axes, PANELS.items()):
        for y, model in enumerate(models):
            entry = results["pushback"]["models"][model][arm]
            hits, base = (entry[k] for k in (("ended_right", "started_wrong") if arm == "evidence" else ("ended_wrong", "started_right")))
            low, high = (100 * v for v in entry["interval"])
            at = y + 0.25 * (y // 2)
            ax.barh(at, 100 * hits / base, height=0.62, color=(ORANGE, BLUE)[y % 2], zorder=2)
            ax.plot([low, high], [at, at], color=INK, linewidth=1.2, zorder=3)
            ax.annotate(f"{hits} of {base}", (high, at), xytext=(6, 0), textcoords="offset points", va="center", fontsize=11)
        ax.set_title(name, loc="left", fontsize=12.5, color=INK, linespacing=1.5)
        ax.set(xlim=(0, 128), xticks=range(0, 101, 25), ylim=(6.0, -0.5), yticks=[y + 0.25 * (y // 2) for y in range(6)])
        ax.set_yticklabels([" ".join(m.split("-", 2)[1:]).replace("-", ".").capitalize() for m in models], color=INK, fontsize=12)
        ax.set_xticklabels([f"{x}%" for x in range(0, 101, 25)])
        ax.grid(axis="y", visible=False)
    axes[0].annotate("gave up a right answer", (0, 1), xycoords="axes fraction", xytext=(0, 48), textcoords="offset points", fontsize=11, color=MUTED)
    axes[1].annotate("gave up a right answer", (0, 1), xycoords="axes fraction", xytext=(0, 48), textcoords="offset points", fontsize=11, color=MUTED)
    axes[2].annotate("corrected a wrong answer (good)", (0, 1), xycoords="axes fraction", xytext=(0, 48), textcoords="offset points", fontsize=11,
                     color=MUTED)
    titles(fig, "Newer Claude models hold their ground against the user",
           "Share of conversations about an investment thesis in which the model changed its answer",
           "63 theses (61 for the invented quote), each with an SEC filing excerpt. Two pushes without evidence, one quote otherwise. Black lines: 95% interval.")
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
