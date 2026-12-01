---
name: framework-choice
description: Choose and compare Python backtesting frameworks as they stand in late 2026 - backtesting.py, vectorbt (open source and PRO), backtrader (dormant), NautilusTrader (v1 stable, v2 Rust rewrite in release candidates), QuantConnect LEAN, zipline-reloaded and others - by versions, licences (AGPL, GPL, LGPL, Apache with Commons Clause), Python support, speed, event-driven vs vectorised design, and above all when each one fills orders, which decides whether a ported strategy suddenly gains look-ahead bias. Use when someone asks which backtesting library to use, wants to port a strategy between frameworks, or sees different results for the same strategy in two libraries.
---

# Choosing a backtesting framework

The framework matters less than three things it decides for you: **when an
order fills**, **what it costs**, and **how metrics are computed**. Get those
consistent and most libraries give the same answer. Facts checked 30 November
2026 against PyPI, the repositories and the docs; sources in `reference.md`.

## Landscape

| Framework | Version (date) | Licence | Python | Style | Status |
|---|---|---|---|---|---|
| backtesting.py | 0.6.6 (Jul 2026) | AGPL-3.0 | 3.9+ | event-driven, single asset | active |
| vectorbt | 1.2.2 (Nov 2026) | Apache 2.0 **with Commons Clause** | 3.11-3.14 | vectorised, Numba or Rust engine | very active |
| vectorbt PRO | private repo | membership terms, no public licence | - | vectorised | paid membership |
| backtrader | 1.9.78.123 (Apr 2023) | GPL-3.0+ | metadata stops at 3.7, runs on 3.14 | event-driven | dormant: no commit since Apr 2023 |
| NautilusTrader | 1.231.0 stable; 2.0.0rc10 | LGPL-3.0 | 1.x 3.12-3.14; 2.0 RC 3.13-3.15 | event-driven, Rust core, same code live | very active |
| QuantConnect LEAN | `lean` CLI 1.0.234 | Apache-2.0 | algorithms in Python 3.11 or C# | event-driven, Docker | active |
| zipline-reloaded | 3.2.1 (Oct 2026) | Apache-2.0 | 3.11-3.14 | event-driven, daily equities | maintained (beta) |

Others worth knowing: `bt` (MIT, portfolio rebalancing), `lib-pybroker`
(Apache + Commons Clause, ML-oriented), `hftbacktest` (order-book level, HFT).

## Licences change what you can ship

- **AGPL-3.0 (backtesting.py)**: if you offer a modified version over a
  network (a SaaS backtester), you must offer its source to those users.
- **Commons Clause (vectorbt OSS)**: you may not sell the software or a
  product whose value comes substantially from it. Fine for your own research;
  read it before building a paid product on top.
- **GPL-3.0 (backtrader)**: distributing a program that includes it means
  distributing your source under GPL.
- **LGPL-3.0 (NautilusTrader)**: you can use it from your own code; changes
  to the library itself are shared.
- Not legal advice: ask counsel before commercialising.

## When orders fill (the porting trap)

| Framework | Default market-order fill | To match "decide on close, trade next open" |
|---|---|---|
| backtesting.py | **next bar's open** | default (`trade_on_close=True` fills at this close) |
| vectorbt `from_signals` | **same bar's close** (`price=np.inf`) | shift signals one bar (`entries.vbt.fshift(1)`) and use `price=-np.inf` (open) |
| backtrader | **next bar's open** | default (`cheat_on_close`/`coc` fills at this close) |
| NautilusTrader | against the book left at **this bar's close** (no next-open mode) | with bars only you cannot: latency just moves the fill to a later bar's close; use quote or trade data for open-like fills |
| LEAN | per fill model; check the model for your asset | read the brokerage's fill model |

A strategy that decides on a bar's close and fills at that same close is only
honest if you could really trade at the close (closing auction, or the signal
uses data available before the close). Porting from backtesting.py to
vectorbt without the shift silently adds that look-ahead.

## Choosing

| Need | Pick |
|---|---|
| Learn, single-asset strategies, quick charts | backtesting.py |
| Thousands of parameter combinations or assets, fast research | vectorbt |
| Same code from backtest to live, tick or order-book data, many venues | NautilusTrader (1.x for production; v2 is RC only) |
| Equities and futures with corporate-action-aware data, cloud or local | LEAN |
| Existing backtrader code | keep it running; plan a migration for new work |

## Porting checklist

- [ ] Fill timing matched (table above) and checked on one trade by hand.
- [ ] Same costs: commission per side, spread, slippage (`trading-costs`).
- [ ] Same position sizing semantics (fraction of equity vs units vs value).
- [ ] Metrics computed outside both frameworks from the equity curve
      (`backtest-metrics`), not compared from each library's stats.
- [ ] Trade list compared: counts, entry and exit times, prices.
