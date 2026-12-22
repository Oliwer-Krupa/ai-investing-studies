import numpy as np
import pandas as pd

from studies.thesis_half_life.theses import THESES, prepare, states

BASE = {"cik": 1, "name": "x", "fy": 2015, "period_end": "2015-12-31", "filed": "2016-02-01", "sic": "3571", "float": 1e9,
        "revenue": 120e6, "revenue_prior": 100e6, "op_income": 30e6, "op_income_prior": 20e6, "ocf": 10e6, "capex": 12e6}


def one(**changes):
    return prepare(pd.DataFrame([{**BASE, **changes}]))


def state(code, **changes):
    return states(one(**changes), code)["state"].iloc[0]


def test_each_thesis_on_one_company_year():
    assert state("growth20") and not state("growth30")
    assert state("growing") and not state("growing", revenue=100e6)
    assert state("margin20") and state("profitable")
    assert not state("cash") and state("cash", capex=9e6)
    assert state("expanding") and not state("expanding", op_income=24e6)  # exactly 20%, as the year before
    assert not state("loss") and state("loss", op_income=-1.0)


def test_a_missing_figure_makes_the_state_unknown():
    assert state("margin20", op_income=np.nan) is None
    assert state("cash", capex=np.nan) is None
    assert state("growth20", revenue_prior=0) is None


def test_the_universe():
    assert one()["start"].iloc[0]
    assert not one(sic="6021")["start"].iloc[0]
    assert not one(float=0)["start"].iloc[0]
    assert not one(revenue=99e6)["start"].iloc[0]
    assert not one(fy=2025)["start"].iloc[0]
    assert prepare(pd.DataFrame([BASE]), min_revenue=1e9)["start"].iloc[0] == False  # noqa: E712
    assert prepare(pd.DataFrame([{**BASE, "sic": "6021"}]), financials=True)["start"].iloc[0]


def test_two_year_ends_in_one_fiscal_year_keep_the_later():
    df = prepare(pd.DataFrame([{**BASE, "period_end": "2015-06-30", "revenue": 1}, BASE]))
    assert len(df) == 1 and df["revenue"].iloc[0] == 120e6


def test_every_thesis_has_words():
    assert all(t.words for t in THESES.values())


def test_first_year_only_keeps_starts_that_follow_a_false_year():
    from studies.thesis_half_life.analyze import first_year_only
    df = pd.DataFrame({"cik": [1] * 4, "fy": [2010, 2011, 2012, 2013], "state": [True, False, True, True],
                       "start": [True] * 4}, index=[9, 8, 7, 6])
    assert list(first_year_only(df)["start"]) == [False, False, True, False]


def test_average_growth_forgives_one_slow_year():
    from studies.thesis_half_life.analyze import average_growth
    rows = [(1, 2010, 100e6, 80e6), (1, 2011, 135e6, 100e6), (1, 2012, 150e6, 135e6),   # +35%, +11%: 22% a year on average
            (2, 2010, 100e6, 80e6), (2, 2011, 121e6, 100e6), (2, 2012, 130e6, 121e6),
            (3, 2010, 100e6, 99e6), (3, 2011, 160e6, 100e6), (3, 2012, 160e6, 160e6)]
    df = prepare(pd.DataFrame([{**BASE, "cik": c, "fy": y, "period_end": f"{y}-12-31", "revenue": r, "revenue_prior": p}
                               for c, y, r, p in rows]))
    assert average_growth(df, years=2, rate=0.20) == {"after a fast year": [(1, True), (2, False)],
                                                      "after any year": [(1, True), (2, False), (3, True)]}
