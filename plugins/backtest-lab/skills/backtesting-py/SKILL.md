---
name: backtesting-py
description: Write and review backtests with backtesting.py (kernc, 0.6.x) correctly - Strategy.init/next and self.I indicators, Backtest parameters (cash, commission as a rate, a (fixed, relative) tuple or a callable and charged on entry and exit, spread, margin, trade_on_close, hedging, exclusive_orders, finalize_trades), next-bar-open fills, order size as fraction of equity vs whole units, FractionalBacktest for crypto, optimize() with grid or SAMBO search, constraints and heatmaps without overfitting, how its stats compute Sharpe and CAGR, and the AGPL licence. Use when someone writes, debugs or optimises a backtesting.py strategy or compares its results with another library.
---

# backtesting.py

A small, readable event-driven backtester for one instrument at a time.
Facts checked against version 0.6.6 source and changelog (30 November 2026);
sources in `reference.md`.

## Skeleton

```python
from backtesting import Backtest, Strategy
from backtesting.lib import crossover
from backtesting.test import SMA, GOOG

class SmaCross(Strategy):
    n1, n2 = 10, 30                      # class attributes = optimisable parameters

    def init(self):
        self.fast = self.I(SMA, self.data.Close, self.n1)
        self.slow = self.I(SMA, self.data.Close, self.n2)

    def next(self):
        if crossover(self.fast, self.slow):
            self.position.close(); self.buy(size=0.95)
        elif crossover(self.slow, self.fast):
            self.position.close(); self.sell(size=0.95)

bt = Backtest(GOOG, SmaCross, cash=10_000, commission=0.0005, spread=0.0002,
              exclusive_orders=False, finalize_trades=True)
stats = bt.run()
```

- Data: a pandas DataFrame with `Open, High, Low, Close` (and optional
  `Volume`) and a datetime index.
- Indicators go through `self.I(...)` in `init()`: they are computed once on
  the full array and revealed bar by bar in `next()`. Computing indicators
  inside `next()` from `self.data` is slow but safe; computing them outside on
  the whole DataFrame and indexing ahead is look-ahead.

## Parameters that change results

| Parameter | Default | Notes |
|---|---|---|
| `commission` | 0 | rate, `(fixed, relative)` tuple, or `func(order_size, price)`; **charged at entry and again at exit** (tuple/callable since 0.6.0) |
| `spread` | 0 | the full bid-ask spread as a fraction, charged once at entry (not half per side) |
| `trade_on_close` | False | False = market orders fill at the **next bar's open**; True = this bar's close |
| `margin` | 1.0 | 0.02 means 50:1 leverage |
| `hedging` | False | allow simultaneous long and short trades |
| `exclusive_orders` | False | True closes the previous trade on each new order |
| `finalize_trades` | False | True closes open trades at the end so they count in stats |

**Order size**: `0 < size < 1` is a fraction of available liquidity
(equity); `size >= 1` is whole units. To trade fractional units (crypto),
use `backtesting.lib.FractionalBacktest(..., fractional_unit=...)`
(default one satoshi, 1e-8).

## Optimising without fooling yourself

```python
stats, heatmap = bt.optimize(n1=range(5, 30, 5), n2=range(10, 70, 10),
                             constraint=lambda p: p.n1 < p.n2,
                             maximize="Sharpe Ratio", method="grid", return_heatmap=True)
```

- `method="sambo"` (model-based search) with `max_tries` for large spaces.
- Every extra combination raises the chance that the best one is luck. Keep
  a held-out period you never optimise on, prefer broad plateaus in the
  heatmap over a single peak, and count the trials when judging the Sharpe
  (deflated Sharpe in `claude-trading-skills`' `backtest-auditor`).

## Reading the stats

- Sharpe: geometric annualised return minus risk-free, over annualised
  volatility, after resampling equity to days; 252 days a year, or 365 when
  weekends are in the data. It does not match `empyrical` or vectorbt by
  design. Recompute from the equity curve (`stats._equity_curve`) with
  `backtest-metrics` to compare libraries.
- `stats._trades` excludes still-open trades unless `finalize_trades=True`.
- CAGR and annualised return were fixed in 0.6.6: upgrade before trusting
  older numbers.

## Licence

AGPL-3.0: running a modified copy as a network service obliges you to offer
its source to its users. Fine for in-house research.
