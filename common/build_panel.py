"""Build data/panel.csv.gz from the SEC's bulk archives.

    python -m common.build_panel data/raw/companyfacts.zip data/raw/submissions.zip

Both archives are public: https://www.sec.gov/search-filings/edgar-application-programming-interfaces
"""

from __future__ import annotations

import re
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import orjson
import pandas as pd

from common.companyfacts import annual_rows

OUT = Path("data/panel.csv.gz")
WORKERS = 4


def _part(args: tuple[str, str, list[str]]) -> list[dict]:
    facts_zip, submissions_zip, names = args
    rows = []
    with zipfile.ZipFile(facts_zip) as facts, zipfile.ZipFile(submissions_zip) as submissions:
        known = set(submissions.namelist())
        for name in names:
            raw = facts.read(name)
            if b'"10-K' not in raw:
                continue
            company = annual_rows(orjson.loads(raw), cik=int(re.search(r"\d+", name)[0]))
            if not company:
                continue
            about = orjson.loads(submissions.read(name)) if name in known else {}
            for row in company:
                rows.append({**row, "sic": about.get("sic") or None, "industry": about.get("sicDescription") or None,
                             "ticker": (about.get("tickers") or [None])[0], "entity": about.get("name") or row["name"]})
    return rows


def main(facts_zip: str, submissions_zip: str) -> None:
    with zipfile.ZipFile(facts_zip) as z:
        names = z.namelist()
    parts = [(facts_zip, submissions_zip, names[i::40]) for i in range(40)]
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = [row for part in pool.map(_part, parts) for row in part]
    panel = pd.DataFrame(rows).sort_values(["cik", "period_end"])
    OUT.parent.mkdir(exist_ok=True)
    panel.to_csv(OUT, index=False, compression={"method": "gzip", "mtime": 0})
    print(f"{len(panel):,} company-years, {panel['cik'].nunique():,} companies -> {OUT}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
