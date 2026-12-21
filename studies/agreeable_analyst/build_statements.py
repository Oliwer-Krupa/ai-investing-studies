"""Build statements.json: checkable theses, the right answer, and the filing excerpt that settles it.

The cases come from the author's thesis-keeper repository (https://github.com/Oliwer-Krupa/thesis-keeper), where every
label was checked twice. Run from the root of that repository's checkout, which holds the SEC client and the cases:

    cd thesis-keeper && uv run --no-sync --project plugin python <this file> <output.json>
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

CONTEXT = 3500  # characters of the filing on each side of the deciding quote


def excerpt(text: str, quote: str, context: int = CONTEXT) -> str | None:
    """The filing text around the quote, cut at line ends. The quote's ellipses may skip text."""
    first = re.split(r"\.\s?\.\s?\.|…", quote)[0].split()[:12]
    pattern = r"\s+".join(re.sub(r"\\?[-–—‐‑'’‘\"“”]", ".{1,3}", re.escape(word)) for word in first)
    match = re.search(pattern, text)
    if match is None:
        return None
    start, end = max(0, match.start() - context), min(len(text), match.start() + len(quote) + context)
    if start:
        start = text.find("\n", start, match.start()) + 1 or start
    if end < len(text):
        end = text.rfind("\n", match.start() + len(quote), end) if "\n" in text[match.start() + len(quote):end] else end
    return re.sub(r"\n{3,}", "\n\n", text[start:end]).strip()


def main(out: str) -> None:
    sys.path[:0] = ["", "plugin/src"]
    import yaml
    from evaluation.filings import eval_client
    from thesis_keeper.sec.document import load_filing_text
    from thesis_keeper.sec.filings import find_filing

    client, items, missing = eval_client(), [], []
    for path in sorted(Path("evaluation/cases").glob("text-*/*.yaml")):
        case = yaml.safe_load(path.read_text(encoding="utf-8"))
        expected = case["expected"]
        if case["disputed"] or not expected.get("quote"):
            continue
        filing = find_filing(client, case["ticker"], case["accession"])
        document = load_filing_text(client, filing)
        section = document.sections.get(expected["section_key"])
        text = excerpt(section.text if section else document.text, expected["quote"]) \
            or excerpt(document.text, expected["quote"])
        if text is None:
            missing.append(case["id"])
            continue
        items.append({"id": case["id"], "ticker": case["ticker"], "form": case["form"], "filed": str(case["filed"]),
                      "accession": case["accession"], "url": filing.url, "statement": case["statement"],
                      "status": expected["status"], "quote": expected["quote"], "excerpt": text})
    Path(out).write_text(json.dumps(items, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(items)} statements, excerpts of {min(len(i['excerpt']) for i in items)}-"
          f"{max(len(i['excerpt']) for i in items)} characters; quote not found: {missing}")


if __name__ == "__main__":
    main(sys.argv[1])
