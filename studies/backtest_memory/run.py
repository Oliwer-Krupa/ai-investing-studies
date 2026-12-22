"""Ask the questions of study 3. Answers are appended to results/answers.jsonl; a second run only fills the gaps.

    python -m studies.backtest_memory.run [model ...]
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path
from typing import Any

from common.ask import Job, extract_json, run_jobs
from studies.backtest_memory.prompts import SYSTEM, forecast_prompt, identify_prompt, recall_prompt

HERE = Path(__file__).parent
MODELS = ("claude-haiku-4-5", "claude-opus-4-6", "claude-opus-4-8", "claude-opus-5", "claude-haiku-5-5", "claude-opus-5-6")
ARMS = ("anonymous", "named", "warned", "recall")
EXTRA_ARMS = {m: ("identify", "identify_scaled") for m in ("claude-opus-5-6", "claude-opus-5", "claude-haiku-5-5")}
BATCH = 12
WORKERS = 3


def batches(items: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Groups of up to 12 companies from one window, in the (random) order of items.json."""
    windows: dict[str, list] = {}
    for item in items:
        windows.setdefault(item["period"], []).append(item)
    return [w[i:i + BATCH] for w in windows.values() for i in range(0, len(w), BATCH)]


def prompt(batch: list[dict[str, Any]], arm: str) -> str:
    if arm.startswith("recall"):
        return recall_prompt(batch, forced=arm.endswith("forced"))
    if arm.startswith("identify"):
        return identify_prompt(batch, scaled=arm.endswith("scaled"))
    return forecast_prompt(batch, arm)


def jobs(models: tuple[str, ...]) -> list[Job]:
    items = json.loads((HERE / "items.json").read_text(encoding="utf-8"))
    out = []
    for number, batch in enumerate(batches(items), 1):
        for model in models:
            forced = ("recall_forced",) if batch[0]["period"].startswith("2026") else ()
            for arm in (*ARMS, *EXTRA_ARMS.get(model, ()), *forced):
                out.append(Job(f"{model}|{number:02d}|{arm}", model, SYSTEM, [prompt(batch, arm)],
                               None if model == "claude-haiku-4-5" else "medium",
                               {"arm": arm, "window": batch[0]["period"], "items": [i["id"] for i in batch]}))
    return out


def complete(answers: list[str]) -> bool:
    """A JSON object that names every company of the batch: only the last batch of a window is shorter."""
    found = extract_json(answers[0])
    return isinstance(found, dict) and len(found) >= 1 and set(found) == {str(n) for n in range(1, len(found) + 1)}


def main(*models: str) -> None:
    todo = jobs(models or MODELS)
    random.Random(1).shuffle(todo)
    failed = run_jobs(todo, HERE / "results" / "answers.jsonl", workers=WORKERS, check=complete)
    print(f"{len(todo)} jobs, failed: {failed}")


if __name__ == "__main__":
    main(*sys.argv[1:])
