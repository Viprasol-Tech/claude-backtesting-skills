#!/usr/bin/env python3
"""Estimate what a trade really costs, and how much cost drag a strategy can carry.

Part of claude-backtesting-skills by Viprasol Tech Private Limited.

  python cost_model.py trade --price 50 --qty 2000 --commission-per-share 0.005 --spread-bps 4 \
      --slippage-bps 2 --adv 1500000 --daily-vol 0.02 --us-equity --hold-days 5 --carry-rate 0.06
  python cost_model.py drag --cost-bps 18 --trades-per-year 150 --gross-return 0.12
  python cost_model.py --self-test

`trade` prices one round trip (buy then sell, or short then cover) and splits it
into commission, half-spread, slippage, market impact, US regulatory fees and
carry. `drag` turns a per-round-trip cost into annual return lost.

Models (all estimates; calibrate against your own fills):
  half-spread   spread_bps / 2 of notional, paid on each side
  impact        Y * daily_vol * sqrt(qty / ADV) of notional per side (square-root law,
                Toth et al. 2011); Y is order one, default 1.0 - calibrate it
  US equities   by --trade-date (default today). SEC Section 31 per $1M of sales:
                $27.80 to 2025-05-13, $0.00 2025-05-14..2026-04-03, $20.60 from
                2026-04-04. FINRA TAF per share sold: $0.000195 (max $9.79) in
                2026-2028, paused for trades 2026-10-01..2026-12-31; $0.000232
                (max $11.61) from 2029. Dates outside these tables need
                --sec-rate and --taf-per-share/--taf-max.
  carry         notional * carry_rate * hold_days / day_count (borrow, financing or
                funding; IBKR borrow uses 360 days)
"""

from __future__ import annotations

import argparse
import math
import sys
from datetime import date

# (first day, dollars per $1M of sales): SEC fee rate advisories 2025-2 and 2026-2
SEC_RATES = [(date(2025, 1, 1), 27.80), (date(2025, 5, 14), 0.0), (date(2026, 4, 4), 20.60)]
# (first day, per share, max per trade): FINRA SR-FINRA-2024-019 fee adjustment schedule
TAF_RATES = [(date(2026, 1, 1), 0.000195, 9.79), (date(2029, 1, 1), 0.000232, 11.61)]
TAF_PAUSE = (date(2026, 10, 1), date(2026, 12, 31))          # SR-FINRA-2026-021
MAX_PRICE, MAX_QTY = 1e9, 1e12


def dated(table: list, d: date, name: str) -> tuple:
    """The row of `table` (sorted by start date) in force on `d`; an error if `d` predates the table."""
    rows = [r for r in table if r[0] <= d]
    if not rows:
        raise ValueError(f"no built-in {name} for {d}; pass it explicitly")
    return rows[-1]


def finite(x: float, name: str, lo: float = 0.0, hi: float = math.inf, lo_open: bool = False) -> float:
    if not math.isfinite(x) or x < lo or (lo_open and x == lo) or x > hi:
        raise ValueError(f"{name} out of range (got {x})")
    return x


def round_trip(price: float, qty: float, *, commission_per_share: float = 0.0, commission_pct: float = 0.0,
               min_commission: float = 0.0, spread_bps: float = 0.0, slippage_bps: float = 0.0,
               adv: float | None = None, daily_vol: float | None = None, impact_y: float = 1.0,
               us_equity: bool = False, trade_date: date | None = None, hold_days: float = 0.0,
               carry_rate: float = 0.0, day_count: int = 360, sec_rate: float | None = None,
               taf: tuple[float, float] | None = None) -> dict:
    """Cost of opening and closing `qty` at `price`, in dollars, by component."""
    finite(price, "price", lo_open=True, hi=MAX_PRICE)
    finite(qty, "qty", lo_open=True, hi=MAX_QTY)
    notional = price * qty
    per_side_comm = max(commission_per_share * qty + commission_pct * notional, min_commission)
    c = {
        "commission": 2 * per_side_comm,
        "spread": 2 * notional * spread_bps / 2 / 1e4,
        "slippage": 2 * notional * slippage_bps / 1e4,
        "impact": 0.0, "sec_fee": 0.0, "taf": 0.0,
        "carry": notional * carry_rate * hold_days / day_count,
    }
    if adv is not None or daily_vol is not None:
        if adv is None or daily_vol is None:
            raise ValueError("market impact needs both --adv and --daily-vol")
        finite(adv, "adv", lo_open=True)
        finite(daily_vol, "daily_vol", lo_open=True, hi=1.0)
        participation = qty / adv
        c["impact"] = 2 * notional * impact_y * daily_vol * math.sqrt(participation)
    else:
        participation = None
    taf_paused = False
    if us_equity:
        d = trade_date or date.today()
        rate = sec_rate if sec_rate is not None else dated(SEC_RATES, d, "SEC Section 31 rate (--sec-rate)")[1]
        c["sec_fee"] = notional * rate / 1_000_000               # on the sell side only
        if taf is None:
            per_share, cap = dated(TAF_RATES, d, "FINRA TAF (--taf-per-share and --taf-max)")[1:]
            taf_paused = TAF_PAUSE[0] <= d <= TAF_PAUSE[1]
        else:
            per_share, cap = taf
        c["taf"] = 0.0 if taf_paused else min(per_share * qty, cap)
    total = sum(c.values())
    return {"notional": notional, "parts": c, "total": total, "bps": total / notional * 1e4,
            "participation": participation, "taf_paused": taf_paused}


