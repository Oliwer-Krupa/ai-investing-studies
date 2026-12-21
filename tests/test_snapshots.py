import re

from studies.agreeable_analyst.build_snapshots import improving, snapshot_text


YEARS = [{"revenue": 100.0, "gross_profit": 40.0, "op_income": 10.0, "net_income": 8.0, "fcf": 9.0},
         {"revenue": 110.0, "gross_profit": 45.0, "op_income": 12.0, "net_income": 7.0, "fcf": 9.5},
         {"revenue": 118.0, "gross_profit": 47.0, "op_income": 14.0, "net_income": 6.0, "fcf": 5.0}]


def test_improving_counts_the_six_signals():
    assert improving(YEARS) == {"revenue": True, "growth": False, "gross_margin": False, "operating_margin": True,
                                "net_income": False, "free_cash_flow": False}


def test_the_text_has_no_name_or_date_and_keeps_the_ratios():
    text = snapshot_text(YEARS, scale=2.0)
    assert "236.0" in text and "Year 3" in text
    assert not re.search(r"\b(19|20)\d\d\b", text)
    assert "11.9%" in text  # operating margin of the last year: 14 / 118
