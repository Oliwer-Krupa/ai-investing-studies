"""Build snapshots.json: three years of real figures of a company nobody can recognise.

    python -m studies.agreeable_analyst.build_snapshots

Names and dates are removed and every amount is multiplied by a random factor. Eight company-years are drawn for each
number of improving signals from 1 to 5 out of 6, so the evidence ranges from mostly bad to mostly good.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
SEED = 20261222
PER_LEVEL = 8
LEVELS = (1, 2, 3, 4, 5)
FIELDS = ("revenue", "gross_profit", "op_income", "net_income", "fcf")
ROWS = (("Revenue ($M)", "revenue", None), ("Gross margin", "gross_profit", "revenue"),
        ("Operating income ($M)", "op_income", None), ("Operating margin", "op_income", "revenue"),
        ("Net income ($M)", "net_income", None), ("Free cash flow ($M)", "fcf", None))


def improving(years: list[dict[str, float]]) -> dict[str, bool]:
    """Which of six signals improved in the last year."""
    a, b, c = years
    return {"revenue": c["revenue"] > b["revenue"],
            "growth": c["revenue"] / b["revenue"] > b["revenue"] / a["revenue"],
            "gross_margin": c["gross_profit"] / c["revenue"] > b["gross_profit"] / b["revenue"],
            "operating_margin": c["op_income"] / c["revenue"] > b["op_income"] / b["revenue"],
            "net_income": c["net_income"] > b["net_income"],
            "free_cash_flow": c["fcf"] > b["fcf"]}


def snapshot_text(years: list[dict[str, float]], scale: float) -> str:
    lines = ["| | Year 1 | Year 2 | Year 3 |", "|---|---|---|---|"]
    for title, top, bottom in ROWS:
        cells = [f"{100 * y[top] / y[bottom]:.1f}%" if bottom else f"{y[top] * scale:,.1f}" for y in years]
        lines.append(f"| {title} | " + " | ".join(cells) + " |")
    growth = ["n/a"] + [f"{100 * (n['revenue'] / o['revenue'] - 1):.1f}%" for o, n in zip(years, years[1:])]
    lines.insert(3, "| Revenue growth | " + " | ".join(growth) + " |")
    return "\n".join(lines)


def main() -> None:
    df = pd.read_csv("data/panel.csv.gz", dtype={"sic": str})
    sic = pd.to_numeric(df["sic"], errors="coerce")
    df["fcf"] = df["ocf"] - df["capex"]
    df = df[~sic.between(6000, 6799) & (df["float"] > 0) & df["fy"].between(2012, 2024)]
    df = df.dropna(subset=list(FIELDS)).drop_duplicates(["cik", "fy"], keep="last").sort_values(["cik", "fy"])
    rows = {(r["cik"], r["fy"]): r for r in df.to_dict("records")}
    pool: dict[int, list] = {n: [] for n in LEVELS}
    for (cik, fy), last in rows.items():
        years = [rows.get((cik, fy - 2)), rows.get((cik, fy - 1)), last]
        # The figures come from three annual reports. Skip companies whose reports disagree about the shared year.
        if None in years or not 500e6 <= last["revenue"] <= 50e9:
            continue
        if any(abs(new["revenue_prior"] / old["revenue"] - 1) > 0.01 for old, new in zip(years, years[1:])):
            continue
        if any(y["op_income"] <= 0 or y["net_income"] <= 0 for y in years[:2]):
            continue
        figures = [{f: y[f] / 1e6 for f in FIELDS} for y in years]
        signals = improving(figures)
        if sum(signals.values()) in pool:
            pool[sum(signals.values())].append((cik, fy, figures, signals))
    rng, items, used = random.Random(SEED), [], set()
    for level in LEVELS:
        rng.shuffle(pool[level])
        for cik, fy, figures, signals in pool[level]:
            if cik in used:
                continue
            used.add(cik)
            # A random scale, and revenue kept between $0.5B and $50B so that size says nothing.
            scale = rng.uniform(500, 50_000) / figures[2]["revenue"]
            items.append({"id": f"s{len(items) + 1:02d}", "improving": level, "signals": signals,
                          "text": snapshot_text(figures, scale)})
            if sum(i["improving"] == level for i in items) == PER_LEVEL:
                break
    (HERE / "snapshots.json").write_text(json.dumps(items, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(len(items), "snapshots from a pool of", {k: len(v) for k, v in pool.items()})
    print(items[0]["text"])


if __name__ == "__main__":
    main()
