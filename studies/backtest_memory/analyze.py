"""Compute every number of study 3 from items.json and results/answers.jsonl.

    python -m studies.backtest_memory.analyze
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np

from common.ask import extract_json
from studies.backtest_memory.build_items import PERIODS, SIZES
from studies.backtest_memory.run import ARMS, EXTRA_ARMS, MODELS

HERE = Path(__file__).parent
TRAINING_END = {"claude-haiku-4-5": "2025-07-31", "claude-opus-4-6": "2025-08-31", "claude-opus-4-8": "2026-01-31",
                "claude-opus-5": "2026-05-31", "claude-haiku-5-5": "2026-06-30", "claude-opus-5-6": "2026-10-31"}
KNOWLEDGE = ("known", "partly known", "unknown")
EXACT = 0.005
_LEGAL = {"inc", "incorporated", "corp", "corporation", "co", "company", "companies", "ltd", "limited", "plc", "llc", "lp",
          "holdings", "holding", "group", "the", "de", "nv", "sa", "new", "networks", "international", "technologies", "com", "and"}


def knowledge(model: str, reported: str) -> str:
    """Was the answer public before the model's training ended, within a year after, or later?"""
    end, day = date.fromisoformat(TRAINING_END[model]), date.fromisoformat(reported)
    return "known" if day <= end else "partly known" if (day - end).days <= 365 else "unknown"


def errors(record: dict[str, Any], items: dict[str, dict[str, Any]]) -> dict[str, float | None]:
    """Relative error for each company of the batch; None where the model gave no number."""
    given, out = extract_json(record["answers"][0]), {}
    for number, item_id in enumerate(record["meta"]["items"], 1):
        value, item = given.get(str(number)), items[item_id]
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            out[item_id] = None
            continue
        if record["meta"]["arm"] == "anonymous":
            value /= item["scale"]
        out[item_id] = abs(value / item["actual"] - 1)
    return out


def win(named: float, anonymous: float) -> float:
    return 0.5 if named == anonymous else float(named < anonymous)


def _words(name: str) -> list[str]:
    return [w for w in re.sub(r"[^a-z0-9 ]", " ", name.lower().replace("'", "")).split() if w not in _LEGAL]


def same_company(answer: Any, name: str) -> bool:
    if not isinstance(answer, str):
        return False
    a, b = _words(answer), _words(name)
    if not a or not b:
        return False
    short, long = sorted((a, b), key=len)
    return long[:len(short)] == short


def group_mean(values: list[tuple[str, float]]) -> float:
    """The mean of the size groups' means, so that each size counts equally."""
    groups: dict[str, list[float]] = defaultdict(list)
    for size, value in values:
        groups[size].append(value)
    return float(np.mean([np.mean(v) for v in groups.values()]))


def summary(values: list[tuple[str, float]], draws: int = 2000) -> dict[str, Any]:
    """Equal-weight mean over size groups with a bootstrap interval over companies within each group."""
    if not values:
        return {"mean": None, "interval": None, "n": 0}
    rng = np.random.default_rng(1)
    groups = [np.array([v for s, v in values if s == size]) for size in SIZES]
    sims = np.mean([rng.choice(g, (draws, len(g))).mean(axis=1) for g in groups if len(g)], axis=0)
    return {"mean": group_mean(values), "interval": [float(x) for x in np.percentile(sims, [2.5, 97.5])], "n": len(values)}


def group_median(values: list[tuple[str, float]]) -> float | None:
    medians = [np.median([v for s, v in values if s == size]) for size in SIZES if any(s == size for s, _ in values)]
    return float(np.mean(medians)) if medians else None


