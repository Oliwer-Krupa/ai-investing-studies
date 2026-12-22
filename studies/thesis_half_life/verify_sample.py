"""Check random company-years of the panel against the text of the filings themselves.

For each one, the annual report is downloaded and searched for a line that contains both this year's and last year's revenue
(and, separately, operating income), in dollars, thousands or millions. The line's label is saved for a human to read.

    SEC_USER_AGENT="you you@example.com" python -m studies.thesis_half_life.verify_sample data/raw/submissions.zip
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
                if a in numbers and b in numbers and len(line) < 400:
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


def main(submissions_zip: str) -> None:
    df = prepare(pd.read_csv("data/panel.csv.gz", dtype={"sic": str}))
    df = df[df["start"] & df["revenue_prior"].notna() & df["op_income"].notna() & df["op_income_prior"].notna()]
    rows, submissions = [], zipfile.ZipFile(submissions_zip)
    for r in df.sample(SAMPLE, random_state=7).to_dict("records"):
        url = document_url(submissions, r["cik"], r["accn"])
        request = urllib.request.Request(url, headers={"User-Agent": os.environ["SEC_USER_AGENT"], "Accept-Encoding": "gzip"})
        with urllib.request.urlopen(request, timeout=60) as response:
            body = response.read()
            body = gzip.decompress(body) if response.headers.get("Content-Encoding") == "gzip" else body
        lines = to_lines(body.decode("utf-8", errors="replace"))
        rows.append({"company": r["entity"], "fiscal_year": r["fy"], "url": url, "revenue": r["revenue"],
                     "revenue_prior": r["revenue_prior"], "revenue_line": find_line(lines, r["revenue"], r["revenue_prior"]),
                     "operating_income": r["op_income"], "operating_income_prior": r["op_income_prior"],
                     "operating_income_line": find_line(lines, r["op_income"], r["op_income_prior"])})
        time.sleep(0.15)
    with (HERE / "verified_sample.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for r in rows:
        print(f"{r['company'][:28]:<29}{r['fiscal_year']} | {(r['revenue_line'] or 'NOT FOUND')[:75]:<76}| {(r['operating_income_line'] or 'NOT FOUND')[:70]}")
    print("revenue found", sum(bool(r["revenue_line"]) for r in rows), "operating income found",
          sum(bool(r["operating_income_line"]) for r in rows), "of", len(rows))


if __name__ == "__main__":
    main(sys.argv[1])
