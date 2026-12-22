"""A wider table than the report's: how often a condition stays true, for ten metrics at whole-percent thresholds.

    python -m studies.thesis_half_life.base_rates

Same companies, years and rules as the report. For each metric the thresholds go up until too few companies meet them or the
five-year figure gets too uncertain. thesis-keeper ships the result and shows it next to a saved thesis.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import pandas as pd

from common.survival import broken_at, chains, share, starts, survival, survival_interval, track_record
from studies.thesis_half_life.analyze import clean
from studies.thesis_half_life.theses import FIRST_START, LAST_YEAR, prepare, state_frame

HERE = Path(__file__).parent
YEARS = (1, 3, 5)
MIN_ROWS, MIN_COMPANIES, MIN_FRESH = 500, 200, 200
MARGIN = 0.10  # the 95% interval of the five-year figure may be at most twice this wide
_EPS = 1e-12


def _ratio(top: str, bottom: str = "revenue") -> Callable[[pd.DataFrame], pd.Series]:
    return lambda df: df[top] / df[bottom].where(df[bottom] > 0)


def _change(top: str) -> Callable[[pd.DataFrame], pd.Series]:
    return lambda df: _ratio(top)(df) - _ratio(f"{top}_prior", "revenue_prior")(df)


# Metric ids are those of thesis-keeper. The number is the highest threshold to try, in percent; 0 means "above zero" only.
METRICS: dict[str, tuple[Callable[[pd.DataFrame], pd.Series], int]] = {
    "revenue_growth": (lambda df: _ratio("revenue", "revenue_prior")(df) - 1, 50),
    "gross_margin": (_ratio("gross_profit"), 95),
    "operating_margin": (_ratio("op_income"), 95),
    "net_margin": (_ratio("net_income"), 95),
    "gross_margin_change": (_change("gross_profit"), 0),
    "operating_margin_change": (_change("op_income"), 0),
    "net_margin_change": (_change("net_income"), 0),
    "operating_cash_flow": (lambda df: df["ocf"], 0),
    "free_cash_flow": (lambda df: df["ocf"] - df["capex"], 0),
    "fcf_margin": (lambda df: (df["ocf"] - df["capex"]) / df["revenue"].where(df["revenue"] > 0), 95),
}


def row(base: pd.DataFrame, metric: str, percent: int) -> dict[str, Any]:
    value, _ = METRICS[metric]
    df = state_frame(base, value(base), (lambda v: v >= percent / 100 - _EPS) if percent else (lambda v: v > _EPS))
    own, begun = chains(df), starts(df)
    spells = [(c, *broken_at(own[c], y, LAST_YEAR)) for c, y in begun]
    curve = survival([(years, outcome) for _, years, outcome in spells], max(YEARS))
    fresh = track_record(df)[1]
    known = [s for s, ok in zip(df["state"], df["start"]) if ok and s is not None]
    return clean({"next": {n: curve[n] for n in YEARS}, "interval_5": survival_interval(spells, max(YEARS), draws=500)[max(YEARS)],
                  "fresh": {"next": share(fresh), "n": len(fresh)},
                  "any_year": sum(known) / len(known), "n": len(begun), "companies": len({c for c, _ in begun})})


def rows(metric: str) -> dict[str, dict[str, Any]]:
    """From zero up, until too few companies meet the condition or the five-year figure gets too uncertain."""
    base = prepare(pd.read_csv("data/panel.csv.gz", dtype={"sic": str}))
    found = {}
    for percent in range(METRICS[metric][1] + 1):
        entry = row(base, metric, percent)
        low, high = entry["interval_5"]
        if entry["n"] < MIN_ROWS or entry["companies"] < MIN_COMPANIES or high - low > 2 * MARGIN:
            break
        if entry["fresh"]["n"] < MIN_FRESH:
            entry["fresh"] = None
        found[str(percent)] = entry
    return found


def main() -> None:
    base = prepare(pd.read_csv("data/panel.csv.gz", dtype={"sic": str}))
    with ProcessPoolExecutor(max_workers=4) as pool:
        table = dict(zip(METRICS, pool.map(rows, METRICS)))
    begun = base[base["start"]]
    coverage = {metric: round(float(value(begun).notna().mean()), 4) for metric, (value, _) in METRICS.items()}
    out = {"about": {"companies": int(base.loc[base["start"], "cik"].nunique()), "first_year": FIRST_START, "last_year": LAST_YEAR,
                     "min_revenue_usd": 100_000_000, "coverage": coverage}, "metrics": table}
    (HERE / "base_rates.json").write_text(json.dumps(out, separators=(",", ":")).replace('},"', '},\n"') + "\n", encoding="utf-8",
                                          newline="\n")
    for metric, entries in table.items():
        print(f"{metric:<26}{len(entries):>4} thresholds, up to {list(entries)[-1]}%")


if __name__ == "__main__":
    main()
