"""Annual figures, one row per company and fiscal year, from the SEC's bulk `companyfacts.zip`."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Any

REVENUE = ("Revenues", "RevenuesNetOfInterestExpense", "SalesRevenueNet",
           "RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax",
           "SalesRevenueGoodsNet", "SalesRevenueServicesNet")
FLOWS = {
    "gross_profit": ("GrossProfit",),
    "op_income": ("OperatingIncomeLoss",),
    "net_income": ("NetIncomeLoss", "ProfitLoss"),
    "ocf": ("NetCashProvidedByUsedInOperatingActivities",
            "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"),
    "capex": ("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"),
}
ANNUAL_DAYS = range(345, 386)
FORMS = ("10-K", "10-K405", "10-K/A")


def _days(start: str, end: str) -> int:
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def fiscal_year(period_end: str) -> int:
    """Years ending January to May belong to the previous year (the Compustat convention)."""
    year, month = int(period_end[:4]), int(period_end[5:7])
    return year if month >= 6 else year - 1


def _annual_by_filing(data: dict[str, Any]) -> tuple[dict[str, dict[str, dict[str, float]]], dict[str, dict[str, str]]]:
    """values[accession][concept][period end] for annual periods, and form and filing date of each accession."""
    wanted = set(REVENUE).union(*FLOWS.values())
    values: dict[str, dict[str, dict[str, float]]] = defaultdict(lambda: defaultdict(dict))
    meta: dict[str, dict[str, str]] = {}
    for concept, body in data.get("facts", {}).get("us-gaap", {}).items():
        if concept not in wanted:
            continue
        for f in body.get("units", {}).get("USD", []):
            if f.get("form") not in FORMS or "start" not in f or f["end"] > f["filed"]:
                continue
            if _days(f["start"], f["end"]) + 1 not in ANNUAL_DAYS:
                continue
            values[f["accn"]][concept].setdefault(f["end"], f["val"])
            meta[f["accn"]] = {"form": f["form"], "filed": f["filed"]}
    return values, meta


def _prior_end(ends: dict[str, float], period_end: str, years: int = 1) -> str | None:
    low, high = 365 * years - 20, 365 * years + 20
    hits = [e for e in ends if low <= _days(e, period_end) <= high]
    return max(hits) if hits else None


def _pick(by_concept: dict[str, dict[str, float]], concepts: tuple[str, ...], period_end: str, *,
          largest: bool) -> tuple[str | None, float | None, float | None]:
    """The concept, its value and its prior-year value. A concept with a comparative beats one without."""
    found = []
    for order, concept in enumerate(concepts):
        ends = by_concept.get(concept, {})
        if period_end in ends:
            prior = _prior_end(ends, period_end)
            found.append((prior is not None, ends[period_end] if largest else 0, -order, concept,
                          ends[period_end], ends[prior] if prior else None))
    if not found:
        return None, None, None
    best = max(found)
    return best[3], best[4], best[5]


def annual_rows(data: dict[str, Any], cik: int | None = None) -> list[dict[str, Any]]:
    values, meta = _annual_by_filing(data)
    floats: dict[str, float] = {}
    for f in data.get("facts", {}).get("dei", {}).get("EntityPublicFloat", {}).get("units", {}).get("USD", []):
        floats[f["accn"]] = max(f["val"], floats.get(f["accn"], 0))
    best: dict[str, tuple] = {}
    for accn, by_concept in values.items():
        period_end = max(e for ends in by_concept.values() for e in ends)
        rank = (meta[accn]["form"] == "10-K/A", meta[accn]["filed"], accn)
        if period_end not in best or rank < best[period_end]:
            best[period_end] = rank
    rows = []
    for period_end, (_, filed, accn) in sorted(best.items()):
        by_concept = values[accn]
        concept, revenue, prior = _pick(by_concept, REVENUE, period_end, largest=True)
        row = {"cik": int(data.get("cik") or cik), "name": data.get("entityName", ""), "accn": accn, "form": meta[accn]["form"],
               "filed": filed, "period_end": period_end, "fy": fiscal_year(period_end), "revenue": revenue,
               "revenue_prior": prior, "revenue_concept": concept, "float": floats.get(accn)}
        for name, concepts in FLOWS.items():
            _, row[name], row[f"{name}_prior"] = _pick(by_concept, concepts, period_end, largest=False)
        rows.append(row)
    return rows