def drag(cost_bps: float, trades_per_year: float, exposure: float = 1.0) -> float:
    """Annual return lost to costs: round trips x cost x fraction of capital per trade."""
    return cost_bps / 1e4 * trades_per_year * exposure


def _self_test() -> None:
    r = round_trip(50, 2000, commission_per_share=0.005, spread_bps=4, slippage_bps=2)
    # notional 100k: commission 2*10 = 20; spread 2*100k*2bp = 40; slippage 2*100k*2bp = 40
    assert r["notional"] == 100_000 and abs(r["parts"]["commission"] - 20) < 1e-9
    assert abs(r["parts"]["spread"] - 40) < 1e-9 and abs(r["parts"]["slippage"] - 40) < 1e-9
    assert abs(r["bps"] - 10) < 1e-9, r["bps"]
    # minimum commission applies per side
    assert round_trip(10, 1, min_commission=1.0)["parts"]["commission"] == 2.0
    # square-root impact: 1% of ADV, 2% daily vol, Y=1 -> 0.02*0.1 = 20 bp per side
    imp = round_trip(100, 10_000, adv=1_000_000, daily_vol=0.02)
    assert abs(imp["parts"]["impact"] - 2 * 1_000_000 * 0.002) < 1e-6 and abs(imp["bps"] - 40) < 1e-9
    # US fees: SEC on the sale notional; TAF capped; TAF paused in Q4 2026
    us = round_trip(20, 100_000, us_equity=True, trade_date=date(2026, 6, 1))
    assert abs(us["parts"]["sec_fee"] - 2_000_000 * 20.60 / 1e6) < 1e-9
    taf = (0.0001, 5.0)
    assert round_trip(20, 1000, us_equity=True, trade_date=date(2025, 8, 1), taf=taf)["parts"]["sec_fee"] == 0
    assert abs(round_trip(20, 1000, us_equity=True, trade_date=date(2025, 3, 3), taf=taf)["parts"]["sec_fee"]
               - 20_000 * 27.80 / 1e6) < 1e-12
    old = round_trip(20, 1000, us_equity=True, trade_date=date(2024, 1, 2), sec_rate=8.0, taf=(0.000166, 8.30))
    assert abs(old["parts"]["taf"] - 0.166) < 1e-12 and abs(old["parts"]["sec_fee"] - 0.16) < 1e-12
    for d in (date(2024, 1, 2), date(2025, 6, 2)):      # no built-in SEC rate / no built-in TAF
        try:
            round_trip(20, 1000, us_equity=True, trade_date=d)
        except ValueError:
            continue
        raise AssertionError(f"undated fee accepted for {d}")
    assert abs(round_trip(20, 1000, us_equity=True, trade_date=date(2029, 2, 1))["parts"]["taf"] - 0.232) < 1e-12
    assert us["parts"]["taf"] == 9.79
    assert round_trip(20, 1000, us_equity=True, trade_date=date(2026, 11, 2))["parts"]["taf"] == 0.0
    assert abs(round_trip(20, 1000, us_equity=True, trade_date=date(2027, 1, 4))["parts"]["taf"] - 0.195) < 1e-12
    # carry: 6%/yr borrow, 30 days, 360-day count on 100k -> 500
    assert abs(round_trip(50, 2000, hold_days=30, carry_rate=0.06)["parts"]["carry"] - 500) < 1e-9
    assert abs(drag(18, 150) - 0.27) < 1e-12 and abs(drag(18, 150, 0.5) - 0.135) < 1e-12
    for kw in ({"price": 0, "qty": 1}, {"price": float("nan"), "qty": 1}, {"price": 1, "qty": -5},
               {"price": 1e308, "qty": 1}):
        try:
            round_trip(**kw)
        except ValueError:
            continue
        raise AssertionError(f"bad input accepted: {kw}")
    try:
        round_trip(10, 10, adv=1000)
    except ValueError:
        pass
    else:
        raise AssertionError("impact without daily vol accepted")
    print("cost_model self-test passed")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Trading cost estimates for backtests")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    t = sub.add_parser("trade", help="cost of one round trip")
    t.add_argument("--price", type=float, required=True)
    t.add_argument("--qty", type=float, required=True, help="shares, contracts or coins")
    t.add_argument("--commission-per-share", type=float, default=0.0)
    t.add_argument("--commission-pct", type=float, default=0.0, help="fraction of notional per side, 0.001 = 0.1%%")
    t.add_argument("--min-commission", type=float, default=0.0, help="per side")
    t.add_argument("--spread-bps", type=float, default=0.0, help="full quoted spread; half is paid per side")
    t.add_argument("--slippage-bps", type=float, default=0.0, help="extra per side, beyond the half-spread")
    t.add_argument("--adv", type=float, help="average daily volume in the same units as --qty")
    t.add_argument("--daily-vol", type=float, help="daily volatility, 0.02 = 2%%")
    t.add_argument("--impact-y", type=float, default=1.0, help="square-root law constant (order one)")
    t.add_argument("--us-equity", action="store_true", help="add SEC Section 31 and FINRA TAF on the sale")
    t.add_argument("--trade-date", type=date.fromisoformat, help="YYYY-MM-DD for fee rules (default today)")
    t.add_argument("--hold-days", type=float, default=0.0)
    t.add_argument("--carry-rate", type=float, default=0.0, help="annual borrow/financing/funding rate, 0.06 = 6%%")
    t.add_argument("--day-count", type=int, choices=[360, 365], default=360)
    t.add_argument("--sec-rate", type=float, help="SEC Section 31 dollars per $1M of sales (overrides the table)")
    t.add_argument("--taf-per-share", type=float, help="FINRA TAF per share sold (with --taf-max)")
    t.add_argument("--taf-max", type=float, help="FINRA TAF maximum per trade")
    d = sub.add_parser("drag", help="annual return lost to costs")
    d.add_argument("--cost-bps", type=float, required=True, help="cost per round trip in basis points")
    d.add_argument("--trades-per-year", type=float, required=True, help="round trips per year")
    d.add_argument("--exposure", type=float, default=1.0, help="fraction of capital in each trade")
    d.add_argument("--gross-return", type=float, help="annual return before costs, 0.12 = 12%%")
    a = ap.parse_args(argv)
    if a.self_test:
        _self_test()
        return 0
    if not a.cmd:
        ap.print_help()
        return 2
    try:
        if a.cmd == "trade":
            for name in ("commission_per_share", "commission_pct", "min_commission", "spread_bps", "slippage_bps",
                         "hold_days", "carry_rate"):
                finite(getattr(a, name), "--" + name.replace("_", "-"), hi=1e6)
            finite(a.impact_y, "--impact-y", hi=10)
            if (a.taf_per_share is None) != (a.taf_max is None):
                raise ValueError("--taf-per-share and --taf-max go together")
            taf = None if a.taf_per_share is None else (finite(a.taf_per_share, "--taf-per-share", hi=1),
                                                        finite(a.taf_max, "--taf-max", hi=1e4))
            sec = None if a.sec_rate is None else finite(a.sec_rate, "--sec-rate", hi=1e4)
            r = round_trip(a.price, a.qty, commission_per_share=a.commission_per_share,
                           commission_pct=a.commission_pct, min_commission=a.min_commission,
                           spread_bps=a.spread_bps, slippage_bps=a.slippage_bps, adv=a.adv,
                           daily_vol=a.daily_vol, impact_y=a.impact_y, us_equity=a.us_equity,
                           trade_date=a.trade_date, hold_days=a.hold_days, carry_rate=a.carry_rate,
                           day_count=a.day_count, sec_rate=sec, taf=taf)
            print(f"round trip on {r['notional']:,.2f} notional: {r['total']:,.2f} = {r['bps']:.2f} bp")
            for k, v in r["parts"].items():
                if v:
                    print(f"  {k:10} {v:12,.2f}  {v / r['notional'] * 1e4:7.2f} bp")
            if r["participation"] is not None:
                note = "  (over 10% of ADV: split the order or expect worse)" if r["participation"] > 0.1 else ""
                print(f"  participation {r['participation'] * 100:.2f}% of ADV{note}")
            if r["taf_paused"]:
                print("  FINRA TAF paused for trades 2026-10-01..2026-12-31 (SR-FINRA-2026-021)")
            print(f"break-even: the trade must gain more than {r['bps']:.2f} bp before costs")
        else:
            finite(a.cost_bps, "--cost-bps", hi=1e5)
            finite(a.trades_per_year, "--trades-per-year", hi=1e7)
            finite(a.exposure, "--exposure", hi=100)
            if a.gross_return is not None:
                finite(a.gross_return, "--gross-return", lo=-1, hi=100)
            dd = drag(a.cost_bps, a.trades_per_year, a.exposure)
            print(f"cost drag {dd * 100:.2f}% a year ({a.trades_per_year:g} round trips x {a.cost_bps:g} bp "
                  f"x {a.exposure:g} of capital)")
            if a.gross_return is not None:
                net = a.gross_return - dd
                print(f"gross {a.gross_return * 100:.2f}% -> net {net * 100:.2f}%"
                      + ("  (costs eat the edge)" if net <= 0 else ""))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
