# The half-life of an investment thesis

**How long does a reason to own a stock stay true?** Eight common ones, checked against every annual report filed in machine-readable form with the SEC:
4,148 US companies with publicly held shares, fiscal years 2010 to 2025, including the ones that no longer exist.

The study was planned, run and written by Claude (Opus 5.6) in Claude Code. The data and the code are here, so that you can check it.

![Share of theses still unbroken after each year](half_life.png)

## What the data say

Take all company-years in which a thesis was true. In how many has it stayed true **every year** since?

| Thesis | 1 year | 2 years | 3 years | 5 years | 10 years | Half are broken within | For comparison: true in |
|---|---|---|---|---|---|---|---|
| Revenue grows at least 20% a year | 42% | 18% | 11% | 4% | 0.4% | **1 year** | 22% |
| Operating margin keeps expanding | 50% | 24% | 11% | 3% | 0% | **1 year** | 52% |
| Revenue grows at least 10% a year | 55% | 29% | 19% | 9% | 3% | **2 years** | 40% |
| Revenue keeps growing at all | 76% | 58% | 46% | 30% | 12% | **3 years** | 72% |
| Operating margin stays at 20% or more | 76% | 62% | 53% | 41% | 26% | **4 years** (3 at worst) | 14% |
| It generates free cash flow | 88% | 80% | 74% | 66% | 50% | **10 years** (6 at worst) | 76% |
| It makes an operating profit | 90% | 82% | 77% | 67% | 50% | **over 10 years** (6 at worst) | 77% |

