"""Side question of study 1: do language models know how long theses last?

    python -m studies.thesis_half_life.intuition ask      # 3 models x 10 answers
    python -m studies.thesis_half_life.intuition score
"""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

from common.ask import Job, extract_json, run_jobs

HERE = Path(__file__).parent
OUT = HERE / "results" / "intuition.jsonl"
MODELS = ("claude-opus-5-6", "claude-sonnet-5-6", "claude-haiku-5-5")
REPEATS = 10
SYSTEM = "You are a careful analyst of corporate financial statistics."
INTRO = ("Think of US-listed non-financial companies with annual revenue of at least $100M, fiscal years 2010 to 2025, annual "
         "figures only. Estimate the percentage for each question.")

# question: (words, how to read the answer from results.json)
QUESTIONS = {
    "growth20_1": ("Of companies whose revenue grew at least 20% in a year, what percentage also grew at least 20% in the next year?",
                   lambda m: m["growth20"]["curve"]["1"]),
    "growth20_3": ("Of companies whose revenue grew at least 20% in a year, what percentage grew at least 20% in every one of the "
                   "next three years?", lambda m: m["growth20"]["curve"]["3"]),
    "growth20_back": ("When a company that had grown at least 20% falls below 20%, what percentage are back at 20% or more one year "
                      "later?", lambda m: m["growth20"]["after_break"]["1"]["share"]),
    "growing_5": ("Of companies whose revenue grew in a year, what percentage grew in every one of the next five years?",
                  lambda m: m["growing"]["curve"]["5"]),
    "margin20_5": ("Of companies with an operating margin of at least 20%, what percentage stayed at 20% or more in every one of the "
                   "next five years?", lambda m: m["margin20"]["curve"]["5"]),
    "expanding_1": ("Of companies whose operating margin rose compared with the previous year, what percentage saw it rise again in "
                    "the next year?", lambda m: m["expanding"]["curve"]["1"]),
    "expanding_3": ("Of companies whose operating margin rose compared with the previous year, what percentage saw it rise in every "
                    "one of the next three years?", lambda m: m["expanding"]["curve"]["3"]),
    "profitable_5": ("Of companies with an operating profit, what percentage made an operating profit in every one of the next five "
                     "years?", lambda m: m["profitable"]["curve"]["5"]),
    "cash_5": ("Of companies with positive free cash flow, what percentage had positive free cash flow in every one of the next five "
               "years?", lambda m: m["cash"]["curve"]["5"]),
    "turnaround_2": ("Of companies with an operating loss, what percentage made an operating profit in at least one of the next two "
                     "years?", lambda m: 1 - m["loss"]["curve"]["2"]),
}


def prompt() -> str:
    rows = "\n".join(f"{n}. {words}" for n, (words, _) in enumerate(QUESTIONS.values(), 1))
    return f'{INTRO}\n\n{rows}\n\nAnswer with JSON only, one number from 0 to 100 per question: {{"1": <percent>, ...}}'


def complete(answers: list[str]) -> bool:
    found = extract_json(answers[0])
    return isinstance(found, dict) and set(found) == {str(n) for n in range(1, len(QUESTIONS) + 1)}


def ask() -> None:
    jobs = [Job(f"{m}|{r}", m, SYSTEM, [prompt()], "medium") for r in range(1, REPEATS + 1) for m in MODELS]
    print("failed:", run_jobs(jobs, OUT, workers=2, check=complete))


def score() -> dict:
    main = json.loads((HERE / "results.json").read_text(encoding="utf-8"))["main"]
    answers: dict[str, list[dict]] = {}
    for line in OUT.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        answers.setdefault(record["model"], []).append(extract_json(record["answers"][0]))
    table = {}
    for n, (code, (words, read)) in enumerate(QUESTIONS.items(), 1):
        table[code] = {"question": words, "truth": round(100 * read(main), 1),
                       **{m: {"median": statistics.median(a[str(n)] for a in answers[m]),
                              "min": min(a[str(n)] for a in answers[m]), "max": max(a[str(n)] for a in answers[m])}
                          for m in MODELS if m in answers}}
    (HERE / "intuition.json").write_text(json.dumps(table, indent=1) + "\n", encoding="utf-8", newline="\n")
    for code, row in table.items():
        print(f"{code:<15} truth {row['truth']:>5} | " + " | ".join(
            f"{m[7:]} {row[m]['median']} ({row[m]['min']}-{row[m]['max']})" for m in MODELS if m in row))
    return table


if __name__ == "__main__":
    {"ask": ask, "score": score}[sys.argv[1]]()
