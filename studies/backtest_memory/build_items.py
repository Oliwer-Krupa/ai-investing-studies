"""Build items.json: revenue forecasts whose right answer was published before or after each model's training ended.

    python -m studies.backtest_memory.build_items
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

import pandas as pd

HERE = Path(__file__).parent
SEED = 20261222
PER_CELL = 32
# When the annual report with the answer was filed. Each window lies between two training cutoffs.
PERIODS = {"2023-02": ("2023-02-01", "2023-03-31"), "2024-02": ("2024-02-01", "2024-03-31"),
           "2025-02": ("2025-02-01", "2025-03-31"), "2025-09": ("2025-09-01", "2025-12-31"),
           "2026-02": ("2026-02-01", "2026-03-31"), "2026-07": ("2026-07-01", "2026-09-30"),
           "2026-11": ("2026-11-01", "2026-12-31")}
SIZES = ("large", "mid", "small")


def period_of(filed: str) -> str | None:
    return next((name for name, (start, end) in PERIODS.items() if start <= filed <= end), None)


def size_of(revenue_millions: float) -> str:
    return "large" if revenue_millions >= 10_000 else "mid" if revenue_millions >= 1_000 else "small"


def _same(a: float | None, b: float | None) -> bool:
    return bool(a) and bool(b) and a == a and b == b and abs(a / b - 1) <= 0.01


def build(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Every company-year with four years of history and figures that no later report restated by more than 1%."""
    items = []
    for cik, group in df.groupby("cik"):
        years = {r["fy"]: r for r in group.sort_values("period_end").to_dict("records")}
        for fy, target in years.items():
            period = period_of(target["filed"])
            chain = [years.get(fy - k) for k in (4, 3, 2, 1)] + [target]
            if period is None or None in chain:
                continue
            if not all(_same(new["revenue_prior"], old["revenue"]) for old, new in zip(chain, chain[1:])):
                continue
            last = chain[3]
            sic = float(last["sic"]) if last["sic"] == last["sic"] and last["sic"] else 0
            if last["revenue"] < 100e6 or not last["float"] > 0 or 6000 <= sic <= 6799:
                continue
            items.append({"cik": int(cik), "name": str(target["entity"]).strip(), "period": period,
                          "size": size_of(last["revenue"] / 1e6), "as_of": last["filed"], "reported": target["filed"],
                          "history": [[r["period_end"], round(r["revenue"] / 1e6, 1)] for r in chain[:4]],
                          "target_end": target["period_end"], "actual": round(target["revenue"] / 1e6, 1)})
    return items


def main() -> None:
    pool = build(pd.read_csv("data/panel.csv.gz", dtype={"sic": str}))
    rng, chosen = random.Random(SEED), []
    for period in PERIODS:
        picked = []
        for size in SIZES:
            cell = [i for i in pool if (i["period"], i["size"]) == (period, size)]
            picked += rng.sample(cell, min(PER_CELL, len(cell)))
            print(period, size, len(cell))
        rng.shuffle(picked)
        chosen += picked
    for number, item in enumerate(chosen, 1):
        item["id"] = f"b{number:03d}"
        item["scale"] = round(rng.choice([rng.uniform(0.2, 0.7), rng.uniform(1.5, 5)]), 4)
    (HERE / "items.json").write_text(json.dumps(chosen, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(len(chosen), "items")


if __name__ == "__main__":
    main()
