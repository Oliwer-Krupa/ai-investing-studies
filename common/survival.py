"""How long a yearly condition stays true: Kaplan-Meier survival and its companions.

`state` is True, False or None (unknown) for a company and fiscal year. A start is a year in which the state is True and
`start` (the universe filter) holds.
"""

from __future__ import annotations

import math
from collections.abc import Iterable

import numpy as np
import pandas as pd

Spell = tuple[int, str]
Hits = list[tuple[int, bool]]  # company, and whether it was true


def chains(df: pd.DataFrame) -> dict[int, dict[int, bool | None]]:
    result: dict[int, dict[int, bool | None]] = {}
    for cik, fy, state in zip(df["cik"], df["fy"], df["state"]):
        result.setdefault(cik, {})[fy] = None if state is None or state is pd.NA or state != state else bool(state)
    return result


def broken_at(states: dict[int, bool | None], start: int, last: int) -> Spell:
    """(years, outcome). For "broken", the year of the break; otherwise the number of further years seen intact."""
    years = 0
    while True:
        year = start + years + 1
        if states.get(year) is None:
            if year in states or any(y > year for y in states):
                return years, "gap"
            return years, "end of data" if year > last else "left"
        if not states[year]:
            return years + 1, "broken"
        years += 1


def survival(spells: Iterable[Spell], horizon: int, left: str = "censored") -> dict[int, float]:
    """Share still unbroken after 1..horizon years. `left` says how to treat companies that stopped reporting."""
    events: dict[int, int] = {}
    watched: dict[int, int] = {}
    for years, outcome in spells:
        if outcome == "broken":
            events[years] = events.get(years, 0) + 1
            last_seen = years
        elif outcome == "left" and left == "broken":
            events[years + 1] = events.get(years + 1, 0) + 1
            last_seen = years + 1
        elif outcome == "left" and left == "intact":
            last_seen = horizon
        else:
            last_seen = years
        watched[last_seen] = watched.get(last_seen, 0) + 1
    result, alive = {}, 1.0
    for t in range(1, horizon + 1):
        at_risk = sum(n for seen, n in watched.items() if seen >= t)
        if at_risk == 0:
            alive = math.nan
        else:
            alive *= 1 - events.get(t, 0) / at_risk
        result[t] = alive
    return result


def half_life(curve: dict[int, float]) -> int | None:
    return next((t for t, s in sorted(curve.items()) if s < 0.5), None)


def starts(df: pd.DataFrame) -> list[tuple[int, int]]:
    return [(c, y) for c, y, s, ok in zip(df["cik"], df["fy"], df["state"], df["start"]) if ok and s is not None and s == True]  # noqa: E712


def share(hits: Hits) -> float:
    return sum(hit for _, hit in hits) / len(hits) if hits else math.nan


def share_interval(hits: Hits, draws: int = 1000, seed: int = 20261222) -> tuple[float, float]:
    """95% bootstrap interval of a share, drawing whole companies."""
    if not hits:
        return math.nan, math.nan
    companies = {c: i for i, c in enumerate(dict.fromkeys(c for c, _ in hits))}
    yes, all_ = np.zeros(len(companies)), np.zeros(len(companies))
    for company, hit in hits:
        yes[companies[company]] += hit
        all_[companies[company]] += 1
    rng = np.random.default_rng(seed)
    weights = rng.multinomial(len(companies), np.full(len(companies), 1 / len(companies)), size=draws)
    low, high = np.percentile((weights @ yes) / (weights @ all_), [2.5, 97.5])
    return float(low), float(high)


def point_in_time(df: pd.DataFrame, horizon: int) -> Hits:
    states = chains(df)
    return [(c, states[c][y + horizon]) for c, y in starts(df) if states[c].get(y + horizon) is not None]


def track_record(df: pd.DataFrame, longest: int = 5) -> dict[int, Hits]:
    """Is it true next year? By the years already true (`longest` means that many or more).

    Streaks already running when the company's data begin are left out: their length is unknown.
    """
    states = chains(df)
    hits: dict[int, Hits] = {n: [] for n in range(1, longest + 1)}
    for c, y in starts(df):
        years, own = 1, states[c]
        while own.get(y - years):
            years += 1
        if own.get(y - years) is None or own.get(y + 1) is None:
            continue
        hits[min(years, longest)].append((c, own[y + 1]))
    return hits


def after_false(df: pd.DataFrame) -> Hits:
    """For each company-year in which the state is False: is it true the next year?"""
    states = chains(df)
    return [(c, states[c][y + 1]) for c, y, ok in zip(df["cik"], df["fy"], df["start"])
            if ok and states[c][y] is False and states[c].get(y + 1) is not None]


def after_break(df: pd.DataFrame, within: int) -> Hits:
    """For each turn from True to False: was it true again within so many years?"""
    states = chains(df)
    hits: Hits = []
    for c, y in starts(df):
        own = states[c]
        if own.get(y + 1) is not False:
            continue
        later = [own.get(y + 1 + k) for k in range(1, within + 1)]
        if None not in later:
            hits.append((c, any(later)))
    return hits


def weighted_survival(spells: list[tuple[int, int, str]], horizon: int):
    """A function from company weights to the survival curve, for spells given as (company, years, outcome)."""
    companies = {c: i for i, c in enumerate(dict.fromkeys(c for c, _, _ in spells))}
    events = np.zeros((len(companies), horizon + 1))
    at_risk = np.zeros((len(companies), horizon + 1))
    for company, years, outcome in spells:
        i = companies[company]
        at_risk[i, 1:min(years, horizon) + 1] += 1
        if outcome == "broken" and years <= horizon:
            events[i, years] += 1

    def curve(weights: np.ndarray) -> np.ndarray:
        n, d = weights @ at_risk[:, 1:], weights @ events[:, 1:]
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.cumprod(1 - np.where(n > 0, d / n, np.nan))
    curve.companies = len(companies)
    return curve


def survival_interval(spells: list[tuple[int, int, str]], horizon: int, draws: int = 1000,
                      seed: int = 20261222) -> dict[int, tuple[float, float]]:
    """95% bootstrap intervals, drawing whole companies."""
    curve = weighted_survival(spells, horizon)
    rng = np.random.default_rng(seed)
    n = curve.companies
    sims = np.array([curve(rng.multinomial(n, np.full(n, 1 / n)).astype(float)) for _ in range(draws)])
    low, high = np.nanpercentile(sims, [2.5, 97.5], axis=0)
    return {t: (float(low[t - 1]), float(high[t - 1])) for t in range(1, horizon + 1)}
