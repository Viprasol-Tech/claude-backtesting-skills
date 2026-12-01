---
name: backtrader
description: Keep backtrader strategies correct while the library is dormant (last release 1.9.78.123, April 2023) - Cerebro setup, data feeds, next-bar-open fills and cheat-on-close/cheat-on-open, setcommission (percabs, margin, mult for futures), slippage settings, sizers, the SharpeRatio analyzer's misleading defaults (yearly returns, not annualised, 1% risk-free rate), plotting on modern matplotlib, the GPL licence, and how to plan a migration. Use when someone maintains or reviews backtrader code, gets a strange Sharpe ratio from it, or asks whether to keep using it.
---

# backtrader

Still the most-starred Python backtester (about 24k stars) and still widely
used, but with no release or commit since April 2023.
It runs on Python 3.14 with pandas 3 and matplotlib 3.11 (checked 30 November
2026). Sources in `reference.md`.

## A correctly configured run

```python
import backtrader as bt

class SmaCross(bt.Strategy):
    params = dict(fast=10, slow=30)

    def __init__(self):
        self.cross = bt.ind.CrossOver(bt.ind.SMA(period=self.p.fast), bt.ind.SMA(period=self.p.slow))

    def next(self):
        if not self.position and self.cross > 0:
            self.buy()
        elif self.position and self.cross < 0:
            self.close()

cerebro = bt.Cerebro()
cerebro.adddata(bt.feeds.PandasData(dataname=df))       # columns open, high, low, close, volume
cerebro.addstrategy(SmaCross)
cerebro.broker.setcash(10_000)
cerebro.broker.setcommission(commission=0.0005)          # 0.05% per side
cerebro.broker.set_slippage_perc(0.0005)
cerebro.addsizer(bt.sizers.PercentSizer, percents=95)
cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name="sharpe",
                    timeframe=bt.TimeFrame.Days, annualize=True, riskfreerate=0.0)
cerebro.addanalyzer(bt.analyzers.TimeReturn, _name="returns")
result = cerebro.run()[0]
```

## Execution and costs

- Market orders fill at the **next bar's open**. `broker.set_coc(True)`
  (cheat-on-close) fills at the signal bar's close;
  `Cerebro(cheat_on_open=True)` lets `next_open()` trade at the next open
  with that open known. Both change results; use them deliberately.
- `setcommission(commission, margin=None, mult=1.0, percabs=True, ...)`: at
  the broker level `percabs=True`, so `0.0005` means 0.05%. Futures: set
  `margin` (per contract) and `mult` (contract multiplier) or P&L is wrong by
  the multiplier. With `margin` set and no `commtype`, `commission` becomes a
  fixed amount per contract, not a percentage.
- Slippage is zero unless set: `set_slippage_perc(perc)` or
  `set_slippage_fixed(amount)`; `slip_open`, `slip_match` and `slip_limit`
  control whether it applies to opening fills and how it is capped by the
  bar's range.
- The default sizer trades 1 unit: add a sizer or size explicitly.
  `PercentSizer` buys fractional units; use `PercentSizerInt` for whole
  shares.

## The Sharpe trap

The `SharpeRatio` analyzer defaults to `timeframe=Years`, `annualize=False`,
`riskfreerate=0.01`: it computes a Sharpe from **yearly** returns. With one or
two years of data that number is meaningless (a test run gave -1.33 from
yearly returns and -0.66 from daily returns, on the same equity). Always pass
`timeframe=bt.TimeFrame.Days, annualize=True` and an explicit risk-free rate
(`SharpeRatio_A` only switches on `annualize`: it keeps yearly returns and
rf 1%), or export `TimeReturn` and use `backtest-metrics --returns`.

## Plotting

`cerebro.plot()` works on current matplotlib with 1.9.78.123 (the
matplotlib 3.7 breakage was fixed in that release); older pins of backtrader
break. Importing backtrader's plotting module forces the `TkAgg` backend and
`plot()` then opens a window, which hangs or fails on a server. To save a
file instead:

```python
import backtrader.plot          # first: it calls matplotlib.use("TkAgg")
import matplotlib
matplotlib.use("Agg")          # then override it
figs = cerebro.plot(iplot=False)
figs[0][0].savefig("backtest.png")
```

## Keep or migrate?

- Keep: existing, tested strategies where results are stable. Pin your
  backtrader, pandas and matplotlib versions and run a regression test of
  known results after any upgrade.
- Migrate new work: event-driven with live trading in mind ->
  NautilusTrader; fast research and parameter sweeps -> vectorbt; simple
  single-asset research -> backtesting.py (`framework-choice`). Match fill
  timing when porting.
- Community forks exist (`backtrader2` is inactive; `backtrader-next` is an
  alpha rewrite); treat them as new dependencies and test accordingly.

## Licence

GPL-3.0 or later: distributing software that includes backtrader means
distributing your source under the GPL.