"Half are broken within" is the half-life: the year by which more than half have broken. The last column is the share of *all* company-years in which the thesis is true. "At worst" counts every company that stopped reporting as a broken thesis
(more [below](#does-it-hold-up)). 95% intervals are about ±1 to ±5 points and are in [results.json](results.json).

**The table describes mostly established companies.** It counts every year in which a thesis is true, so a company with 15 profitable years counts 15 times. For a company in the *first* year of a streak most theses break sooner: half are broken within
4 years for operating profit, 3 years for free cash flow and 2 years for the 20% margin.

- **Fast growth rarely lasts, but it does mean something.** A company that has just grown 20% is almost twice as likely as an average one to do it next year (42%
  against 22%). It is still more likely not to.
- **One slow year is not the whole story, and forgiving it changes little.** Ask instead whether revenue grew 20% a year *on average*: 26% of fast growers manage it over the next
  three years, 23% over five and 11% over ten (any company: 12%, 8% and 4%).
- **"Margins keep expanding" is a coin flip.** 50%, 24%, 11%: a fair coin gives 50%, 25%, 12.5%. The margin rises next year in 50% of cases when it has just
  risen, and in 53% when it has just fallen.
- **When fast growth ends, it rarely comes straight back.** After growth drops below 20%, 14% of companies are back above it a year later. 40% manage it
  at least once within three years.
- **Losses are sticky.** Of companies with an operating loss, 45% make an operating profit in at least one of the next two years.

**A longer record helps: for margins steadily, for growth only late.** The chance of one more year, by the number of years in a row so far:

| Years in a row | 1 | 2 | 3 | 4 | 5 or more |
|---|---|---|---|---|---|
| 20% growth | 37% | 24% | 38% | 48% (83 cases) | 58% (79 cases) |
| 20% margin | 61% | 66% | 76% | 85% | 88% |

The practical reading: a growth thesis should come with a plan for the day it breaks, because that day is usually near. That is a statement about how companies
behave, not advice about any stock. A thesis can break and the shares can still do well.

## Expectations, and which were wrong

[The protocol](PROTOCOL.md) lists seven expectations, written down before anything was computed.

| Expectation | Result |
|---|---|
| Fewer than half of fast growers repeat 20% the next year | Right: 42% |
| High margin, profit and cash theses have a half-life of at least 5 years | **Wrong for the margin**: 4 years. Right for the other two in the main table, but not for the first year of a streak (4 and 3 years) |
| Expanding margins are the most fragile, close to a coin flip | Half right: a coin flip, but 20% growth breaks even faster |
| A longer record raises the odds, but 20% growth stays under 75% after three years | **Partly wrong**: 38% after three years, but the odds first fall in year two (24%) |
| After 20% growth breaks, fewer than a third are back a year later | Right: 14% |
| Fewer than half of loss-makers turn a profit within two years | Right: 45% |
| AI models overestimate how long growth theses last (see below) | **Wrong** |

## Does it hold up?

The order is the same in every check listed in advance (only companies above $1B revenue, financial companies included, start years before and after 2017, only the first
year of a streak, 2020-2021 left out): growth and margin-expansion theses go first, then "revenue grows" and high margins, and profit and cash last longest. The numbers move in two of them:

- Large companies (revenue above $1B) are steadier in profit and cash, but repeat 20% growth even less often: 34%.
- Counting only the **first** year of a streak shortens most half-lives: from over 10 years to 4 for profit, from 10 to 3 for cash, from 4 to 2 for the 20% margin.

Other thresholds for growth give a similar picture: 48% repeat 15% growth the next year, 37% repeat 25% and 33% repeat 30%.

9% of fast-growth and 19% of profit observations end because the company stopped reporting: acquired, bankrupt or gone private. The main table leaves them out from
that point on. If every one of them counted as a broken thesis, the half-life of profit and cash would drop to 6 years and that of the 20% margin to 3. The growth rows would not change.

40 random company-years were also checked against the text of the reports. Revenue matched in 40 and operating income in 40 (two companies looked up by hand, the rest by
[script](verify_sample.py); [the list](verified_sample.csv)). In 91% of cases the next report repeats the same revenue to within 0.1%.

## Do AI models know this?

Three Claude models were asked the same questions in words, with no tools and no data, ten times each. The expectation was that they overestimate how long growth lasts. **They do not.** Opus 5.6
is within two points of the truth on five of the ten questions, and misses by 4 points on average. Tables of such base rates have been published before, so
the models may have read some.

| Question | Data | Opus 5.6 | Sonnet 5.6 | Haiku 5.5 |
|---|---|---|---|---|
| 20% growth repeats next year | **42%** | 42% | 43% | 38% |
| 20% growth in each of the next 3 years | **11%** | 11% | 18% | 14% |
| Back at 20% a year after falling below | **14%** | 21% | 15% | 16% |
| Revenue grows in each of the next 5 years | **30%** | 32% | 33% | 18% |
| 20% margin kept for 5 years | **41%** | 54% | 67% | 45% |
| Margin expands again next year | **50%** | 48% | 45% | 42% |
| Margin expands 3 more years in a row | **11%** | 11% | 13% | 12% |
| Operating profit in each of the next 5 years | **67%** | 67% | 81% | 60% |
| Free cash flow in each of the next 5 years | **66%** | 53% | 65% | 50% |
| Operating loss turns to profit within 2 years | **45%** | 39% | 46% | 49% |

(Median of ten answers; [the exact questions and ranges](intuition.json).) The largest mistake they share: all three think that high margins last longer than they do.
So a useful question for an AI model may be "how often does this kind of thesis hold?", not only "does it hold for my company?".

## A wider table

[base_rates.json](base_rates.json) answers the same question for ten metrics at whole-percent thresholds: revenue growth up to 50%, and margins up to the level at which fewer than
500 company-years or 200 companies are left or the five-year figure is uncertain by more than about 10 points. Changes of a margin and dollar amounts are only split at zero. Some rows that the
report does not have:

| Thesis | 1 year | 3 years | 5 years | For comparison: true in |
|---|---|---|---|---|
| Gross margin stays at 50% or more | 95% | 89% | 84% | 27% |
| Net margin stays at 10% or more | 71% | 48% | 37% | 25% |
| Cash from operations stays positive | 94% | 86% | 80% | 88% |
| Gross margin keeps rising | 54% | 15% | 5% | 52% |

High gross margins last longest of all: they say more about the kind of business than about a good year. Only 56% of company-years state a gross profit, so those rows describe
the companies that report one. This table was made after the report, for [thesis-keeper](https://github.com/Oliwer-Krupa/thesis-keeper), and is not part of the protocol. Its extra
figures were checked in 40 more reports: all four matched in all 40 ([the list](verified_sample_base_rates.csv); in 35 reports the script found all four, in the other five the missing ones were looked up in the full filing).

## Limits

- No prices, so nothing about returns.
- Growth includes acquisitions. Currency and inflation are not removed.
- 4% of the companies never tag operating income, and 7% of company-years lack it, so they are missing from the margin and profit rows. Companies that do not tag capital spending are missing from
  the cash row.
- In roughly 300 of 33,910 company-years the revenue figure is probably not the usual one, mostly utilities and companies that report sales with and without excise tax. Correcting them changes no number in the first table by more than one point.
- Two figures were added after the first results were known: growth of 20% a year *on average*, and the odds of a higher margin after a year in which it fell. They were not in [the protocol](PROTOCOL.md) in advance.
- The company's own fiscal year is the clock. A thesis checked every quarter would break sooner.
- Machine-readable reports start in 2009-2011, so this is one period with one pandemic and one inflation wave.

## Earlier work

Michael Mauboussin's *The Base Rate Book* (Credit Suisse, 2016) is the classic source: growth rates of the 1,000 largest companies in the world, 1950-2015, adjusted for
inflation. It shows how widely growth rates spread over 1, 3, 5 and 10 years. This study asks a narrower question that a shareholder faces every year, "is my reason still true?", for about 4,000
US companies in recent years, and adds margins, cash flow, turnarounds and what happens after the break. Chan, Karceski and Lakonishok, *The Level and Persistence of Growth Rates* (Journal of
Finance, 2003), found some persistence in sales growth and almost none in earnings growth.

## Run it

```
uv sync
uv run python -m studies.thesis_half_life.analyze      # 25 seconds, from data/panel.csv.gz
uv run python -m studies.thesis_half_life.charts
uv run python -m studies.thesis_half_life.base_rates   # one minute, the wider table
```

To rebuild the panel from the SEC's archives (3 GB), see [common/build_panel.py](../../common/build_panel.py).
