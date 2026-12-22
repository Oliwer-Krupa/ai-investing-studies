# Protocol: the half-life of an investment thesis

Written on 2026-12-22, before any outcome was computed. Changes made later are listed at the bottom.

## Question

People hold a stock for a reason that can be checked every year: "it keeps growing 20% a year", "it earns fat margins",
"it generates cash". How long do such reasons usually stay true?

## Data

- SEC `companyfacts.zip` (every XBRL fact in every filing, including companies that no longer exist) and
  `submissions.zip` (industry codes), downloaded 2026-12-22.
- Only original annual reports (form 10-K; a 10-K/A only if no original exists).
- One observation = one company and fiscal year. Values and their prior-year comparatives come from the **same filing**, so
  growth is measured like for like and with what investors saw that day, not with later restatements.
- Fiscal years 2010 to 2025. Start years: 2010 to 2024.
- Main universe: US-GAAP annual filers with revenue of at least $100M in the start year, excluding financials and real
  estate (SIC 6000-6799), where revenue and margins mean something else.

## Theses

"True in year t" is checked with annual figures only.

| Code | Thesis | True when |
|---|---|---|
| growth20 | "It grows at least 20% a year" | revenue growth >= 20% |
| growth10 | "It grows at least 10% a year" | revenue growth >= 10% |
| growing | "Revenue keeps growing" | revenue growth > 0 |
| margin20 | "It earns at least a 20% operating margin" | operating income / revenue >= 20% |
| profitable | "It makes an operating profit" | operating income > 0 |
| cash | "It generates free cash flow" | operating cash flow minus capex > 0 |
| expanding | "Margins keep expanding" | operating margin above the previous year's |

Plus one turnaround thesis, `turnaround`: the company has an operating loss in year t; how long until the first operating
profit?

## Measures

1. **Main:** for every company-year in which a thesis is true, the share still unbroken 1, 2, 3, 5 and 10 years later
   (Kaplan-Meier; "unbroken" = true in every year since). The **half-life** is the first year in which fewer than half are
   unbroken.
2. Companies that stop filing (acquired, bankrupt, private) are censored in the main estimate. Bounds: counting every
   disappearance as a break, and counting none of them as a break.
3. Point-in-time: the share for which the thesis is true again/still in year 1, 3, 5, whatever happened between.
4. **Track record:** probability that the thesis survives one more year, by the number of years it has already been true
   (1, 2, 3, 4, 5+).
5. **After the break:** when a thesis breaks after at least one true year, the share true again one year later, and at any
   time within three years.
6. 95% intervals: bootstrap over companies (not company-years), 1,000 draws.

## Expectations written in advance

- E1. growth20 has a half-life of one year: fewer than half of fast growers grow 20% again the next year.
- E2. margin20, profitable and cash last much longer than any growth thesis (half-life of at least five years).
- E3. expanding is the most fragile, close to a coin flip each year.
- E4. A longer track record raises the odds of another year, but growth20 stays below 75% even after three straight years.
- E5. After growth20 breaks, fewer than one in three companies are back above 20% a year later.
- E6. Fewer than half of companies with an operating loss make an operating profit within two years.

## Robustness checks (all reported, whatever they show)

Revenue floor of $1B; financials included; start years 2010-2016 vs 2017-2024; first year of a streak only; growth
thresholds 15%, 25% and 30%; excluding 2020 and 2021 as outcome years.

## Side question: do language models know these numbers?

Three Claude models (no tools) get the same questions in words ("Of US-listed companies with revenue above $100M that grew
at least 20% in a year, what percentage also grew at least 20% in the next year?") and answer with a percentage, 10 times each.
Expectation: E7. the models overestimate how long growth theses last.

## What this cannot show

No prices and no returns: a thesis can break and the stock can still do well. Growth includes acquisitions. XBRL starts
in 2009-2011, so this is one era with one pandemic. Nothing here is a statement about any particular company.

## Changes to this protocol

- 2026-12-22, before any outcome was computed: the start year must also report a public float above zero on the cover of
  its 10-K. Without this, wholly owned subsidiaries that file their own 10-K (about 7% of company-years) would count as
  companies that somebody can hold a thesis about.
- Same day, before any outcome: a year in which a needed figure is not tagged (about 17% of companies never tag operating
  income) counts as unknown. The observation is censored there, not counted as a break.
- 2026-12-22, after the results were known, and written down here only after a review: two descriptive numbers were added, the share of companies
  that grow 20% a year on average over 3, 5 and 10 years, and the share whose margin rises in the year after it fell. The "17%" in the line above
  was wrong: in the main universe 4% of companies never tag operating income.
- 2026-12-22, after an independent review by a second Claude session: the report now shows the half-lives for the first year of a streak next to the
  main table, and the full track record by years. No number was recomputed.
- 2026-12-22, after publication: a wider table (`base_rates.json`: ten metrics, every whole-percent threshold) was added for use in thesis-keeper. Same companies, years and
  rules. No expectations were written for it, and it changes no number in the report.
