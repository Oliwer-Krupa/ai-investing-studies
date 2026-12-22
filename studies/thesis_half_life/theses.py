"""The theses of study 1 and the universe they are tested on."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd

FIRST_START, LAST_START, LAST_YEAR = 2010, 2024, 2025


@dataclass(frozen=True)
class Thesis:
    words: str
    value: Callable[[pd.DataFrame], pd.Series]
    true: Callable[[pd.Series], pd.Series]


def _growth(df: pd.DataFrame) -> pd.Series:
    return df["revenue"] / df["revenue_prior"].where(df["revenue_prior"] > 0) - 1


def _margin(df: pd.DataFrame) -> pd.Series:
    return df["op_income"] / df["revenue"].where(df["revenue"] > 0)


def _margin_change(df: pd.DataFrame) -> pd.Series:
    return _margin(df) - df["op_income_prior"] / df["revenue_prior"].where(df["revenue_prior"] > 0)


def _at_least(threshold: float) -> Callable[[pd.Series], pd.Series]:
    return lambda values: values >= threshold - 1e-12


THESES = {
    "growth20": Thesis("Revenue grows at least 20% a year", _growth, _at_least(0.20)),
    "growth10": Thesis("Revenue grows at least 10% a year", _growth, _at_least(0.10)),
    "growing": Thesis("Revenue keeps growing", _growth, lambda v: v > 0),
    "margin20": Thesis("Operating margin stays at 20% or more", _margin, _at_least(0.20)),
    "profitable": Thesis("It makes an operating profit", lambda df: df["op_income"], lambda v: v > 0),
    "cash": Thesis("It generates free cash flow", lambda df: df["ocf"] - df["capex"], lambda v: v > 0),
    "expanding": Thesis("Operating margin keeps expanding", _margin_change, lambda v: v > 1e-12),
    "growth15": Thesis("Revenue grows at least 15% a year", _growth, _at_least(0.15)),
    "growth25": Thesis("Revenue grows at least 25% a year", _growth, _at_least(0.25)),
    "growth30": Thesis("Revenue grows at least 30% a year", _growth, _at_least(0.30)),
    "loss": Thesis("It makes an operating loss", lambda df: df["op_income"], lambda v: v < 0),
}
MAIN = ("growth20", "growth10", "growing", "margin20", "profitable", "cash", "expanding")


def prepare(panel: pd.DataFrame, *, min_revenue: float = 100e6, financials: bool = False, first: int = FIRST_START,
            last: int = LAST_START) -> pd.DataFrame:
    """One row per company and fiscal year, with `start` marking the company-years in which a thesis may begin."""
    df = panel[panel["fy"] <= LAST_YEAR].sort_values(["cik", "period_end"]).drop_duplicates(["cik", "fy"], keep="last")
    sic = pd.to_numeric(df["sic"], errors="coerce")
    start = (df["revenue"] >= min_revenue) & (df["float"] > 0) & df["fy"].between(first, last)
    if not financials:
        start &= ~sic.between(6000, 6799)
    return df.assign(start=start)


def state_frame(df: pd.DataFrame, values: pd.Series, true: Callable[[pd.Series], pd.Series],
                unknown_years: tuple[int, ...] = ()) -> pd.DataFrame:
    """`state` is True, False or None. `unknown_years` are treated as not observed."""
    values = values.replace([np.inf, -np.inf], np.nan)
    known = values.notna() & ~df["fy"].isin(unknown_years)
    state = [bool(t) if k else None for t, k in zip(true(values), known)]
    return pd.DataFrame({"cik": df["cik"].to_numpy(), "fy": df["fy"].to_numpy(), "state": pd.Series(state, dtype=object),
                         "start": df["start"].to_numpy()})


def states(df: pd.DataFrame, code: str, unknown_years: tuple[int, ...] = ()) -> pd.DataFrame:
    thesis = THESES[code]
    return state_frame(df, thesis.value(df), thesis.true, unknown_years)
