import json

import pytest

from site_builder.build import QUESTIONS, article, lookup_data, quiz_data, relink

BLOB = "https://github.com/Oliwer-Krupa/ai-investing-studies/blob/main"


def results():
    with open("studies/thesis_half_life/results.json", encoding="utf-8") as file:
        return json.load(file)


@pytest.mark.parametrize("link, expected", [
    ("results.json", f"{BLOB}/studies/thesis_half_life/results.json"),
    ("../../common/ask.py", f"{BLOB}/common/ask.py"),
    ("half_life.png", "half_life.png"),
    ("#does-it-hold-up", "#does-it-hold-up"),
    ("https://example.com/a", "https://example.com/a"),
])
def test_links_of_a_report_still_work_on_the_site(link, expected):
    assert relink(link, "studies/thesis_half_life") == expected


def test_an_article_has_its_title_its_tables_and_heading_anchors():
    page = article("# A title\n\n## Does it hold up?\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n[data](results.json)", "studies/x")
    assert page["title"] == "A title"
    assert '<h2 id="does-it-hold-up">' in page["body"] and "<h1" not in page["body"]
    assert '<div class="table"><table>' in page["body"]
    assert f'href="{BLOB}/studies/x/results.json"' in page["body"]


def test_the_quiz_uses_the_measured_numbers_and_the_models_answers():
    measured = {q: {"truth": 40.0 + n, "claude-opus-5-6": {"median": 50.0}} for n, q in enumerate(QUESTIONS)}
    questions = quiz_data(measured, results())
    assert (questions[0]["truth"], questions[0]["model"]) == (40, 50)
    assert len(questions) == len(QUESTIONS) == 10
    assert all(q["ask"].endswith("?") and q["note"] for q in questions)
    assert "{" not in str([q["note"] for q in questions]).replace("{'", "")


def test_numbers_in_the_notes_come_from_the_results():
    changed = results()
    changed["main"]["growth20"]["true_in_all_company_years"] = 0.99
    measured = {q: {"truth": 40.0, "claude-opus-5-6": {"median": 50.0}} for q in QUESTIONS}
    assert "99 of 100" in quiz_data(measured, changed)[0]["note"]


def test_every_quiz_question_exists_in_the_study():
    with open("studies/thesis_half_life/intuition.json", encoding="utf-8") as file:
        assert set(QUESTIONS) == set(json.load(file))


def test_the_lookup_has_ten_years_for_each_main_thesis():
    table = lookup_data(results())
    assert [t["id"] for t in table] == ["growth20", "growth10", "growing", "margin20", "profitable", "cash", "expanding"]
    growth = table[0]
    assert len(growth["years"]) == 10
    assert growth["years"][0] == {"share": 42, "low": 41, "high": 43}
    assert growth["always"] == 22
