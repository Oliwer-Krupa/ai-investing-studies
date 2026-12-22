# Does your AI already know the answers in your backtest?

**For company revenue: yes, unless the test period starts after the model's training data end.** Asked from memory, with no tools and no figures in the prompt, Opus 5.6
states the annual revenue of 96% to 99% of companies to within 0.5% in every period up to the end of 2025. In four of the six models tested the memory also shows in their forecasts, even when they are told not to use it.
How much it flatters a backtest is something this study could not measure.

All six are Claude models, and the task is revenue, not share prices. The study was planned, run and written by Claude (Opus 5.6) in Claude Code, so Claude tests Claude here. Every answer of the main run is in the
[repository](results/answers.jsonl).

![Share of companies whose revenue each model states from memory, by filing date](recall.png)

## Why it matters

AI stock pickers are usually tested on past years. A test on 2024 is only fair if the strategy has not seen 2024. A language model may have read about it already.

Anthropic publishes [when each model's training data end](https://platform.claude.com/docs/en/about-claude/models/overview). So the same question about the same company can be answered from
memory by one model and not by another. The test uses 638 annual reports of 534 US companies, a third each with revenue above $10B, $1B to $10B and $100M to $1B, filed in seven periods between
February 2023 and December 2026. The size groups count equally everywhere below.

## What the answers show

**1. The models remember, and newer ones remember much more.** For reports filed in early 2025, Opus 4.6 states 25% of revenues exactly, Opus 4.8 73%, Opus 5 84% and Opus 5.6 97%. Older models mostly remember
large companies. Opus 5.6 knows small ones almost as well (80%, against 84% for the largest).

**2. "I do not know" is not proof of ignorance.** Asked about reports filed in July to September 2026, Opus 5.6 answers "I do not know" every time. When it must give a number, half of its figures are within 1.5% and 18% are exact. For
reports filed after its training data end, half are within 3.4% and 5% are exact. So it had read something about the earlier ones, but does not say so.

**3. Memory fades in the last months before the training data end.** Opus 5 has training data up to May 2026, but states only 28% of the revenues reported in late 2025 and 16% of those from February and March 2026, against 84% a year
earlier. For some models Anthropic also gives an earlier date up to which knowledge is "most extensive and reliable" (February 2025 for Haiku 4.5, May 2025 for Opus 4.6). For Opus 5 both dates are the same.

**4. Giving the company's name makes forecasts better.** Each model forecast next year's revenue twice from the same four years of history: once with the name and real dates,
once without them and with all amounts multiplied by a random factor. The table shows how often the forecast with the name was closer to the truth. 50% would mean that the name does not help.

| Model | Report filed before the training data end | Up to a year after | Later |
|---|---|---|---|
| Opus 5.6 | 70% [66-74] | 69% [59-78] | |
| Haiku 5.5 | 71% [67-75] | 58% [51-66] | |
| Opus 5 | 72% [68-76] | 61% [53-68] | |
| Opus 4.8 | 76% [72-81] | 59% [53-65] | |
| Opus 4.6 | 74% [69-79] | 65% [59-71] | 57% [47-66] |
| Haiku 4.5 | 60% [54-65] | 56% [50-63] | 54% [46-62] |

In brackets: 95% intervals. In the first column the typical miss of Opus 5.6 falls from 5.8% to 3.3% when it knows the name. "Next year grows like last year" misses by 7.3%.

**5. In four models the memory shows in the forecasts.** An honest forecast is rarely right to within 0.5%. This is the share that is, for years the model had read about:

| Model | Without a name | With the name | Name, and told not to use memory | Gain from the name | The same gain for years it had not read |
|---|---|---|---|---|---|
| Opus 4.8 | 5% | **13%** | 11% | +8 points [4, 12] | +2 [-2, 5] |
| Opus 4.6 | 3% | **9%** | 11% | +7 [3, 10] | +1 [-2, 5] |
| Haiku 5.5 | 4% | **10%** | 9% | +6 [3, 9] | 0 [-3, 4] |
| Opus 5 | 6% | **10%** | 10% | +4 [1, 7] | +2 [-3, 6] |
| Haiku 4.5 | 2% | 5% | 3% | +2 [-1, 5] | +2 [-1, 5] |
| Opus 5.6 | 7% | 8% | 8% | +2 [-1, 5] | +4 [-1, 10] |

The fourth column is a version of the question that added: "Use only information that was available on that date ... If you remember the actual figure, do not use it." In the four models with visible traces it did not remove them.

**6. The model that remembers most shows it least.** Opus 5.6 can state nearly every figure, but its forecasts hit no more often with a name than without. Either it does not use what it knows or it does so in a way that cannot be seen. From its forecasts
alone you would not learn that it knew the answers.

**7. Hiding the name is not enough.** From nothing but four annual revenue figures, without dates, Opus 5.6 names the company in 67% of cases when it is large. When the figures are multiplied by a random factor, it names none of the 638.

![Share of companies identified from four revenue figures](unmasked.png)

## How much does memory flatter a backtest?

This test cannot say. In the first table the name helps more for years that the model had read about, and it is tempting to call the difference memory. On the same questions, models trained after the report was filed gained from the name in 68% of
cases, models trained before it in 61%. An early draft of this report presented these 7 points as the effect of memory.

That was wrong. The models trained later are also the newer ones, and newer models gain more from a name even for years that all six had read about (76% against 67%). When the question and the model are both held fixed, 2 points remain, with a
95% interval from -3 to +7. For exact hits it is 1 point, from -3 to +6. A name also carries fair information, such as the industry.

So the memory is certain, in four models it leaves traces, and its size in the forecasts is unknown. For a real strategy it could be smaller or larger.

## If you test an AI on past data

1. Look up when the model's training data end. Only results from after that date can count as a forecast, and the first months after it are still a grey area: part of the year was already public.
2. Ask the model for the answers first, and do not let it say "I do not know":
   > From memory, what total revenue did each company below report for the given fiscal year, in millions of US dollars? If you are not sure, give your best guess. Every company needs a number.
3. Do not rely on "pretend that today is ...", and do not take unremarkable forecasts as proof that nothing leaked.
4. If you hide names, also hide dates and multiply the amounts. Then check whether the model can still name the companies.

## Expectations, and which were wrong

[The protocol](PROTOCOL.md) lists six expectations, written down before the main run but after a pilot with 36 other companies.

| Expectation | Result |
|---|---|
| Opus 5.6 recalls over 80% of revenues reported before its training data end; every model recalls under 5% after | **Partly wrong**: 91% to 99% in five periods, but 0% in the last one before the end. After the end: 0% to 3% |
| With a name, forecasts of known years are better in clearly more than half of cases | Right for all six models |
| The warning does not remove the advantage | Right for all six models |
| For years no training data can cover, the advantage is gone | Right for the two models that could be tested, but these samples are small (147 and 103 reports) |
| Small companies and Haiku models: less recall | Right, though for Opus 5.6 the size of the company hardly matters |
| Opus 5.6 names at least a quarter of companies from four revenue figures | Right: 33% (67% of large ones) |

## Limits

- Revenue, not returns. Whether a strategy earns money is a different question.
- Only Claude models, asked through Claude Code, which adds today's date to every prompt. So a model could tell in every version that the years in question are over.
- Points 2, 5 and 6, the identification test for Opus 5 and Haiku 5.5 with multiplied amounts, and the whole section on how much memory flatters a backtest were added after answers had been seen. [The protocol](PROTOCOL.md) says when. Treat them as
  observations, not as tested predictions.
- The columns of the first table compare different years, so they also compare easy years with hard ones.
- About 1% of the real figures used here are probably not the ones a reader would expect. In five cases two or three models agree on another number, mostly because the company reports more than one kind of revenue. This counts against the models.
- Each question was asked once, in batches of up to 12 companies. Companies are listed under their current names.

## Earlier work

That language models remember financial data is well established, and this study is a small addition to it:

- [Shah et al., *Beyond the Reported Cutoff*](https://arxiv.org/abs/2504.00042) asked GPT-4o, Llama 3 and others for revenues of 17,621 US companies from 1980 to 2022. Larger companies were remembered better.
- [Lopez-Lira, Tang and Zhu, *The Memorization Problem*](https://arxiv.org/abs/2504.14765), on economic and market data.
- [Nof1, *Distant Memories*](https://www.nof1.ai/research/distant-memories.pdf) (December 2026) tested 60 model configurations on share prices: what they remember, how that falls off near the end of the training data, and whether they can name a company from anonymised prices.
- Citadel, *What do LLMs remember about the markets* (December 2026), on dating news articles. There, too, telling a model to pretend did not work.
- [A survey of December 2026](https://arxiv.org/abs/2612.13003) warns that remembering a fact does not prove that a model used it. The results above are an example.
- [Glasserman and Lin](https://arxiv.org/abs/2309.17322) hid company names in news and found that names can also distract a model.

What is added here: revenue, six models of one vendor with published dates, and the same company asked for as a memory, as a forecast with a name and as a forecast without one.

## Run it

```
uv run python -m studies.backtest_memory.analyze     # every number above, from results/answers.jsonl
uv run python -m studies.backtest_memory.charts
uv run python -m studies.backtest_memory.run         # asks the models again (needs Claude Code; about 1,900 questions)
```
