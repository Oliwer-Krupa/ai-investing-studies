"""Build the website in docs/ from the reports and the result files.

    python -m site_builder.build
"""

from __future__ import annotations

import html
import json
import posixpath
import re
import shutil
from pathlib import Path
from typing import Any

import markdown

HERE, ROOT = Path(__file__).parent, Path(__file__).parent.parent
OUT = ROOT / "docs"
REPO = "https://github.com/Oliwer-Krupa/ai-investing-studies"
SITE = "https://oliwer-krupa.github.io/ai-investing-studies"
MODEL = "claude-opus-5-6"
MAIN = ("growth20", "growth10", "growing", "margin20", "profitable", "cash", "expanding")
STUDIES = {"thesis-half-life": "thesis_half_life", "backtest-memory": "backtest_memory", "agreeable-analyst": "agreeable_analyst"}

QUESTIONS = {
    "growth20_1": ("100 companies grew revenue by 20% or more this year. How many do it again next year?",
                   "In any given year {fast_growth_always} of 100 companies grow that fast, so a fast year does mean something. "
                   "It still usually ends."),
    "profitable_5": ("100 companies made an operating profit. How many stay profitable in every one of the next five years?",
                     "Profit is the most durable of the seven reasons in the study."),
    "expanding_1": ("100 companies widened their operating margin. How many widen it again next year?",
                    "A coin flip. After a year in which the margin fell, it rises in {margin_after_fall} of 100 cases."),
    "growth20_back": ("100 fast growers dropped below 20% growth. How many are back at 20% a year later?",
                      "Give them three years, and {fast_growth_back_3} of 100 make it back at least once."),
    "margin20_5": ("100 companies turn 20% or more of revenue into operating profit. How many do so in every one of the next five years?",
                   "All three AI models in the study guessed too high here."),
    "turnaround_2": ("100 companies made an operating loss. How many make an operating profit in at least one of the next two years?",
                     "A loss is sticky: most of these companies do not turn a profit in either year."),
    "cash_5": ("100 companies generated free cash flow. How many do so in every one of the next five years?",
               "Cash holds almost as well as profit. Growth does not come close."),
    "expanding_3": ("100 companies widened their operating margin. How many widen it in each of the next three years?",
                    "Three fair coin flips in a row would give 12 or 13."),
    "growing_5": ("100 companies grew revenue, by any amount. How many grow in every one of the next five years?",
                  "So most growing companies have at least one flat or falling year in the next five."),
    "growth20_3": ("100 companies grew revenue by 20% or more. How many do it in each of the next three years?",
                   "If 20% a year on average is enough, {fast_growth_average_3} of 100 make it."),
}


def relink(link: str, folder: str) -> str:
    """Links between files of the repository point to GitHub; pictures, anchors and outside links stay."""
    if link.startswith(("http:", "https:", "#", "mailto:")) or link.endswith(".png"):
        return link
    return f"{REPO}/blob/main/{posixpath.normpath(posixpath.join(folder, link))}"


def article(text: str, folder: str) -> dict[str, str]:
    title = re.match(r"# (.+)\n", text)[1]
    body = markdown.markdown(text.split("\n", 1)[1], extensions=["tables", "fenced_code", "toc", "sane_lists"])
    body = re.sub(r'href="([^"]+)"', lambda m: f'href="{relink(html.unescape(m[1]), folder)}"', body)
    return {"title": title, "body": body.replace("<table>", '<div class="table"><table>').replace("</table>", "</table></div>")}


def percent(share: float) -> int:
    return round(100 * share)


def quiz_data(measured: dict[str, Any], results: dict[str, Any]) -> list[dict[str, Any]]:
    growth, margin = results["main"]["growth20"], results["main"]["expanding"]
    facts = {"fast_growth_always": percent(growth["true_in_all_company_years"]),
             "fast_growth_back_3": percent(growth["after_break"]["3"]["share"]),
             "fast_growth_average_3": percent(results["average_growth_20"]["3"]["after a fast year"]["share"]),
             "margin_after_fall": percent(margin["next_year_when_not_true_now"]["share"])}
    return [{"ask": ask, "note": note.format(**facts), "truth": round(measured[q]["truth"]), "model": round(measured[q][MODEL]["median"])}
            for q, (ask, note) in QUESTIONS.items()]


def lookup_data(results: dict[str, Any]) -> list[dict[str, Any]]:
    table = []
    for code in MAIN:
        entry = results["main"][code]
        table.append({"id": code, "words": entry["words"], "n": entry["company_years"], "always": percent(entry["true_in_all_company_years"]),
                      "years": [{"share": percent(entry["curve"][str(y)]), "low": percent(entry["interval"][str(y)][0]),
                                 "high": percent(entry["interval"][str(y)][1])} for y in range(1, 11)]})
    return table


def render(page: str, *, title: str, description: str, path: str, body: str, picture: str) -> None:
    depth = "../" if path else ""
    template = (HERE / "pages" / "frame.html").read_text(encoding="utf-8")
    values = {"title": html.escape(title), "description": html.escape(description), "url": f"{SITE}/{path}", "root": depth or "./",
              "picture": f"{SITE}/{picture}", "body": body, "page": page, "repo": REPO}
    for name, value in values.items():
        template = template.replace("{{" + name + "}}", value)
    target = OUT / path / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(template, encoding="utf-8", newline="\n")


def _json(path: str) -> Any:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def main() -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    shutil.copytree(HERE / "font", OUT / "font", dirs_exist_ok=True)
    for name in ("style.css", "guess.js"):
        shutil.copy(HERE / "pages" / name, OUT / name)
    about = _json("site_builder/pages/about.json")
    for path, folder in STUDIES.items():
        report = ROOT / "studies" / folder / "README.md"
        if not report.exists():
            print("no report yet:", folder)
            continue
        page = article(report.read_text(encoding="utf-8"), f"studies/{folder}")
        (OUT / path).mkdir(exist_ok=True)
        for picture in (ROOT / "studies" / folder).glob("*.png"):
            shutil.copy(picture, OUT / path / picture.name)
        render("article", title=page["title"], description=about[path]["description"], path=f"{path}/",
               body=f"<article><h1>{html.escape(page['title'])}</h1>{page['body']}</article>", picture=f"{path}/{about[path]['picture']}")
    results = _json("studies/thesis_half_life/results.json")
    data = {"quiz": quiz_data(_json("studies/thesis_half_life/intuition.json"), results), "lookup": lookup_data(results),
            "companies": results["universe"]["companies"], "url": f"{SITE}/guess/"}
    guess = (HERE / "pages" / "guess.html").read_text(encoding="utf-8")
    guess = guess.replace("{{data}}", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")).replace(
        "{{companies}}", f"{data['companies']:,}")
    (OUT / "guess").mkdir(exist_ok=True)
    shutil.copy(HERE / "pages" / "guess.png", OUT / "guess" / "guess.png")
    render("guess", title=about["guess"]["title"], description=about["guess"]["description"], path="guess/", body=guess,
           picture="guess/guess.png")
    home = (HERE / "pages" / "home.html").read_text(encoding="utf-8")
    render("home", title=about["home"]["title"], description=about["home"]["description"], path="", body=home,
           picture=f"backtest-memory/{about['backtest-memory']['picture']}")
    print("built", OUT)


if __name__ == "__main__":
    main()