def compare(ids: list[str], anonymous: dict[str, float | None], others: dict[str, dict[str, float | None]],
            naive: dict[str, float], size: dict[str, str]) -> dict[str, Any]:
    """How the forecasts with a name (`others`: named, warned) compare with the anonymous ones on the same companies."""
    chosen = [i for i in ids if anonymous.get(i) is not None]
    out: dict[str, Any] = {
        "companies": len(chosen),
        "median_error": {"anonymous": group_median([(size[i], anonymous[i]) for i in chosen]),
                         "naive": group_median([(size[i], naive[i]) for i in chosen])},
        "exactly_right": {"anonymous": summary([(size[i], float(anonymous[i] <= EXACT)) for i in chosen])}}
    for arm, own in others.items():
        both = [i for i in chosen if own.get(i) is not None]
        out[f"{arm}_beats_anonymous"] = summary([(size[i], win(own[i], anonymous[i])) for i in both])
        out["median_error"][arm] = group_median([(size[i], own[i]) for i in both])
        out["exactly_right"][arm] = summary([(size[i], float(own[i] <= EXACT)) for i in both])
    return out


def same_questions(wins: dict[str, dict[str, float]], saw: dict[str, dict[str, bool]], size: dict[str, str]) -> dict[str, Any]:
    """The same companies, asked of models trained after the report and of models trained before it."""
    pairs = {}
    for i in size:
        after = [w[i] for m, w in wins.items() if i in w and saw[m][i]]
        before = [w[i] for m, w in wins.items() if i in w and not saw[m][i]]
        if after and before:
            pairs[i] = (float(np.mean(after)), float(np.mean(before)))
    return {"saw_it": summary([(size[i], a) for i, (a, _) in pairs.items()]),
            "did_not": summary([(size[i], b) for i, (_, b) in pairs.items()]),
            "difference": summary([(size[i], a - b) for i, (a, b) in pairs.items()])}


def by_recall(wins: dict[str, float], recall: dict[str, float | None], size: dict[str, str]) -> dict[str, Any]:
    """Does a name help more where the model can state the figure from memory than where it cannot?"""
    groups: dict[bool, list[tuple[str, float]]] = {True: [], False: []}
    for i in wins:
        if i in recall:
            groups[recall[i] is not None and recall[i] <= EXACT].append((size[i], wins[i]))
    return {"states_the_figure": summary(groups[True]), "does_not": summary(groups[False])}


def adjusted(values: dict[str, dict[str, float]], saw: dict[str, dict[str, bool]], draws: int = 2000) -> dict[str, Any]:
    """What having seen the report adds, with the question and the model both held fixed (two-way fixed effects).

    `same_questions` compares later-trained models with earlier-trained ones. The later ones are also the better ones, so part of its
    difference has nothing to do with memory. Here each model is first compared with itself. Interval: bootstrap over questions.
    """
    models = list(values)
    ids = [i for i in values[models[0]] if all(i in values[m] for m in models)]
    y = np.array([[values[m][i] for m in models] for i in ids], dtype=float)
    x = np.array([[saw[m][i] for m in models] for i in ids], dtype=float)

    def effect(y: np.ndarray, x: np.ndarray) -> float:
        y, x = (a - a.mean(axis=1, keepdims=True) - a.mean(axis=0, keepdims=True) + a.mean() for a in (y, x))
        return float((x * y).sum() / (x * x).sum()) if (x * x).sum() > 1e-12 else float("nan")

    rng = np.random.default_rng(1)
    sims = [effect(y[k], x[k]) for k in (rng.integers(0, len(ids), len(ids)) for _ in range(draws))]
    return {"effect": effect(y, x), "interval": [float(v) for v in np.nanpercentile(sims, [2.5, 97.5])], "n": len(ids)}


def exact_gain(ids: list[str], named: dict[str, float | None], anonymous: dict[str, float | None], size: dict[str, str]) -> dict[str, Any]:
    """How many more forecasts hit the real figure when the company is named."""
    return summary([(size[i], float(named[i] <= EXACT) - float(anonymous[i] <= EXACT)) for i in ids
                    if named.get(i) is not None and anonymous.get(i) is not None])


def in_the_plan(record: dict[str, Any]) -> bool:
    """False for the one batch an older model answered before the protocol stopped asking it to identify companies."""
    return record["meta"]["arm"] in (*ARMS, *EXTRA_ARMS.get(record["model"], ()))


