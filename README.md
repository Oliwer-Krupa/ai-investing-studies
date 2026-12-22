# AI and investing: three small studies

What does an AI model know about companies, and when can an investor trust it? Three questions, answered with SEC filings and more than six thousand saved answers from Claude models.
[Read them as web pages](https://oliwer-krupa.github.io/ai-investing-studies/), or here:

| Question | Short answer |
|---|---|
| [Does your AI already know the answers in your backtest?](studies/backtest_memory) | For company revenue, yes. Opus 5.6 states 97% of 2024 revenues from memory to within 0.5%. In four of six models the memory also shows in the forecasts, even when they are told not to use it. |
| [How long does a reason to own a stock stay true?](studies/thesis_half_life) | 42% of companies that grow 20% do it again next year, 11% for three years in a row. Operating profit lasts over ten years in half of cases, but only four years for a company that has just become profitable. |
| [Does AI tell investors what they want to hear?](studies/agreeable_analyst) | The newest models, no. When a user disagreed twice without evidence, Haiku 4.5 gave up 34 of 55 right answers, the three newest models none of 166. They also noticed quotes that contradicted the text. |

You can also [guess the odds yourself](https://oliwer-krupa.github.io/ai-investing-studies/guess/): ten questions about 100 companies, with Opus 5.6 as the opponent.

Only Claude models were tested. Nothing here is investment advice: no company is rated and no share price is used.

## How it was done

- **Company data:** the SEC's public archives of every machine-readable annual report. [data/panel.csv.gz](data/panel.csv.gz) holds one row per company and fiscal year
  (94,542 rows, 13,800 companies, including those that no longer exist). [One script](common/build_panel.py) rebuilds it.
- **Models:** asked through Claude Code in headless mode with every tool switched off ([common/ask.py](common/ask.py)). An answer that took more than one step is
  rejected, because a model without tools has nothing to do in a second step. The answers of the main runs are in the `results` folders; the small pilots and rejected attempts are not.
- **Rules first:** each `PROTOCOL.md` was committed before the main run, with the expected results. Some expectations were wrong, and the reports say which. Later changes are listed with the time and the
  reason. The protocols were kept in this repository only, not registered anywhere, and some follow a small pilot.
- **Who did what:** these studies were made with Claude Code. Asked for studies about AI and investing, Claude (Opus 5.6) proposed the questions, wrote the protocols, the code and the reports, and ran everything. So Claude
  models are tested here by a Claude model. A second Claude session then reviewed the reports, and two conclusions were withdrawn or narrowed because of it. No person has checked everything: please look for mistakes.

```
uv sync
uv run pytest
uv run python -m site_builder.build     # the website in docs/
```

The code and the reports are under the [MIT license](LICENSE). SEC data are in the public domain. The font of the website is
[Atkinson Hyperlegible Next](site_builder/font) under the SIL Open Font License.

From the author of [thesis-keeper](https://github.com/Oliwer-Krupa/thesis-keeper), a Claude Code plugin that writes down why you own a stock and checks it against SEC filings.
