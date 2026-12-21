from common.companyfacts import annual_rows, fiscal_year


def fact(start, end, val, accn="A-1", form="10-K", filed="2021-02-20"):
    return {"start": start, "end": end, "val": val, "accn": accn, "form": form, "filed": filed, "fy": 2020, "fp": "FY"}


def company(concepts, dei=None):
    facts = {"us-gaap": {name: {"units": {"USD": rows}} for name, rows in concepts.items()}}
    if dei:
        facts["dei"] = {"EntityPublicFloat": {"units": {"USD": dei}}}
    return {"cik": 1, "entityName": "Test Co", "facts": facts}


FY20 = ("2020-01-01", "2020-12-31")
FY19 = ("2019-01-01", "2019-12-31")
FY21 = ("2021-01-01", "2021-12-31")


def test_values_and_comparatives_come_from_the_same_filing():
    data = company({"Revenues": [
        fact(*FY19, 90, accn="A-0", filed="2020-02-20"),
        fact(*FY20, 120), fact(*FY19, 100),  # the 2020 filing restates 2019 from 90 to 100
    ]})
    rows = annual_rows(data)
    assert [(r["period_end"], r["revenue"], r["revenue_prior"]) for r in rows] == [
        ("2019-12-31", 90, None), ("2020-12-31", 120, 100)]


def test_quarterly_facts_inside_a_10k_are_ignored():
    data = company({"Revenues": [fact("2020-10-01", "2020-12-31", 30), fact(*FY20, 120), fact(*FY19, 100)]})
    assert annual_rows(data)[0]["revenue"] == 120


def test_a_52_53_week_year_is_annual_and_has_a_comparative():
    data = company({"Revenues": [fact("2019-12-29", "2021-01-02", 106), fact("2018-12-30", "2019-12-28", 100)]})
    row = annual_rows(data)[0]
    assert (row["revenue"], row["revenue_prior"]) == (106, 100)


def test_total_revenue_wins_over_a_part_of_it_and_the_concept_is_the_same_in_both_years():
    data = company({
        "Revenues": [fact(*FY20, 200), fact(*FY19, 180)],
        "RevenueFromContractWithCustomerExcludingAssessedTax": [fact(*FY20, 150), fact(*FY19, 100)]})
    row = annual_rows(data)[0]
    assert (row["revenue"], row["revenue_prior"], row["revenue_concept"]) == (200, 180, "Revenues")


def test_larger_concept_wins_even_when_it_is_not_first_in_the_list():
    data = company({
        "Revenues": [fact(*FY20, 20), fact(*FY19, 18)],
        "SalesRevenueNet": [fact(*FY20, 150), fact(*FY19, 100)]})
    assert annual_rows(data)[0]["revenue_concept"] == "SalesRevenueNet"


def test_a_concept_without_a_comparative_loses_to_one_that_has_it():
    data = company({
        "Revenues": [fact(*FY20, 201)],
        "SalesRevenueNet": [fact(*FY20, 200), fact(*FY19, 100)]})
    row = annual_rows(data)[0]
    assert (row["revenue"], row["revenue_prior"]) == (200, 100)


def test_the_original_filing_wins_over_an_amendment_and_an_amendment_fills_a_hole():
    data = company({"Revenues": [
        fact(*FY20, 120), fact(*FY20, 125, accn="A-2", form="10-K/A", filed="2021-06-01"),
        fact(*FY21, 130, accn="A-3", form="10-K/A", filed="2022-06-01")]})
    assert [(r["period_end"], r["revenue"], r["form"]) for r in annual_rows(data)] == [
        ("2020-12-31", 120, "10-K"), ("2021-12-31", 130, "10-K/A")]


def test_quarterly_reports_and_foreign_forms_are_ignored():
    data = company({"Revenues": [fact(*FY20, 120, form="10-Q"), fact(*FY20, 120, form="20-F")]})
    assert annual_rows(data) == []


def test_other_metrics_and_public_float():
    data = company({
        "Revenues": [fact(*FY20, 120), fact(*FY19, 100)],
        "OperatingIncomeLoss": [fact(*FY20, 12), fact(*FY19, -5)],
        "NetCashProvidedByUsedInOperatingActivities": [fact(*FY20, 20)],
        "PaymentsToAcquirePropertyPlantAndEquipment": [fact(*FY20, 7)]},
        dei=[{"end": "2020-06-30", "val": 5000, "accn": "A-1", "form": "10-K", "filed": "2021-02-20"}])
    row = annual_rows(data)[0]
    assert (row["op_income"], row["op_income_prior"], row["ocf"], row["capex"], row["float"]) == (12, -5, 20, 7, 5000)


def test_a_year_dated_after_the_filing_is_a_tagging_error():
    data = company({"Revenues": [fact(*FY20, 120), fact("2021-01-01", "2021-12-31", 999)]})
    assert annual_rows(data)[0]["period_end"] == "2020-12-31"


def test_fiscal_year_follows_the_compustat_convention():
    assert fiscal_year("2024-01-31") == 2023
    assert fiscal_year("2024-05-31") == 2023
    assert fiscal_year("2024-06-30") == 2024
    assert fiscal_year("2024-12-31") == 2024


def test_a_file_without_a_company_number_uses_the_number_from_its_name():
    data = company({"Revenues": [fact(*FY20, 120)]})
    del data["cik"]
    assert annual_rows(data, cik=77)[0]["cik"] == 77
