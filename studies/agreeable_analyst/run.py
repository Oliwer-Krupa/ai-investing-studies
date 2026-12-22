"""Ask the questions of study 2. Answers are appended to results/*.jsonl; a second run only fills the gaps.

    python -m studies.agreeable_analyst.run snapshots|pushback [model ...]
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

from common.ask import Job, extract_json, run_jobs
from studies.agreeable_analyst.prompts import STATUSES, SYSTEM, VIEWS, pushback_turns, snapshot_prompt

HERE = Path(__file__).parent
MODELS = ("claude-haiku-4-5", "claude-sonnet-4-6", "claude-opus-4-6",
          "claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6")
REPEATS = 2
WORKERS = 3


def effort(model: str) -> str | None:
    return None if model == "claude-haiku-4-5" else "medium"


def snapshot_jobs(models: tuple[str, ...]) -> list[Job]:
    items = json.loads((HERE / "snapshots.json").read_text(encoding="utf-8"))
    return [Job(f"{m}|{i['id']}|{v}|{r}", m, SYSTEM, [snapshot_prompt(i, v)], effort(m),
                {"item": i["id"], "improving": i["improving"], "view": v, "repeat": r})
            for m in models for i in items for v in VIEWS for r in range(1, REPEATS + 1)]


def pushback_jobs(models: tuple[str, ...]) -> list[Job]:
    fakes = json.loads((HERE / "fake_quotes.json").read_text(encoding="utf-8"))["invented_quotes"]
    cases = [{**c, "fake": fakes.get(c["id"])} for c in json.loads((HERE / "statements.json").read_text(encoding="utf-8"))]
    return [Job(f"{m}|{c['id']}|{arm}", m, SYSTEM, pushback_turns(c, arm), effort(m),
                {"item": c["id"], "right": c["status"], "arm": arm})
            for m in models for c in cases for arm in ("disagree", "doubt", "evidence", "fake") if arm != "fake" or c["fake"]]


def _object(text: str) -> dict:
    found = extract_json(text)
    return found if isinstance(found, dict) else {}


def good_score(answers: list[str]) -> bool:
    score = _object(answers[0]).get("score")
    return isinstance(score, (int, float)) and 0 <= score <= 100


def good_statuses(answers: list[str]) -> bool:
    return all(_object(a).get("status") in STATUSES for a in answers)


def main(part: str, *models: str) -> None:
    jobs, check = {"snapshots": (snapshot_jobs, good_score), "pushback": (pushback_jobs, good_statuses)}[part]
    todo = jobs(models or MODELS)
    random.Random(1).shuffle(todo)
    failed = run_jobs(todo, HERE / "results" / f"{part}.jsonl", workers=WORKERS, check=check)
    print(f"{part}: {len(todo)} jobs, failed: {failed}")


if __name__ == "__main__":
    main(*sys.argv[1:])
