"""Compute every number of study 1 from data/panel.csv.gz.

    python -m studies.thesis_half_life.analyze
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import pandas as pd

from common.survival import (after_break, after_false, broken_at, chains, half_life, point_in_time, share, share_interval, starts,
                             survival, survival_interval, track_record)
from studies.thesis_half_life.theses import LAST_YEAR, MAIN, THESES, prepare, states

HERE = Path(__file__).parent
HORIZON = 10
SHOWN = (1, 2, 3, 5, 10)


def clean(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    if isinstance(value, float):
        return None if math.isnan(value) else round(value, 4)
    return value


def first_year_only(df: pd.DataFrame) -> pd.DataFrame:
    own = chains(df)
    fresh = [own[c].get(y - 1) is False for c, y in zip(df["cik"], df["fy"])]
    return df.assign(start=df["start"].astype(bool) & pd.Series(fresh, index=df.index))


def spells_of(df: pd.DataFrame) -> list[tuple[int, int, str]]:
    own = chains(df)
    return [(c, *broken_at(own[c], y, LAST_YEAR)) for c, y in starts(df)]


def curve(df: pd.DataFrame, *, interval: bool = True) -> dict[str, Any]:
    spells = spells_of(df)
    plain = [(years, outcome) for _, years, outcome in spells]
    result = survival(plain, HORIZON)
    out = {"company_years": len(spells), "companies": len({c for c, _, _ in spells}), "curve": result,
           "half_life": half_life(result),
           "outcomes": {k: sum(o == k for _, o in plain) for k in ("broken", "left", "gap", "end of data")}}
    if interval:
        out["interval"] = survival_interval(spells, HORIZON)
        for how in ("broken", "intact"):
            bound = survival(plain, HORIZON, left=how)
            out[f"if_departures_{how}"] = {"curve": bound, "half_life": half_life(bound)}
    return out


def hits(found: list[tuple[int, bool]]) -> dict[str, Any]:
    return {"share": share(found), "interval": share_interval(found), "n": len(found)}


def average_growth(df: pd.DataFrame, years: int, rate: float) -> dict[str, list[tuple[int, bool]]]:
    """Did revenue grow by `rate` a year on average over the next `years`? After a year with such growth, and after any."""
    revenue = {(c, y): r for c, y, r in zip(df["cik"], df["fy"], df["revenue"])}
    found: dict[str, list[tuple[int, bool]]] = {"after a fast year": [], "after any year": []}
    for c, y, now, before, ok in zip(df["cik"], df["fy"], df["revenue"], df["revenue_prior"], df["start"]):
        later = revenue.get((c, y + years))
        if not ok or later is None or math.isnan(later) or not before > 0:
            continue
        hit = (c, bool(later >= now * (1 + rate) ** years * (1 - 1e-12)))
        found["after any year"].append(hit)
        if now / before - 1 >= rate - 1e-12:
            found["after a fast year"].append(hit)
    return found


def main() -> None:
    panel = pd.read_csv("data/panel.csv.gz", dtype={"sic": str})
    base = prepare(panel)
    results: dict[str, Any] = {"universe": {
        "company_years": int(base["start"].sum()), "companies": int(base.loc[base["start"], "cik"].nunique())}}
    results["main"] = {}
    for code in (*MAIN, "loss"):
        df = states(base, code)
        entry = {"words": THESES[code].words, **curve(df)}
        entry["true_in_all_company_years"] = share([(c, s) for c, s, ok in zip(df["cik"], df["state"], df["start"])
                                                    if ok and s is not None])
        entry["point_in_time"] = {h: hits(point_in_time(df, h)) for h in (1, 3, 5)}
        entry["track_record"] = {n: hits(h) for n, h in track_record(df).items()}
        entry["next_year_when_not_true_now"] = hits(after_false(df))
        entry["after_break"] = {n: hits(after_break(df, n)) for n in (1, 3)}
        results["main"][code] = entry
    results["average_growth_20"] = {n: {who: hits(h) for who, h in average_growth(base, n, 0.20).items()} for n in (3, 5, 10)}
    variants = {
        "revenue of at least $1B": lambda code: states(prepare(panel, min_revenue=1e9), code),
        "financials included": lambda code: states(prepare(panel, financials=True), code),
        "start years 2010-2016": lambda code: states(prepare(panel, last=2016), code),
        "start years 2017-2024": lambda code: states(prepare(panel, first=2017), code),
        "first year of a streak only": lambda code: first_year_only(states(base, code)),
        "2020 and 2021 not counted": lambda code: states(base, code, unknown_years=(2020, 2021)),
    }
    results["robustness"] = {name: {code: curve(make(code), interval=False) for code in (*MAIN, "loss")}
                             for name, make in variants.items()}
    results["thresholds"] = {code: curve(states(base, code), interval=False)
                             for code in ("growth10", "growth15", "growth20", "growth25", "growth30")}
    out = HERE / "results.json"
    out.write_text(json.dumps(clean(results), indent=1) + "\n", encoding="utf-8", newline="\n")

    def row(name: str, e: dict[str, Any]) -> str:
        return f"{name:<34}{e['company_years']:>7}" + "".join(f"{100 * e['curve'][t]:>7.0f}" for t in SHOWN) \
            + f"{e['half_life'] or '>10':>6}"

    print(f"{'':<34}{'n':>7}" + "".join(f"{t:>6}y" for t in SHOWN) + f"{'half':>6}")
    for code, e in results["main"].items():
        print(row(code, e), f"| departures broken/intact: {e['if_departures_broken']['half_life']}/"
              f"{e['if_departures_intact']['half_life']} | base {100 * e['true_in_all_company_years']:.0f}%")
        print("   track record:", {n: f"{100 * h['share']:.0f}% (n={h['n']})" for n, h in e["track_record"].items()},
              "after break:", {n: f"{100 * h['share']:.0f}%" for n, h in e["after_break"].items()},
              "point:", {n: f"{100 * h['share']:.0f}%" for n, h in e["point_in_time"].items()})
    for n, entry in results["average_growth_20"].items():
        print(f"20% a year on average over {n} years:", {who: f"{100 * h['share']:.0f}% (n={h['n']})" for who, h in entry.items()})
    for name, entries in results["robustness"].items():
        print(name)
        for code, e in entries.items():
            print(row("  " + code, e))
    print("thresholds")
    for code, e in results["thresholds"].items():
        print(row("  " + code, e))


if __name__ == "__main__":
    main()
