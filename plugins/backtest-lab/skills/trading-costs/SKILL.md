---
name: trading-costs
description: Put realistic trading costs into backtests - commissions per side, half the bid-ask spread, slippage, square-root market impact scaled by volatility and participation in daily volume, US equity regulatory fees (SEC Section 31 at $20.60 per million of sales from April 2026, FINRA TAF and its Q4 2026 pause), stock borrow and financing carry, crypto perpetual funding intervals, and the annual cost drag that turnover creates - with how to set them in backtesting.py, vectorbt, backtrader, NautilusTrader and LEAN. Includes a tested cost calculator. Use when someone asks how much costs to assume, why a strategy that looked great dies after costs, or how to configure fees and slippage in a backtester.
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/scripts/cost_model.py *)
---

# Trading costs

Most backtests that fail live failed on costs: backtesting.py, vectorbt,
backtrader and NautilusTrader default fees and slippage to zero, and LEAN's
default slippage model is zero too (its equity fees default to an IBKR model). A
strategy's edge per trade must clear its cost per round trip. Facts checked
30 November 2026; sources in `reference.md`.

## Tool

```bash
python ${CLAUDE_SKILL_DIR}/scripts/cost_model.py trade --price 50 --qty 2000 --commission-per-share 0.005 \
    --spread-bps 4 --slippage-bps 2 --adv 1500000 --daily-vol 0.02 --us-equity --hold-days 5 --carry-rate 0.06
python ${CLAUDE_SKILL_DIR}/scripts/cost_model.py drag --cost-bps 18 --trades-per-year 150 --gross-return 0.12
```

`trade` prices one round trip by component (commission, half-spread,
slippage, impact, SEC and TAF fees, carry) and gives the break-even move;
`drag` turns cost per round trip into annual return lost.

## What to include

| Cost | Model | Typical starting point (calibrate!) |
|---|---|---|
| Commission | per share, per contract or % of notional, each side | your broker's schedule |
| Spread | half the quoted spread per side | measure from quotes at your trading times, not end-of-day data |
| Slippage | extra beyond the half-spread per side | 1-5 bp liquid large caps; much more in small caps and crypto alts |
| Market impact | `Y x daily_vol x sqrt(qty / ADV)` per side (square-root law; Almgren et al. estimated a 3/5 power) | Y about 1; the square root makes even small orders pay: 0.13% of ADV at 2% daily vol is ~7 bp per side |
| US equity sells | SEC Section 31: $20.60 per $1M of sales (from 4 Apr 2026); FINRA TAF $0.000195/share, max $9.79 per trade | TAF paused for trades 1 Oct-31 Dec 2026 |
| Short borrow | annual fee rate x value x days / 360 (IBKR: value is 102% of the prior close) | easy-to-borrow ~0.25-1%; hard-to-borrow can be 10-100%+ |
| Margin financing | broker rate on borrowed cash | - |
| Crypto perps funding | notional x funding rate each interval | Binance: every 8 h by default, some contracts 4 h or 1 h; read `fundingIntervalHours` |

## Cost drag

Annual drag = round trips per year x cost per round trip x fraction of
capital per trade. 150 round trips at 18 bp with full capital is a 27% annual
drag: a 12% gross strategy becomes -15%. High-turnover strategies need either
very cheap execution or a very large edge per trade.

## Setting costs in each framework

| Framework | Commission | Spread / slippage |
|---|---|---|
| backtesting.py | `commission=` rate, `(fixed, relative)` or callable; charged on entry and exit | `spread=` takes the **full** spread and charges it once, at entry |
| vectorbt | `fees=` (fraction), `fixed_fees=` | `slippage=` (fraction) |
| backtrader | `broker.setcommission(commission=..., percabs=True)` | `set_slippage_perc` / `set_slippage_fixed` |
| NautilusTrader | instrument maker/taker fees or a fee model on the venue | fill model `prob_slippage` (one tick); use quote/trade data for spreads |
| LEAN | brokerage fee models (IBKR model by default for equities) | slippage model is null by default: set one |

## Sanity checks

- [ ] Re-run with costs doubled; if the strategy dies, it is fragile.
- [ ] Compare average edge per trade (gross) with cost per round trip.
- [ ] Spread and slippage measured at the times the strategy trades (the
      open and close are wider in many markets).
- [ ] Position size vs volume: no fill above a few percent of the bar's
      volume without an impact cost.
