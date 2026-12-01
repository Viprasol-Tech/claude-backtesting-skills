---
name: nautilus-trader
description: Backtest with NautilusTrader in a way that carries over to live trading - choosing 1.x stable vs the 2.0 Rust rewrite (release candidates only, renamed callbacks and imports, separate environments), BacktestEngine vs BacktestNode with a ParquetDataCatalog, venue setup (OMS type, account type, balances, leverage defaults, fee, fill and latency models), the bar timestamp rule (ts_init at the bar's close), how orders placed in on_bar fill against the closing book and why there is no next-open mode, data types from bars to order books, and running the same strategy live. Use when someone builds, ports or debugs a NautilusTrader backtest, or plans to take a backtest live with it.
---

# NautilusTrader

An event-driven engine with a Rust core where backtest and live trading run
the same strategy code. Facts checked 30 November 2026 against the
repository docs and migration guide; the 2.0 API is from release-candidate
docs and was not executed here. Sources in `reference.md`.

## Which version

| | 1.x | 2.0 |
|---|---|---|
| Status | stable (1.231.0) | release candidates only (`pip install -U --pre nautilus_trader`); not for production |
| Core | Cython + Rust | Rust with PyO3 bindings |
| Python | 3.12-3.14 | 3.13-3.15 |
| Support | critical security fixes for about three months after the 2.0 cutover | main line |

Both import as `nautilus_trader`, so keep them in **separate virtual
environments**. Follow `MIGRATION_V2.md` when porting:

- callbacks: `on_quote_tick` -> `on_quote`, `on_trade_tick` -> `on_trade`,
  `on_order_book` -> `on_book`;
- subscribe, request and cache methods: `*_quote_ticks` -> `*_quotes`;
- `TradingNode` -> `LiveNode`;
- **v1 Parquet catalogs and Arrow schemas are not compatible with v2**:
  migrate or rebuild your data catalog as the guide describes;
- pass venue settings as keyword arguments;
- margin accounts default to **10x leverage** when `default_leverage` is
  omitted (cash accounts 1x). Set it explicitly.

## Two ways to run a backtest

- **BacktestEngine** (low level): `add_venue(...)`, `add_instrument(...)`,
  `add_data(...)`, add strategies, `run()`. Good for one-off experiments with
  data already in memory.
- **BacktestNode** (high level): `BacktestRunConfig` with
  `BacktestVenueConfig`, `BacktestDataConfig` and a `ParquetDataCatalog`.
  Good for repeatable runs, many configurations and large data.

## Venue settings that change results

| Setting | Choose |
|---|---|
| `oms_type` | `NETTING` (one position per instrument) or `HEDGING` |
| `account_type` | `CASH` or `MARGIN`; set `default_leverage` explicitly |
| `starting_balances` | per currency, e.g. `[Money(100_000, USD)]` |
| fee model | e.g. maker/taker fees from the instrument; check they are non-zero |
| fill model | `ProbabilisticFillModel(prob_fill_on_limit=..., prob_slippage=..., random_seed=...)`; defaults fill every touched limit and never slip |
| latency model | `LatencyModel(base_latency_nanos=...)` in 1.x, `StaticLatencyModel` in 2.0; without it, orders act instantly |

## Bars, timing and look-ahead

- For execution, a bar's `ts_init` must be the **close** of its interval.
  Data stamped at the bar's open (common in vendor files) must be shifted
  (`ts_init = ts_event + interval`), or the strategy sees each bar before it
  has finished.
- Bars are executed open -> high -> low -> close by default
  (`bar_adaptive_high_low_ordering` is optional).
- An order sent from `on_bar` for bar N, with no latency, fills against the
  book left at bar N's close. There is **no next-bar-open fill mode**, and
  with bars only, latency or acting one bar later just settles against a
  later bar's close, not the next open. For "decide at the close, trade at
  the next open", feed quote or trade data so the fill happens at the
  prices traded after the open, or accept close fills and say so.
- With bars only, limit and stop fills are approximations; with quote or
  trade ticks or order-book data, fills follow the book. Use the finest data
  you can afford for the strategies where execution matters.

## From backtest to live

The same `Strategy` subclass runs live in a `LiveNode` with live data and
execution clients. Before going live:

- [ ] Backtest with the same venue settings (fees, leverage, OMS) as the
      live account.
- [ ] Re-run the backtest with latency and slippage turned up; if the edge
      disappears, it was never there.
- [ ] Paper or sandbox mode first; reconcile positions and orders on start-up.
- [ ] Pin the exact version; do not run live on a release candidate.
