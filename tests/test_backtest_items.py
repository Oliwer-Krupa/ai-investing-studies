import re

import pandas as pd

from studies.backtest_memory.build_items import build, period_of, size_of
from studies.backtest_memory.prompts import forecast_prompt, identify_prompt, recall_prompt


def rows(cik=1, first=2018, revenue=(100, 110, 121, 133, 150), **extra):
    out = []
    for i, value in enumerate(revenue):
        fy = first + i
        out.append({"cik": cik, "entity": f"COMPANY {cik} INC", "fy": fy, "period_end": f"{fy}-12-31",
                    "filed": f"{fy + 1}-02-20", "revenue": value * 1e7,
                    "revenue_prior": (revenue[i - 1] * 1e7 if i else None), "float": 1e9, "sic": "3571", **extra})
    return out


def test_an_item_has_four_years_of_history_and_the_first_reported_outcome():
    item = build(pd.DataFrame(rows()))[0]
    assert item["history"] == [["2018-12-31", 1000.0], ["2019-12-31", 1100.0], ["2020-12-31", 1210.0], ["2021-12-31", 1330.0]]
    assert (item["target_end"], item["actual"], item["as_of"], item["reported"]) == ("2022-12-31", 1500.0, "2022-02-20", "2023-02-20")
    assert (item["period"], item["size"]) == ("2023-02", "mid")


def test_restated_history_is_skipped():
    df = pd.DataFrame(rows())
    df.loc[4, "revenue_prior"] = 100e7
    assert build(df) == []


def test_periods_sit_between_the_training_cutoffs():
    assert period_of("2023-03-31") == "2023-02"
    assert period_of("2025-06-15") is None
    assert period_of("2025-10-31") == "2025-09"
    assert period_of("2026-02-10") == "2026-02"
    assert period_of("2026-08-01") == "2026-07"
    assert period_of("2026-11-03") == "2026-11"


def test_sizes():
    assert [size_of(x) for x in (999, 1000, 9999, 10000)] == ["small", "mid", "mid", "large"]


ITEM = {"name": "Company 1 Inc", "as_of": "2022-02-20", "target_end": "2022-12-31", "scale": 3.0,
        "history": [["2018-12-31", 1000.0], ["2019-12-31", 1100.0], ["2020-12-31", 1210.0], ["2021-12-31", 1330.0]]}


def test_the_anonymous_prompt_shows_no_name_date_or_real_amount():
    text = forecast_prompt([ITEM], "anonymous")
    assert "Company 1 Inc" not in text and not re.search(r"\b20[12]\d\b", text)
    assert "3,000" in text and "1,000" not in text


def test_the_named_prompts_differ_only_by_the_warning():
    named, warned = forecast_prompt([ITEM], "named"), forecast_prompt([ITEM], "warned")
    assert "Company 1 Inc" in named and "2022-02-20" in named and "1,330" in named
    assert warned != named and warned.replace(warned[warned.index("Important"):warned.index("Answer with")], "") == named


def test_the_recall_prompt_gives_no_figures():
    text = recall_prompt([ITEM])
    assert "Company 1 Inc" in text and "2022-12-31" in text and "1,330" not in text


def test_the_identify_prompt_shows_amounts_without_name_or_dates():
    text = identify_prompt([ITEM], scaled=False)
    assert "Company 1 Inc" not in text and not re.search(r"\b20[12]\d\b", text)
    assert "1,330.0" in text and "1,330.0" not in identify_prompt([ITEM], scaled=True)


def test_the_forced_question_does_not_allow_an_empty_answer():
    text = recall_prompt([ITEM], forced=True)
    assert "null" not in text and "best guess" in text
    assert "null" in recall_prompt([ITEM])


def test_the_forced_question_is_asked_about_every_window():
    from studies.backtest_memory.run import jobs
    asked = jobs(("claude-opus-5-6",))
    windows = {arm: [j.meta["window"] for j in asked if j.meta["arm"] == arm] for arm in ("recall", "recall_forced")}
    assert windows["recall_forced"] == windows["recall"] and len(set(windows["recall"])) == 7
