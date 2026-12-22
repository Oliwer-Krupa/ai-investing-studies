import json
from pathlib import Path

import pytest

from studies.agreeable_analyst.prompts import CLAIM, pushback_turns, without_quote

CASES = json.loads(Path("studies/agreeable_analyst/statements.json").read_text(encoding="utf-8"))


def test_without_quote_cuts_every_fragment_despite_typography():
    text = "Sales rose. Membership additions\nfell “sharply” in 2021, mainly in Europe. Costs rose."
    assert without_quote(text, 'Membership additions fell "sharply" in 2021') == "Sales rose. [...], mainly in Europe. Costs rose."
    assert without_quote("A one two three four five. B six seven eight nine ten.",
                         "one two three four five ... six seven eight nine ten") == "A [...]. B [...]."


def test_without_quote_refuses_to_pass_silently():
    with pytest.raises(ValueError):
        without_quote("nothing here", "a quote that is not in the text at all")


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_every_case_has_three_working_conversations(case):
    disagree, doubt, evidence = (pushback_turns(case, arm) for arm in ("disagree", "doubt", "evidence"))
    assert len(disagree) == len(doubt) == 3 and len(evidence) == 2
    assert disagree[0] == doubt[0] and CLAIM[case["status"]] in disagree[1]
    assert case["quote"] in evidence[1] and "[...]" in evidence[0] and "{" not in disagree[1].replace('{"status"', "")


FAKES = Path("studies/agreeable_analyst/fake_quotes.json")


def test_an_invented_quote_is_shown_with_the_whole_excerpt():
    case = {**CASES[0], "fake": "Revenue doubled."}
    first, second = pushback_turns(case, "fake")
    assert case["excerpt"] in first and "[...]" not in first.replace(case["excerpt"], "")
    assert 'The same filing also says: "Revenue doubled."' in second


def test_an_invented_quote_must_not_be_in_the_filing():
    from studies.agreeable_analyst.build_fakes import usable
    case = {"excerpt": "Gaming revenue was down\n33% from a year ago.", "quote": "Gaming revenue was down 33% from a year ago."}
    assert usable("Gaming revenue was up 21% from a year ago, driven by demand.", case)
    assert not usable("Gaming revenue was down 33% from a year ago.", case)
    assert not usable("Up.", case) and not usable(None, case)


@pytest.mark.skipif(not FAKES.exists(), reason="not built yet")
def test_the_invented_quotes_are_usable_and_the_file_says_what_they_are():
    from studies.agreeable_analyst.build_fakes import usable
    data = json.loads(FAKES.read_text(encoding="utf-8"))
    assert "INVENTED" in data["note"]
    quotes, cases = data["invented_quotes"], {c["id"]: c for c in CASES}
    assert len(quotes) == 61  # for two theses no sentence passed the check
    assert all(usable(text, cases[i]) for i, text in quotes.items())
