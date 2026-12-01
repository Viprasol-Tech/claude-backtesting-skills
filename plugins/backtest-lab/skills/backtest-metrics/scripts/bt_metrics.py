#!/usr/bin/env python3
"""Compute backtest metrics one consistent way from any framework's equity curve.

Part of claude-backtesting-skills by Viprasol Tech Private Limited.

backtesting.py, vectorbt, backtrader, NautilusTrader and LEAN each annualise
Sharpe and compute drawdowns with their own defaults, so the "same" strategy
reports different numbers. Export the equity curve, run this, and compare like
with like.

  python bt_metrics.py equity.csv                          # infers bar size and calendar from the data
  python bt_metrics.py equity.csv --calendar fx            # 24x5 market, 260 trading days
  python bt_metrics.py returns.csv --returns               # column holds per-period returns, not equity
  python bt_metrics.py equity.csv --periods-per-year 252 --rf 0.04
  python bt_metrics.py --self-test

Input: CSV with a timestamp column (ISO date/datetime, YYYYMMDD, or epoch
seconds/ms/us/ns) and an equity column (named equity, value, portfolio_value,
... or the second column). Rows are sorted by time; duplicate timestamps and
non-positive equity are errors.

Definitions (stated so you can match or challenge them):
  period return  r_t = E_t / E_{t-1} - 1
  Sharpe         mean(r - rf_p) / stdev(r - rf_p) * sqrt(N), sample stdev (n-1)
  Sortino        mean(r - rf_p) / sqrt(mean(min(r - rf_p, 0)^2)) * sqrt(N)
  CAGR           (E_end / E_start) ** (365.25 days / elapsed) - 1, from calendar time
  max drawdown   largest peak-to-trough fall of equity; underwater = time from a
                 peak until equity regains it (or the end of the data)
N = periods per year = trading days per year x bars per trading day.
Calendar (inferred from the gaps, not from UTC weekdays): no weekend gaps ->
crypto (365); weekend gaps and bars covering ~24 h a day -> fx (260); weekend
gaps otherwise -> equities (252). Bars per day are counted from the data.
Weekly and monthly bars use 52 and 12.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import math
import statistics
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone

EQUITY_NAMES = ("equity", "value", "portfolio_value", "total_value", "equity_curve", "nav", "balance",
                "return", "returns")
TIME_NAMES = ("timestamp", "time", "date", "datetime", "ts", "index")
DAYS = {"equities": 252, "fx": 260, "crypto": 365}
MIN_TIME, MAX_TIME = datetime(1900, 1, 1, tzinfo=timezone.utc), datetime(2200, 1, 1, tzinfo=timezone.utc)


def parse_time(s: str) -> datetime:
    s = s.strip()
    if len(s) == 8 and s.isdigit() and 1900 <= int(s[:4]) <= 2199:          # YYYYMMDD, not epoch seconds
        try:
            return datetime.strptime(s, "%Y%m%d").replace(tzinfo=timezone.utc)
        except ValueError as exc:
            raise ValueError(f"bad timestamp {s!r}") from exc
    try:
        x = float(s)
    except ValueError:
        pass
    else:
        if not math.isfinite(x) or x < 0:
            raise ValueError(f"bad timestamp {s!r}")
        # epoch by magnitude: ns (>=1e17), us (>=1e14), ms (>=1e11), else seconds
        secs = x / 1e9 if x >= 1e17 else x / 1e6 if x >= 1e14 else x / 1e3 if x >= 1e11 else x
        try:
            d = datetime.fromtimestamp(secs, tz=timezone.utc)
        except (OverflowError, OSError, ValueError) as exc:
            raise ValueError(f"bad timestamp {s!r}") from exc
        if not MIN_TIME <= d <= MAX_TIME:
            raise ValueError(f"timestamp {s!r} outside 1900-2200")
        return d
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))  # 3.10 rejects "Z"
    except ValueError as exc:
        raise ValueError(f"bad timestamp {s!r}") from exc
    d = d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    if not MIN_TIME <= d <= MAX_TIME:
        raise ValueError(f"timestamp {s!r} outside 1900-2200")
    return d


def load(path: str, returns: bool = False) -> list[tuple[datetime, float]]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.reader(fh))
    if len(rows) < 3:
        raise ValueError("need a header and at least two rows")
    head = [h.strip() for h in rows[0]]
    low = [h.lower() for h in head]
    ti = next((low.index(n) for n in TIME_NAMES if n in low), 0)
    ei = next((low.index(n) for n in EQUITY_NAMES if n in low), 1 if len(head) > 1 else None)
    if ei is None or ei == ti:
        raise ValueError(f"could not find an equity column in {head}")
    out = []
    for n, r in enumerate(rows[1:], start=2):
        if not r or all(not c.strip() for c in r):
            continue
        try:
            t, v = parse_time(r[ti]), float(r[ei])
        except (ValueError, IndexError) as exc:
            raise ValueError(f"line {n}: {exc}") from exc
        if not math.isfinite(v):
            raise ValueError(f"line {n}: value {r[ei]!r} is not a finite number")
        if returns and v <= -1:
            raise ValueError(f"line {n}: a return of {v} wipes out the account")
        if not returns and v <= 0:
            raise ValueError(f"line {n}: equity {v} is not positive (account wiped out); metrics are undefined")
        out.append((t, v))
    out.sort(key=lambda x: x[0])
    for (a, _), (b, _) in itertools.pairwise(out):
        if a == b:
            raise ValueError(f"duplicate timestamp {a.isoformat()}")
    if len(out) < 2:
        raise ValueError("need at least two points")
    if returns:                    # compound to equity, with a start point one bar before the first return
        gap = sorted(b - a for (a, _), (b, _) in itertools.pairwise(out))[(len(out) - 1) // 2]
        eq, e = [(out[0][0] - gap, 1.0)], 1.0
        for t, r in out:
            e *= 1 + r
            eq.append((t, e))
        return eq
    return out


def infer_calendar(times: list[datetime]) -> tuple[str, timedelta, float]:
    """Return (calendar, median bar, bars per trading day), using gaps rather than UTC weekdays."""
    gaps = sorted(b - a for a, b in itertools.pairwise(times))
    bar = gaps[len(gaps) // 2]
    if bar <= timedelta(0):
        raise ValueError("timestamps must increase")
    span = times[-1] - times[0]
    weekend_gap = timedelta(days=1.5) if bar >= timedelta(hours=20) else timedelta(hours=40)
    weekends = any(g >= weekend_gap for g in gaps) if span >= timedelta(days=8) else False
    if bar >= timedelta(hours=20):
        return ("equities" if weekends else "crypto"), bar, 1.0
    per_day = Counter(t.date() for t in times)
    full = sorted(per_day.values())
    bpd = float(full[len(full) // 2]) if len(full) >= 3 else (timedelta(days=1) / bar)
    if not weekends:
        return "crypto", bar, bpd
    covers_day = bpd * bar >= timedelta(hours=20)
    return ("fx" if covers_day else "equities"), bar, bpd


def periods_per_year(times: list[datetime], calendar: str | None) -> tuple[float, timedelta, str]:
    cal, bar, bpd = infer_calendar(times)
    cal = calendar or cal
    days = bar / timedelta(days=1)
    if days >= 2:                                     # weekly, monthly, quarterly bars
        for lo, hi, n in ((6, 8, 52.0), (27, 32, 12.0), (88, 93, 4.0)):
            if lo <= days <= hi:
                return n, bar, cal
        return 365.25 / days, bar, cal
    return DAYS[cal] * bpd, bar, cal


def metrics(series: list[tuple[datetime, float]], n_year: float, rf_annual: float = 0.0) -> dict:
    eq = [e for _, e in series]
    if min(eq) <= 0:
        raise ValueError("equity reached zero or below: the account is wiped out; returns are undefined after that")
    rets = [b / a - 1 for a, b in itertools.pairwise(eq)]
    rf_p = (1 + rf_annual) ** (1 / n_year) - 1
    ex = [r - rf_p for r in rets]
    mean = statistics.fmean(ex)
    sd = statistics.stdev(ex) if len(ex) > 1 else 0.0
    tiny = sd <= 1e-12 * max(1.0, abs(mean))
    downside = math.sqrt(statistics.fmean([min(x, 0.0) ** 2 for x in ex]))
    years = (series[-1][0] - series[0][0]) / timedelta(days=365.25)
    total = eq[-1] / eq[0] - 1
    cagr = (eq[-1] / eq[0]) ** (1 / years) - 1 if years > 0 else float("nan")
    peak, peak_t, mdd, mdd_peak_t, mdd_t = eq[0], series[0][0], 0.0, None, None
    under, longest = False, timedelta(0)
    for t, e in series:
        if e >= peak:
            if under:
                longest = max(longest, t - peak_t)
            peak, peak_t, under = e, t, False
            continue
        under = True
        dd = e / peak - 1
        if dd < mdd:
            mdd, mdd_peak_t, mdd_t = dd, peak_t, t
    if under:
        longest = max(longest, series[-1][0] - peak_t)
    nan = float("nan")
    return {
        "periods": len(rets), "years": years, "total_return": total, "cagr": cagr,
        "vol": sd * math.sqrt(n_year), "sharpe": nan if tiny else mean / sd * math.sqrt(n_year),
        "sortino": mean / downside * math.sqrt(n_year) if downside > 1e-12 else nan,
        "max_drawdown": mdd, "mdd_peak": mdd_peak_t, "mdd_trough": mdd_t, "longest_underwater": longest,
        "calmar": cagr / -mdd if mdd < 0 and math.isfinite(cagr) else nan,
        "best": max(rets), "worst": min(rets), "pct_positive": sum(r > 0 for r in rets) / len(rets),
        "sharpe_252": nan if tiny else mean / sd * math.sqrt(252),
        "sharpe_365": nan if tiny else mean / sd * math.sqrt(365),
    }


def pct(x: float) -> str:
    return "n/a" if not math.isfinite(x) else f"{x * 100:.2f}%"


def num(x: float) -> str:
    return "n/a" if not math.isfinite(x) else f"{x:.3f}"


def dur(d: timedelta) -> str:
    return f"{d.days} days" if d >= timedelta(days=1) else f"{d.total_seconds() / 3600:.1f} hours"


def report(m: dict, n_year: float, bar: timedelta, calendar: str) -> list[str]:
    lines = [
        (f"bars: {m['periods'] + 1} ({bar} median spacing), {m['years']:.2f} years, calendar {calendar}, "
         f"N = {n_year:.1f} periods/year"),
        f"total return {pct(m['total_return'])}  CAGR {pct(m['cagr'])}  volatility {pct(m['vol'])}",
        f"Sharpe {num(m['sharpe'])}  Sortino {num(m['sortino'])}  Calmar {num(m['calmar'])}",
        f"max drawdown {pct(m['max_drawdown'])}"
        + (f" ({m['mdd_peak'].date()} -> {m['mdd_trough'].date()})" if m["mdd_trough"] else "")
        + f"  longest underwater {dur(m['longest_underwater'])}",
        f"best period {pct(m['best'])}  worst {pct(m['worst'])}  positive {pct(m['pct_positive'])}",
    ]
    if timedelta(hours=20) <= bar < timedelta(days=2):
        lines.append(f"same returns annualised other ways: sqrt(252) -> {num(m['sharpe_252'])}, "
                     f"sqrt(365) -> {num(m['sharpe_365'])} (frameworks differ here)")
    if m["periods"] < 30:
        lines.append("warning: fewer than 30 periods; these numbers are noise")
    return lines


def _weekdays(start: datetime, n: int, step: timedelta = timedelta(days=1)) -> list[datetime]:
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += step
    return out


def _self_test() -> None:
    t0 = datetime(2025, 1, 1, tzinfo=timezone.utc)
    days = _weekdays(t0, 300)
    eq, e = [], 100.0
    for i, _ in enumerate(days):
        eq.append(e)
        e *= 1.01 if i % 2 == 0 else 0.995
    s = list(zip(days, eq))
    n, bar, cal = periods_per_year(days, None)
    assert cal == "equities" and n == 252 and bar == timedelta(days=1), (cal, n, bar)
    m = metrics(s, n)
    rets = [b / a - 1 for a, b in itertools.pairwise(eq)]
    exp = statistics.fmean(rets) / statistics.stdev(rets) * math.sqrt(252)
    assert abs(m["sharpe"] - exp) < 1e-12 and m["sharpe"] > 0
    assert abs(m["max_drawdown"] + 0.005) < 1e-12, m["max_drawdown"]
    # Tokyo-midnight daily bars (15:00 UTC the previous day): still a 5-day week
    tokyo = [d - timedelta(hours=9) for d in days]
    assert periods_per_year(tokyo, None)[2] == "equities"
    # crypto: daily and hourly with no weekend gaps
    assert periods_per_year([t0 + timedelta(days=i) for i in range(60)], None)[:1] == (365.0,)
    hrs = [t0 + timedelta(hours=i) for i in range(24 * 30)]
    assert periods_per_year(hrs, None) == (365 * 24.0, timedelta(hours=1), "crypto")
    # FX: hourly 24x5 -> 260 x 24
    fx = [h for h in hrs if h.weekday() < 5]
    assert periods_per_year(fx, None) == (260 * 24.0, timedelta(hours=1), "fx"), periods_per_year(fx, None)
    # US equities hourly 14:30..20:30 UTC = 7 bars a day
    eqh = [d + timedelta(hours=14, minutes=30) + timedelta(hours=k) for d in _weekdays(t0, 40) for k in range(7)]
    assert periods_per_year(eqh, None) == (252 * 7.0, timedelta(hours=1), "equities")
    # weekly and monthly bars
    assert periods_per_year([t0 + timedelta(weeks=i) for i in range(60)], None)[0] == 52.0
    monthly = [datetime(2020 + i // 12, i % 12 + 1, 1, tzinfo=timezone.utc) for i in range(36)]
    assert periods_per_year(monthly, None)[0] == 12.0
    # drawdown, recovery and underwater time
    dd = metrics([(t0 + timedelta(days=i), v) for i, v in enumerate([100, 120, 90, 60, 130, 125])], 365)
    assert abs(dd["max_drawdown"] + 0.5) < 1e-12 and dd["mdd_trough"] == t0 + timedelta(days=3)
    assert dd["longest_underwater"] == timedelta(days=3), dd["longest_underwater"]
    up = metrics([(t0 + timedelta(days=3 * i), 100.0 + i) for i in range(10)], 365)
    assert up["longest_underwater"] == timedelta(0) and up["max_drawdown"] == 0
    flat = metrics([(t0 + timedelta(days=i), 100.0 * (1 + 1e-15) ** i) for i in range(40)], 365)
    assert math.isnan(flat["sharpe"])
    try:
        metrics([(t0 + timedelta(days=i), v) for i, v in enumerate([100, 50, -5])], 365)
    except ValueError:
        pass
    else:
        raise AssertionError("negative equity accepted")
    # timestamps
    assert parse_time("1735689600000") == t0 and parse_time("2025-01-01") == t0 and parse_time("20250101") == t0
    assert parse_time("1735689600") == t0 and parse_time("1735689600000000") == t0
    assert parse_time("1735689600000000000") == t0
    assert parse_time("2025-01-01T00:00:00Z") == t0 and parse_time("2025-01-01 00:00:00") == t0
    for bad in ("nan", "inf", "yesterday", "-5", "20251399", "1e30"):
        try:
            parse_time(bad)
        except ValueError:
            continue
        raise AssertionError(f"bad time accepted: {bad}")
    print("bt_metrics self-test passed")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Consistent backtest metrics from an equity curve CSV")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--calendar", choices=sorted(DAYS), help="default: inferred from the gaps in the data")
    ap.add_argument("--periods-per-year", type=float, help="override N used to annualise")
    ap.add_argument("--returns", action="store_true", help="the value column holds per-period returns")
    ap.add_argument("--rf", type=float, default=0.0, help="annual risk-free rate, e.g. 0.04")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        _self_test()
        return 0
    if not a.file:
        ap.print_help()
        return 2
    try:
        if a.periods_per_year is not None and not (math.isfinite(a.periods_per_year) and a.periods_per_year > 0):
            raise ValueError("--periods-per-year must be positive")
        if not (math.isfinite(a.rf) and -0.5 < a.rf < 1):
            raise ValueError("--rf is an annual rate such as 0.04")
        s = load(a.file, a.returns)
        n, bar, cal = periods_per_year([t for t, _ in s], a.calendar)
        n = a.periods_per_year or n
        print("\n".join(report(metrics(s, n, a.rf), n, bar, cal)))
    except (OSError, ValueError, OverflowError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