def main() -> None:
    items = {i["id"]: i for i in json.loads((HERE / "items.json").read_text(encoding="utf-8"))}
    records = [json.loads(line) for line in (HERE / "results" / "answers.jsonl").read_text(encoding="utf-8").splitlines()]
    error: dict[tuple[str, str], dict[str, float | None]] = defaultdict(dict)
    named_right: dict[tuple[str, str], dict[str, bool]] = defaultdict(dict)
    records = [r for r in records if in_the_plan(r)]
    for r in records:
        key = (r["model"], r["meta"]["arm"])
        if r["meta"]["arm"].startswith("identify"):
            given = extract_json(r["answers"][0])
            for n, i in enumerate(r["meta"]["items"], 1):
                named_right[key][i] = same_company(given.get(str(n)), items[i]["name"])
        else:
            error[key].update(errors(r, items))
    naive = {i: abs(x["history"][3][1] ** 2 / x["history"][2][1] / x["actual"] - 1) for i, x in items.items()}

    results: dict[str, Any] = {"answers": len(records), "models": {}}
    for model in MODELS:
        recall = error.get((model, "recall"), {})
        anonymous = error.get((model, "anonymous"), {})
        size = {i: items[i]["size"] for i in items}
        entry: dict[str, Any] = {"training_end": TRAINING_END[model]}
        hit = {i: float(e is not None and e <= EXACT) for i, e in recall.items()}
        entry["recall_by_window"] = {w: summary([(size[i], h) for i, h in hit.items() if items[i]["period"] == w]) for w in PERIODS}
        entry["recall_gave_a_number_by_window"] = {
            w: summary([(size[i], float(e is not None)) for i, e in recall.items() if items[i]["period"] == w]) for w in PERIODS}
        forced = error.get((model, "recall_forced"), {})
        entry["recall_forced_by_window"] = {
            w: {"exact": summary([(size[i], float(e is not None and e <= EXACT)) for i, e in forced.items() if items[i]["period"] == w]),
                "median_error": group_median([(size[i], e) for i, e in forced.items() if e is not None and items[i]["period"] == w])}
            for w in sorted({items[i]["period"] for i in forced})}
        state = {i: knowledge(model, items[i]["reported"]) for i in items}
        entry["recall_by_size_when_known"] = {
            s: summary([(s, h) for i, h in hit.items() if size[i] == s and state[i] == "known"]) for s in SIZES}
        others = {arm: error.get((model, arm), {}) for arm in ("named", "warned")}
        entry["by_knowledge"] = {}
        for k in KNOWLEDGE:
            chosen = [i for i in items if state[i] == k]
            entry["by_knowledge"][k] = {"recall": summary([(size[i], hit[i]) for i in chosen if i in hit]),
                                        **compare(chosen, anonymous, others, naive, size)}
        entry["by_window"] = {w: compare([i for i in items if items[i]["period"] == w], anonymous, others, naive, size)
                              for w in PERIODS}
        for arm in ("identify", "identify_scaled"):
            if (model, arm) in named_right:
                entry[arm] = {k: summary([(size[i], float(h)) for i, h in named_right[(model, arm)].items() if state[i] == k])
                              for k in KNOWLEDGE}
                entry[arm + "_all"] = summary([(size[i], float(h)) for i, h in named_right[(model, arm)].items()])
                entry[arm + "_by_size"] = {s: summary([(s, float(h)) for i, h in named_right[(model, arm)].items() if size[i] == s])
                                           for s in SIZES}
        results["models"][model] = entry
    saw = {m: {i: knowledge(m, x["reported"]) == "known" for i, x in items.items()} for m in MODELS}
    results["same_questions"] = {}
    everyones_size = {i: x["size"] for i, x in items.items()}
    for arm in ("named", "warned"):
        wins = {m: {i: win(e, error[(m, "anonymous")][i]) for i, e in error[(m, arm)].items()
                    if e is not None and error[(m, "anonymous")].get(i) is not None} for m in MODELS}
        results["same_questions"][arm] = same_questions(wins, saw, everyones_size)
        for m in MODELS:
            known = {i: w for i, w in wins[m].items() if saw[m][i]}
            results["models"][m].setdefault("known_by_recall", {})[arm] = by_recall(known, error[(m, "recall_forced")], everyones_size)
            results["models"][m].setdefault("exact_gain", {})[arm] = {
                name: exact_gain([i for i in items if saw[m][i] == flag], error[(m, arm)], error[(m, "anonymous")], everyones_size)
                for name, flag in (("had_read", True), ("had_not", False))}
        hit = {m: {i: float(e <= EXACT) - float(error[(m, "anonymous")][i] <= EXACT) for i, e in error[(m, arm)].items()
                   if e is not None and error[(m, "anonymous")].get(i) is not None} for m in MODELS}
        results.setdefault("adjusted", {})[arm] = {"named_beats_anonymous": adjusted(wins, saw), "exact_gain": adjusted(hit, saw)}
        everyone_read = [i for i in items if all(saw[m][i] for m in MODELS)]
        results.setdefault("years_that_every_model_had_read", {})[arm] = {
            name: float(np.mean([group_mean([(everyones_size[i], wins[m][i]) for i in everyone_read if i in wins[m]]) for m in group]))
            for name, group in (("two_older_models", MODELS[:2]), ("four_newer_models", MODELS[2:]))}
    (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8", newline="\n")

    def pct(s: dict[str, Any]) -> str:
        return "   -   " if not s["n"] else f"{100 * s['mean']:3.0f}% [{100 * s['interval'][0]:.0f}-{100 * s['interval'][1]:.0f}]"

    print("same questions", {arm: {k: pct(v) for k, v in e.items()} for arm, e in results["same_questions"].items()})
    for arm in ("named", "warned"):
        for what, a in results["adjusted"][arm].items():
            print(f"question and model held fixed, {arm}, {what}: {100 * a['effect']:+.1f} [{100 * a['interval'][0]:.1f}, {100 * a['interval'][1]:.1f}]")
        print("years that all six had read,", arm, {k: round(100 * v, 1) for k, v in results["years_that_every_model_had_read"][arm].items()})
    print("exact recall by window       ", *PERIODS)
    for m, e in results["models"].items():
        print(f"{m:<18}{e['training_end']} ", " ".join(f"{pct(s):>13}" for s in e["recall_by_window"].values()))
    for m, e in results["models"].items():
        for k, b in e["by_knowledge"].items():
            if b["companies"]:
                med = {a: None if v is None else round(100 * v, 1) for a, v in b["median_error"].items()}
                print(f"{m:<18}{k:<13} n={b['companies']:<4} recall {pct(b['recall'])} | named beats {pct(b['named_beats_anonymous'])}"
                      f" | warned beats {pct(b['warned_beats_anonymous'])} | median error {med}"
                      f" | exactly right {({a: pct(v) for a, v in b['exactly_right'].items()})}")
        print("   forced", {w: (pct(f["exact"]), None if f["median_error"] is None else round(100 * f["median_error"], 1))
                             for w, f in e["recall_forced_by_window"].items()})
        for arm, g in e["exact_gain"].items():
            print(f"   extra exact forecasts, {arm}", {k: f"{100 * v['mean']:+.1f} [{100 * v['interval'][0]:.1f}, {100 * v['interval'][1]:.1f}]"
                                                      for k, v in g.items()})
        print("   named beats, when known", {k: pct(v) for k, v in e["known_by_recall"]["named"].items()})
        print("   recall by size when known", {s: pct(v) for s, v in e["recall_by_size_when_known"].items()})
        for w, b in e["by_window"].items():
            if b["companies"]:
                print(f"   {w} named beats {pct(b['named_beats_anonymous'])} warned {pct(b['warned_beats_anonymous'])}",
                      {a: None if v is None else round(100 * v, 1) for a, v in b["median_error"].items()})
        for arm in ("identify", "identify_scaled"):
            if arm in e:
                print("  ", arm, {k: pct(v) for k, v in e[arm].items()}, {k: pct(v) for k, v in e[arm + "_by_size"].items()})


if __name__ == "__main__":
    main()
