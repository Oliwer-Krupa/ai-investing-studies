"""Check random company-years of the panel against the text of the filings themselves.

For each one, the annual report is downloaded and searched for a line that contains both this year's and last year's figure,
in dollars, thousands or millions. The line's label is saved for a human to read. "report" checks revenue and operating income,
"base_rates" the other figures that only the wider table uses.

    SEC_USER_AGENT="you you@example.com" python -m studies.thesis_half_life.verify_sample data/raw/submissions.zip report
"""

from __future__ import annotations

import csv
import gzip
import html
import json
import os
import re
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

from studies.thesis_half_life.theses import prepare

HERE = Path(__file__).parent
SAMPLE = 40
FIGURES = {"revenue": "revenue", "op_income": "operating_income", "gross_profit": "gross_profit", "net_income": "net_income",
           "ocf": "operating_cash_flow", "capex": "capital_expenditure"}
CHECKS = {"report": (("revenue", "op_income"), 7, "verified_sample.csv"),
          "base_rates": (("gross_profit", "net_income", "ocf", "capex"), 8, "verified_sample_base_rates.csv")}


def shapes(value: float) -> set[str]:
    """How a filing may print an amount."""
    out = set()
    for unit in (1, 1e3, 1e6):
        for digits in (0, 1, 2, 3):
            scaled = abs(value) / unit
            if abs(round(scaled, digits) * unit - abs(value)) <= 0.0006 * unit and scaled >= 1:
                out.add(f"{scaled:,.{digits}f}")
    return out


def to_lines(page: str) -> list[str]:
    page = re.sub(r"(?is)<(script|style).*?</\1>", " ", re.sub(r"\s+", " ", page))
    page = re.sub(r"(?i)</(tr|p|div|h\d)>(?!\s*</t[dh]>)", "\n", re.sub(r"(?is)(<td[^>]*>.*?</td>)", lambda m: re.sub(
        r"(?i)</?(p|div)[^>]*>", " ", m[0]), page))
    text = html.unescape(re.sub(r"<[^>]+>", " ", page))
    return [re.sub(r"\s+", " ", line).strip() for line in text.split("\n")]


def find_line(lines: list[str], now: float, before: float) -> str | None:
    for a in shapes(now):
        for b in shapes(before):
            for line in lines:
                numbers = re.findall(r"\d[\d,]*(?:\.\d+)?", line)
                if a in numbers and b in numbers[numbers.index(a) + 1:] and len(line) < 400:
                    return line[:160]
    return None


def document_url(submissions: zipfile.ZipFile, cik: int, accession: str) -> str | None:
    about = json.loads(submissions.read(f"CIK{cik:010d}.json"))
    blocks = [about["filings"]["recent"]] + [json.loads(submissions.read(f["name"])) for f in about["filings"]["files"]]
    for block in blocks:
        if accession in block["accessionNumber"]:
            name = block["primaryDocument"][block["accessionNumber"].index(accession)]
            return f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-', '')}/{name}" if name else None
    return None


def main(submissions_zip: str, check: str = "report") -> None:
    columns, seed, name = CHECKS[check]
    df = prepare(pd.read_csv("data/panel.csv.gz", dtype={"sic": str}))
    df = df[df["start"] & df[[c for column in columns for c in (column, f"{column}_prior")]].notna().all(axis=1)]
    rows, submissions = [], zipfile.ZipFile(submissions_zip)
    for r in df.sample(SAMPLE, random_state=seed).to_dict("records"):
        url = document_url(submissions, r["cik"], r["accn"])
        request = urllib.request.Request(url, headers={"User-Agent": os.environ["SEC_USER_AGENT"], "Accept-Encoding": "gzip"})
        with urllib.request.urlopen(request, timeout=60) as response:
            body = response.read()
            body = gzip.decompress(body) if response.headers.get("Content-Encoding") == "gzip" else body
        lines = to_lines(body.decode("utf-8", errors="replace"))
        row = {"company": r["entity"], "fiscal_year": r["fy"], "url": url}
        for column in columns:
            now, before = r[column], r[f"{column}_prior"]
            row |= {FIGURES[column]: now, f"{FIGURES[column]}_prior": before, f"{FIGURES[column]}_line": find_line(lines, now, before)}
        rows.append(row)
        time.sleep(0.15)
    with (HERE / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for r in rows:
        print(f"{r['company'][:28]:<29}{r['fiscal_year']} | " + " | ".join(
            f"{(r[f'{FIGURES[c]}_line'] or 'NOT FOUND')[:45]:<46}" for c in columns))
    print({FIGURES[c]: sum(bool(r[f"{FIGURES[c]}_line"]) for r in rows) for c in columns}, "of", len(rows))


if __name__ == "__main__":
    main(*sys.argv[1:])
