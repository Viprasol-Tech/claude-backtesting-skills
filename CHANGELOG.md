# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-11-30

### Added
- `backtest-lab` Claude Code plugin with 7 skills: `framework-choice`,
  `backtesting-py`, `vectorbt`, `backtrader`, `nautilus-trader`,
  `trading-costs`, `backtest-metrics`.
- `bt_metrics.py`: Sharpe, Sortino, CAGR, drawdowns and more from any equity
  curve, with bar size and calendar inferred and every definition stated.
- `cost_model.py`: round-trip cost by component (commission, spread,
  slippage, square-root impact, SEC/TAF fees, carry) and annual cost drag.
- backtesting.py 0.6.6, vectorbt 1.2.2 and backtrader 1.9.78.123 examples were
  run on Python 3.14.
