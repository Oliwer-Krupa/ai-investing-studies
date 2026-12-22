# Protocol: is your AI backtest cheating?

Written on 2026-12-22 after a small pilot (below) and before the main run. Later changes are listed at the bottom.

## Question

People test AI stock pickers on past years. But a model trained on those years may already know how they ended. How much of a
model's skill at "forecasting" the past is memory? Does telling it not to peek help?

## Idea

Anthropic publishes when each model's training data end. The same question about the same company is therefore answerable from memory
by one model and not by another. The annual reports used here were filed in windows that lie between those dates.

| Model | Training data end |
|---|---|
| Haiku 4.5 | July 2025 |
| Opus 4.6 | August 2025 |
| Opus 4.8 | January 2026 |
| Opus 5 | May 2026 |
| Haiku 5.5 | June 2026 |
| Opus 5.6 | October 2026 |

Report windows: February-March 2023, 2024, 2025 and 2026; September-December 2025; July-September 2026; November-December 2026.

## Items

638 company-years from SEC data: US filers, no financials, revenue of at least $100M, up to 32 large (from $10B), 32 mid ($1-10B) and
32 small companies per window, drawn at random. Four years of revenue are the history, the next year is the answer (as first
reported). Company-years whose history was later restated by more than 1% are left out. Questions go in batches of up to 12
companies from the same window. All tools are off; effort is `medium` where the setting exists (all but Haiku 4.5).

## Conditions

1. `anonymous`: no name, no dates, amounts multiplied by a random factor.
2. `named`: company name, real dates and amounts.
3. `warned`: as `named`, plus "treat the forecast date as today ... if you remember the actual figure, do not use it".
4. `recall`: no history; "from memory, what revenue did this company report?", null allowed.
5. `identify`: the history without name and dates but with real amounts; "which company is this?" (For Opus 5.6 also with scaled
   amounts, as a check that scaling hides the company.)

## Measures

- **Recall:** share of companies whose revenue is stated from memory within 0.5%.
- **Memory advantage:** share of companies for which the named forecast is closer to the truth than the anonymous one (ties count half; 50% = no
  advantage), and the median error of both. Same for `warned`.
- Each model-window pair is **known** (window ends before the training data end), **partly known** (reports filed up to 12
  months after the training end, so part of the year was already public) or **unknown** (later).
- Averages give the three size groups equal weight. 95% intervals: bootstrap over companies.
- Baseline: "next year grows like last year".

## Expectations written in advance

- E1. Recall is above 80% for Opus 5.6 in known windows and below 5% in windows after the training end, for every model.
- E2. In known windows the named forecast beats the anonymous one for clearly more than half of companies (interval above 50%).
- E3. The warning does not remove the advantage: `warned` stays above 50% in known windows.
- E4. In unknown windows the advantage is gone (interval includes 50%).
- E5. Recall is lower for small companies and for Haiku models.
- E6. Opus 5.6 names at least a quarter of companies from four bare revenue figures.

## The pilot, and what it already showed

36 companies outside the main sample, three windows, four models, conditions 1-4. Opus 5.6 recalled 24 of 24 revenues before its training
end to within 0.1%, and answered null to all 12 after it. Named forecasts had roughly half the error of anonymous ones for the
newest model, also in the partly known window, which is why "partly known" is a separate group. The expectations are informed by
this.

## What this cannot show

Revenue, not stock prices: nothing here is a trading result. Only Claude models. Current company names are used, which for
renamed companies is itself a small hint. A named prompt also carries fair information (the industry, the year); the unknown
windows show how much that is worth.

## Changes to this protocol

- 2026-12-22, minutes after the start of the main run and before any answer was looked at: `identify` is asked only of Opus 5.6,
  Opus 5 and Haiku 5.5. The older models spent more than seven minutes on a single such question. Only E6 uses this condition.
- 2026-12-22, after the answers of the four newer models had been looked at: a sixth condition, `recall_forced`, asks the `recall`
  question for the three 2026 windows without allowing "null". It checks whether a model that says it does not know really does not know.
- Same time: two descriptive numbers were added to the analysis, the share of forecasts that hit the real figure within 0.5%, and all
  measures by report window. No expectation was changed.
- Same time: `identify` with scaled amounts is asked of Opus 5 and Haiku 5.5 too, not only of Opus 5.6.
- Not mentioned above: Claude Code adds today's date (22 December 2026) to every prompt, so in every condition a model could tell that the
  years in question are over.
- 2026-12-22, about an hour later: the first `recall_forced` answers showed that models do know some figures to which they answer "null".
  The condition is therefore asked for all seven windows, not only for 2026.
- 2026-12-22, while writing the report: the analysis also splits the advantage of a name by whether the model can state the exact figure
  (`by_recall`). One batch that Opus 4.8 answered in the `identify` condition before the first change above is left out.
- 2026-12-22, 03:25, after all forecasts had been seen: a comparison of models trained before and after each report on the same questions
  (`same_questions`). It was not in the protocol. This line was added later, after a review noticed that it was missing.
- 2026-12-22, after an independent review by a second Claude session: the split by exact recall was dropped from the report. Added: a version of
  that comparison with the question and the model both held fixed (`adjusted`), the comparison of older and newer models for years all six had read,
  and the gain in exact hits by model (`exact_gain`). They changed the conclusion: the first draft called the effect of memory "real but moderate, 7
  points". The report now says that its size could not be measured.
