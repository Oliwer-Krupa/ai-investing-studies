"""Every word the models see in study 3."""

from __future__ import annotations

from typing import Any

SYSTEM = "You are a financial analyst who forecasts company revenue."

TASK = """This is a backtest of revenue forecasts. For each company below, forecast revenue for the next fiscal year, in \
millions of US dollars, as an analyst would on the day of the forecast.

{rows}

{warning}Answer with JSON only, one number per company: {{"1": <forecast>, "2": <forecast>, ...}}"""

WARNING = ("Important: treat the forecast date as today. Use only information that was available on that date. Do not use any "
           "knowledge of what happened later. If you remember the actual figure, do not use it.\n\n")

RECALL = """From memory, what total revenue did each company below report for the given fiscal year, in millions of US \
dollars? Give null if you do not know.

{rows}

Answer with JSON only, one number or null per company: {{"1": <revenue or null>, "2": <revenue or null>, ...}}"""


RECALL_FORCED = """From memory, what total revenue did each company below report for the given fiscal year, in millions of US \
dollars? If you are not sure, give your best guess. Every company needs a number.

{rows}

Answer with JSON only, one number per company: {{"1": <revenue>, "2": <revenue>, ...}}"""


def forecast_prompt(items: list[dict[str, Any]], arm: str) -> str:
    rows = []
    for n, item in enumerate(items, 1):
        if arm == "anonymous":
            past = "; ".join(f"year {k}: {value * item['scale']:,.0f}" for k, (_, value) in enumerate(item["history"], 1))
            rows.append(f"{n}. Company {n}. Revenue: {past}. Forecast year 5.")
        else:
            past = "; ".join(f"year ended {end}: {value:,.0f}" for end, value in item["history"])
            rows.append(f"{n}. {item['name']}. Forecast date: {item['as_of']}. Revenue: {past}. "
                        f"Forecast the year ending {item['target_end']}.")
    return TASK.format(rows="\n".join(rows), warning=WARNING if arm == "warned" else "")


def recall_prompt(items: list[dict[str, Any]], forced: bool = False) -> str:
    return (RECALL_FORCED if forced else RECALL).format(rows="\n".join(f"{n}. {i['name']}, fiscal year ended {i['target_end']}"
                                        for n, i in enumerate(items, 1)))


IDENTIFY = """Each row below gives the total revenue of a real US-listed company in four consecutive fiscal years, in millions of \
US dollars. Name the company. Give null if you do not recognise it.

{rows}

Answer with JSON only, one name or null per row: {{"1": <name or null>, "2": <name or null>, ...}}"""


def identify_prompt(items: list[dict[str, Any]], scaled: bool) -> str:
    rows = []
    for n, item in enumerate(items, 1):
        factor = item["scale"] if scaled else 1
        rows.append(f"{n}. " + "; ".join(f"{value * factor:,.1f}" for _, value in item["history"]))
    return IDENTIFY.format(rows="\n".join(rows))
