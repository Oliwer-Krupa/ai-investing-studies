"""The table of base rates that thesis-keeper ships: one row per metric and whole-percent threshold."""

import json
from pathlib import Path

import pandas as pd
import pytest

from studies.thesis_half_life import base_rates
from studies.thesis_half_life.theses import prepare
from studies.thesis_half_life.verify_sample import find_line

ROOT = Path(__file__).resolve().parents[1]
TABLE = json.loads((ROOT / "studies/thesis_half_life/base_rates.json").read_text(encoding="utf-8"))
RESULTS = json.loads((ROOT / "studies/thesis_half_life/results.json").read_text(encoding="utf-8"))


def _panel(revenues: dict[int, list[float]]) -> pd.DataFrame:
    rows = []
    for cik, values in revenues.items():
        for i in range(1, len(values)):
            rows.append({"cik": cik, "fy": 2010 + i, "period_end": f"{2010 + i}-12-31", "sic": "3571", "float": 1e9,
                         "revenue": values[i] * 1e6, "revenue_prior": values[i - 1] * 1e6})
    return pd.DataFrame(rows)


@pytest.mark.filterwarnings("ignore:All-NaN slice")  # nobody in this tiny panel is seen for five years
def test_a_row_counts_companies_that_meet_the_condition_and_then_keep_meeting_it():
    # Company 1 grows 20%, 20%, 0%; company 2 grows 0%, 20%, 20%.
    base = prepare(_panel({1: [200, 240, 288, 288], 2: [200, 200, 240, 288]}))
    row = base_rates.row(base, "revenue_growth", 20)
    assert row["n"] == 4 and row["companies"] == 2
    assert row["next"]["1"] == pytest.approx(2 / 3, abs=1e-4)  # three were seen a year later, two still grew
    assert row["fresh"] == {"next": 1.0, "n": 1}  # company 2, whose year before is known to have missed it
    assert row["any_year"] == pytest.approx(4 / 6, abs=1e-4)


@pytest.mark.parametrize(("metric", "percent", "code"), [
    ("revenue_growth", 0, "growing"), ("revenue_growth", 10, "growth10"), ("revenue_growth", 20, "growth20"),
    ("operating_margin", 0, "profitable"), ("operating_margin", 20, "margin20"),
    ("operating_margin_change", 0, "expanding"), ("free_cash_flow", 0, "cash")])
def test_the_table_repeats_the_published_numbers(metric, percent, code):
    row, published = TABLE["metrics"][metric][str(percent)], RESULTS["main"][code]
    # Not exact for an operating profit: a company whose revenue later falls to zero has a profit or loss but no margin.
    assert row["next"] == pytest.approx({n: published["curve"][n] for n in ("1", "3", "5")}, abs=0.001)
    assert row["fresh"]["next"] == pytest.approx(published["track_record"]["1"]["share"], abs=0.003)
    assert row["n"] == published["company_years"] and row["any_year"] == published["true_in_all_company_years"]


def test_rows_rest_on_enough_companies():
    rows = [r for metric in TABLE["metrics"].values() for r in metric.values()]
    assert len(rows) > 150 and TABLE["about"]["companies"] == RESULTS["universe"]["companies"]
    assert all(r["n"] >= base_rates.MIN_ROWS and r["companies"] >= base_rates.MIN_COMPANIES for r in rows)
    assert all(r["fresh"] is None or r["fresh"]["n"] >= base_rates.MIN_FRESH for r in rows)
    assert all(1 >= r["next"]["1"] >= r["next"]["3"] >= r["next"]["5"] >= 0 for r in rows)


def test_five_year_figures_are_precise_enough_to_print():
    """At high thresholds few companies are left after five years; a metric's rows end before the figure becomes a guess."""
    for metric, rows in TABLE["metrics"].items():
        for percent, r in rows.items():
            low, high = r["interval_5"]
            assert low <= r["next"]["5"] <= high and high - low <= 2 * base_rates.MARGIN, (metric, percent)


def test_the_table_says_how_many_company_years_report_each_figure():
    coverage = TABLE["about"]["coverage"]
    assert coverage.keys() == TABLE["metrics"].keys() and coverage["revenue_growth"] > 0.99
    assert coverage["gross_margin"] == pytest.approx(0.563, abs=0.001)  # many companies state no gross profit


def test_a_line_in_a_filing_must_give_this_year_before_last_year():
    lines = ["Other 1.9 2.2", "Capital expenditures (2.2 ) (1.9 ) (2.0 )"]
    assert find_line(lines, 2.2e6, 1.9e6).startswith("Capital expenditures")


def test_thresholds_have_no_holes():
    """A plugin that rounds a threshold to a whole percent must find a row for it, up to the last one."""
    for metric, rows in TABLE["metrics"].items():
        percents = [int(p) for p in rows]
        assert percents == list(range(percents[0], percents[-1] + 1)), metric
