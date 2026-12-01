---
name: vectorbt
description: Use open-source vectorbt (1.x, Numba or Rust engine) for fast vectorised backtests without its classic traps - Portfolio.from_signals and from_orders defaults (init_cash 100, size infinite, fees and slippage zero), signals filling at the same bar's close and how to shift them to avoid look-ahead, entries/exits/short signals, stops, direction and accumulate, setting freq and year_freq (365-day annualisation by default, not 252), the business-day frequency error, parameter grids by broadcasting and the multiple-testing problem they create, and the Commons Clause licence. Use when someone writes or reviews vectorbt code, gets an annualisation or frequency error, or compares vectorbt results with another library.
---

# vectorbt (open source)

vectorbt runs a whole grid of strategies as arrays in one pass, which makes
it fast and makes mistakes fast too. Facts checked against vectorbt 1.2.2
source (30 November 2026) and verified by running it; sources in
`reference.md`.

## A correct minimal backtest

```python
import numpy as np
import vectorbt as vbt

data = vbt.YFData.download("SPY", start="2015-01-01")
close, open_ = data.get("Close"), data.get("Open")
fast, slow = vbt.MA.run(close, 10), vbt.MA.run(close, 50)
entries = fast.ma_crossed_above(slow)
exits = fast.ma_crossed_below(slow)

pf = vbt.Portfolio.from_signals(
    close,
    entries.vbt.fshift(1), exits.vbt.fshift(1),   # act on the NEXT bar
    price=-np.inf, open=open_,                    # -inf = that bar's open (needs open=)
    fees=0.0005, slippage=0.0005, init_cash=10_000, size=0.95, size_type="percent",
    freq="1D",
)
print(pf.stats(settings=dict(year_freq="252 days")))
```

## Defaults that bite

| Setting | Default | What to do |
|---|---|---|
| fill price | `price=np.inf` = **this bar's close** | the signal bar's close is usually not tradable: `fshift(1)` the signals and fill at the open (`price=-np.inf` with `open=`) |
| `init_cash` | 100 | set your real capital so fixed fees and rounding make sense |
| `size` / `size_type` | `np.inf` / `"amount"` | all-in by default; use `size_type="percent"` or `"value"` deliberately |
| `fees`, `fixed_fees`, `slippage` | 0 | always set them (`trading-costs`) |
| `direction` (from_signals) | long only | use `short_entries`/`short_exits` or `direction="both"` explicitly |
| `accumulate` | False | True adds to positions on repeated entries |
| `year_freq` | `"365 days"` | daily stock data gets annualised with 365, not 252: pass `year_freq="252 days"` |
| `freq` | inferred from the index | without it Sharpe and friends raise "Index frequency is None"; a business-day (`B`) index raises "non-fixed frequency": pass `freq="1D"` |

Stops: `sl_stop` and `tp_stop` are fractions of the entry price;
`sl_trail=True` makes `sl_stop` trailing (it is a boolean, not a distance).
Stops are checked against the close unless you pass `high=` and `low=`,
which makes them trigger intrabar like a real stop order.

## Parameter grids

Every argument broadcasts, so a grid is one call (windows as a NumPy array;
a Python `range` fails inside Numba):

```python
fast, slow = vbt.MA.run_combs(close, window=np.arange(5, 101, 5), r=2, short_names=["fast", "slow"])
pf = vbt.Portfolio.from_signals(close, fast.ma_crossed_above(slow).vbt.fshift(1),
                                fast.ma_crossed_below(slow).vbt.fshift(1), fees=0.0005, freq="1D")
best = pf.sharpe_ratio().idxmax()
```

190 combinations means the best Sharpe is selected from 190 tries. Judge it
against the distribution of all of them, keep a held-out period, and deflate
for the number of trials (`backtest-metrics` and `claude-trading-skills`'
`backtest-auditor`). A smooth region of good parameters beats one sharp peak.

## Version notes (2026)

- 1.0 added an optional Rust engine (`vectorbt-rust`); the `engine` setting is
  `"auto"`, `"numba"` or `"rust"`.
- 1.1 supports Python 3.14, pandas 3 and NumPy 2.4+.
- 1.1.1-1.2.1 changed some metrics: expectancy now counts break-even trades,
  and Sharpe/Sortino return NaN or infinity when volatility is zero. Re-run
  saved comparisons after upgrading.

## Licence

Apache 2.0 **with Commons Clause**: free to use, but you may not sell the
software or a product whose value comes substantially from it. vectorbt PRO
is a separate paid membership with its own terms.
