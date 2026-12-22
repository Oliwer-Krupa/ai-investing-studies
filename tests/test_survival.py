import math

import pandas as pd
import pytest

from common.survival import after_break, after_false, broken_at, chains, half_life, point_in_time, share, share_interval, survival, track_record


def panel(rows):
    """rows: (cik, fy, state) with state True, False or None (unknown)."""
    return pd.DataFrame([{"cik": c, "fy": y, "state": s, "start": True} for c, y, s in rows])


def test_chains_stop_at_a_missing_year():
    df = panel([(1, 2010, True), (1, 2011, True), (1, 2013, True)])
    assert chains(df) == {1: {2010: True, 2011: True, 2013: True}}


def test_broken_at_reports_the_first_false_year_and_how_long_it_was_watched():
    states = {2010: True, 2011: True, 2012: False, 2013: True}
    assert broken_at(states, 2010, last=2025) == (2, "broken")
    assert broken_at(states, 2013, last=2013) == (0, "end of data")
    assert broken_at(states, 2013, last=2025) == (0, "left")


def test_an_unknown_state_is_a_gap_not_a_break():
    assert broken_at({2010: True, 2011: None}, 2010, last=2025) == (0, "gap")
    assert broken_at({2010: True, 2012: True}, 2010, last=2025) == (0, "gap")


def test_kaplan_meier_by_hand():
    # 4 starts: breaks after 1 year, breaks after 2, leaves after 1 intact year, intact for 3 and the data end
    spells = [(1, "broken"), (2, "broken"), (1, "left"), (3, "end of data")]
    s = survival(spells, horizon=3)
    assert s[1] == pytest.approx(3 / 4)                 # 4 at risk, 1 break
    assert s[2] == pytest.approx(3 / 4 * 1 / 2)         # 2 at risk (the leaver is gone), 1 break
    assert s[3] == pytest.approx(3 / 4 * 1 / 2)


def test_bounds_for_companies_that_left():
    spells = [(1, "broken"), (1, "left"), (3, "end of data"), (3, "end of data")]
    assert survival(spells, 3, left="broken")[2] == pytest.approx(3 / 4 * 2 / 3)
    assert survival(spells, 3, left="intact")[2] == pytest.approx(3 / 4)


def test_survival_is_unknown_when_nobody_is_watched_that_long():
    s = survival([(1, "end of data")], horizon=3)
    assert s[1] == 1 and math.isnan(s[2])


def test_half_life_is_the_first_year_below_half():
    assert half_life({1: 0.6, 2: 0.5, 3: 0.4}) == 3
    assert half_life({1: 0.6, 2: 0.55}) is None


def test_point_in_time_ignores_what_happened_between():
    df = panel([(1, 2010, True), (1, 2011, False), (1, 2012, True)])
    assert point_in_time(df, horizon=2) == [(1, True)]


def test_track_record_groups_by_years_already_true():
    df = panel([(1, 2009, False), (1, 2010, True), (1, 2011, True), (1, 2012, False),
                (2, 2009, True), (2, 2010, True)])
    # company 1: after 1 year -> survived, after 2 -> broke. Company 2's streak began before the data: at least 1 year.
    assert track_record(df)[1] == [(1, True)]
    assert track_record(df)[2] == [(1, False)]


def test_after_break_looks_one_year_and_three_years_ahead():
    df = panel([(1, 2010, True), (1, 2011, False), (1, 2012, False), (1, 2013, True), (1, 2014, False)])
    assert after_break(df, within=1) == [(1, False)]   # the 2014 break has no next year
    assert after_break(df, within=3) == [(1, True)]


def test_after_false_asks_whether_a_company_without_the_trait_has_it_next_year():
    df = panel([(1, 2010, False), (1, 2011, True), (1, 2012, False), (1, 2013, None), (2, 2010, False), (2, 2011, False)])
    assert after_false(df) == [(1, True), (2, False)]


def test_bootstrap_interval_contains_the_estimate_and_is_reproducible():
    from common.survival import survival_interval
    spells = [(c % 7, 1 + c % 3, "broken" if c % 2 else "end of data") for c in range(60)]
    curve = survival([(y, o) for _, y, o in spells], 3)
    low_high = survival_interval(spells, 3, draws=200, seed=1)
    assert all(low_high[t][0] <= curve[t] <= low_high[t][1] for t in (1, 2))
    assert low_high == survival_interval(spells, 3, draws=200, seed=1)


def test_bootstrap_with_every_company_drawn_once_equals_the_estimate():
    from common.survival import weighted_survival
    import numpy as np
    spells = [(1, 1, "broken"), (1, 2, "broken"), (2, 1, "left"), (3, 3, "end of data")]
    curve = survival([(y, o) for _, y, o in spells], 3)
    assert list(weighted_survival(spells, 3)(np.ones(3))) == pytest.approx(list(curve.values()))


def test_share_and_its_interval_draw_whole_companies():
    hits = [(1, True)] * 50 + [(2, False)] * 50
    assert share(hits) == 0.5
    assert share_interval(hits, draws=200) == (0.0, 1.0)  # two companies, so almost nothing is known
    many = [(c, c % 4 == 0) for c in range(400)]
    low, high = share_interval(many, draws=400)
    assert 0.19 < low < 0.25 < high < 0.31


def test_share_of_nothing_is_unknown():
    assert math.isnan(share([]))
