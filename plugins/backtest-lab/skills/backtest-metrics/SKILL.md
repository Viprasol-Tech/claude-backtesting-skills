---
name: backtest-metrics
description: Compute and compare backtest performance metrics consistently across frameworks - why backtesting.py, vectorbt and backtrader report different Sharpe ratios for the same equity curve (geometric vs arithmetic, 252 vs 365 days, yearly vs daily returns, risk-free defaults), annualising by bar size and market calendar (equities 252 x bars per 6.5-hour session, crypto 365 x 24 hours), CAGR from calendar time, drawdown depth and duration, Sortino and Calmar, serial correlation inflating Sharpe, and short samples. Includes a tested metrics tool that reads any equity curve CSV. Use when someone compares strategies or libraries, asks whether a Sharpe ratio is right, or exports results from a backtester.
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/scripts/bt_metrics.py *)
---

# Backtest metrics, computed one way

Each library computes metrics its own way, so comparing a vectorbt Sharpe
with a backtesting.py Sharpe compares two definitions, not two strategies.
Export the equity curve and compute everything once. Facts checked 30
November 2026; sources in `reference.md`.

## Tool

```bash
python ${CLAUDE_SKILL_DIR}/scripts/bt_metrics.py equity.csv
python ${CLAUDE_SKILL_DIR}/scripts/bt_metrics.py equity.csv --calendar fx
python ${CLAUDE_SKILL_DIR}/scripts/bt_metrics.py returns.csv --returns
python ${CLAUDE_SKILL_DIR}/scripts/bt_metrics.py equity.csv --periods-per-year 252 --rf 0.04
```

Input: a CSV with a timestamp column and an equity column (or returns with
`--returns`). It infers the calendar from the gaps in the data (no weekend
gaps: crypto, 365 days; weekend gaps and round-the-clock bars: FX, 260;
otherwise equities, 252), counts bars per day from the data, states every
definition it uses, and for daily data prints the Sharpe annualised both
with 252 and with 365 so you can see how much the convention alone moves it.

Export from each framework:

| Framework | Equity curve |
|---|---|
| backtesting.py | `stats._equity_curve["Equity"]` |
| vectorbt | `pf.value()` |
| backtrader | `TimeReturn` analyzer (run with `--returns`) or record `broker.getvalue()` in `next()` |
| NautilusTrader | the portfolio/account reports after the run |

## How the libraries differ by default

| | Sharpe definition | Days per year |
|---|---|---|
| backtesting.py | geometric annual return minus rf, over annualised volatility, on equity resampled to days | 252, or 365 if weekends appear |
| vectorbt | mean / stdev of per-period returns x sqrt(year_freq / freq) | `year_freq="365 days"` |
| backtrader `SharpeRatio` | yearly returns, **not annualised**, rf 1% | - |

## Definitions this pack uses

- Period return `r = E_t / E_{t-1} - 1`; Sharpe = mean(r - rf) / stdev(r - rf)
  x sqrt(N), sample standard deviation.
- N = trading days per year (252 equities, 260 FX, 365 crypto) x bars per
  trading day counted from the data; weekly 52, monthly 12.
- CAGR from calendar time between first and last timestamp.
- Max drawdown: deepest fall from a running peak, with dates; longest time
  under water.

## Reading the numbers honestly

- **Sample size**: a Sharpe from one or two years of daily data has a wide
  error band; under 30 periods the tool warns that the numbers are noise.
- **Serial correlation**: smoothed or autocorrelated returns (illiquid
  assets, mark-to-model, overlapping positions) make sqrt(N) scaling overstate
  the annual Sharpe (Lo 2002 shows by as much as 65%).
- **Many trials**: the best of many parameter sets is biased upwards;
  deflate for the number of trials (`claude-trading-skills`'
  `backtest-auditor`).
- **Costs**: metrics are only as real as the costs in the equity curve
  (`trading-costs`).
- Compare strategies on the same period, the same calendar and the same
  definitions, or not at all.
