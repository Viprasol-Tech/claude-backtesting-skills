# Sources (checked 30 November 2026)

- Portfolio source at v1.2.2 (from_signals defaults, price=np.inf close fill): https://github.com/polakowo/vectorbt/blob/v1.2.2/vectorbt/portfolio/base.py
- Settings (year_freq 365 days): https://github.com/polakowo/vectorbt/blob/v1.2.2/vectorbt/_settings.py
- Releases (1.0 Rust engine, 1.1 Python 3.14 / pandas 3, metric changes in 1.1.1-1.2.1): https://github.com/polakowo/vectorbt/releases
- Licence: https://github.com/polakowo/vectorbt/blob/master/LICENSE.md
- Documentation: https://vectorbt.dev/

Run here: backtesting.py 0.6.6, vectorbt 1.2.2 and backtrader 1.9.78.123 on
Python 3.14 with pandas 3.1 and NumPy 2.5, using synthetic data. The next-open pattern (fshift + price=-inf)
was checked trade by trade.
