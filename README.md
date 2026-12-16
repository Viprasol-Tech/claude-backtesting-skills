<div align="center">

<img src=".github/social-preview.png" alt="Claude Backtesting Skills: Claude Code skills for Python backtests you can trust." width="100%">

# Claude Backtesting Skills: backtesting.py, vectorbt, backtrader, NautilusTrader

Claude Code skills for Python backtests you can trust.

**backtesting.py · vectorbt · backtrader · NautilusTrader · realistic costs · consistent metrics**<br>
Same strategy, three libraries, three different results. This pack shows you why and fixes it.

[![Stars](https://img.shields.io/github/stars/Viprasol-Tech/claude-backtesting-skills?style=for-the-badge&logo=github&color=d9ae58)](https://github.com/Viprasol-Tech/claude-backtesting-skills/stargazers)
[![License: MIT](https://img.shields.io/badge/license-MIT-25342f?style=for-the-badge)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude_Code-skills_%2B_plugin-d97757?style=for-the-badge)](https://code.claude.com/docs/en/skills)
[![Skills](https://img.shields.io/badge/skills-7-765820?style=for-the-badge)](#-whats-inside)
[![CI](https://img.shields.io/github/actions/workflow/status/Viprasol-Tech/claude-backtesting-skills/ci.yml?branch=main&style=for-the-badge&label=tests)](https://github.com/Viprasol-Tech/claude-backtesting-skills/actions/workflows/ci.yml)

[Quick start](#-quick-start) · [What's inside](#-whats-inside) · [Examples](#-just-ask) · [Scripts](#-bundled-scripts) · [Questions](#-questions-people-ask) · [Changelog](CHANGELOG.md)

</div>

---

## 💬 Just ask

Install once, then talk to Claude Code normally. The right skill loads by itself.

```text
> Port this backtesting.py strategy to vectorbt and make sure it doesn't gain look-ahead.
> Why does vectorbt say Sharpe 1.4 and backtesting.py 1.1 for the same strategy?
> My backtrader SharpeRatio is -195. What's wrong?
> Set up a NautilusTrader backtest that I can run live later.
> What costs should I assume for 2,000 shares of a $50 stock, 5-day hold?
> 150 trades a year at 12% gross: what's left after costs?
```

## 📦 What's inside

| Skill | What it does |
| --- | --- |
| 🧭 **`framework-choice`** | Versions, **licences** (AGPL, GPL, Commons Clause, LGPL) and status of every major library, and the table that matters: **when each one fills your orders**. |
| 🐍 **`backtesting-py`** | 0.6.x API, commission charged on entry and exit, spread, next-open fills, size semantics, fractional crypto, optimisation without overfitting. |
| ⚡ **`vectorbt`** | `from_signals` defaults that bite: **same-close fills**, `init_cash=100`, **365-day annualisation**, the `freq` errors, parameter grids and multiple testing. |
| 🧓 **`backtrader`** | Keeping a dormant library honest: fills, `setcommission`, slippage, and the **SharpeRatio analyzer's misleading defaults**. When to migrate. |
| 🦀 **`nautilus-trader`** | 1.x vs the 2.0 Rust rewrite, engine vs node, venue models, the **bar-close timestamp rule**, and taking the same code live. |
| 💸 **`trading-costs`** | Commission, spread, slippage, **square-root impact**, SEC and FINRA fees (2026 rates), borrow and funding, annual **cost drag**. Ships a **cost model**. |
| 📏 **`backtest-metrics`** | One definition of Sharpe, Sortino, CAGR and drawdown for every framework, annualised by bar size and calendar. Ships a **metrics tool**. |

Framework facts come from each project's source, docs and PyPI, checked
30 November 2026; the backtesting.py, vectorbt and backtrader examples were
run. Sources are in each skill's `reference.md`. Engineering guidance only,
not investment advice.

## ⚡ Quick start

**Option A: Claude Code plugin (recommended)**

```bash
claude plugin marketplace add Viprasol-Tech/claude-backtesting-skills
claude plugin install backtest-lab@claude-backtesting-skills
```

Skills are then available as `/backtest-lab:<skill>` and load automatically
when your request matches.

Want every Viprasol plugin? Add the [Viprasol marketplace](https://github.com/Viprasol-Tech/claude-plugins) once:
`claude plugin marketplace add Viprasol-Tech/claude-plugins`, then
`claude plugin install <plugin>@viprasol`.

**Option B: the open `skills` installer** ([skills.sh](https://skills.sh), needs Node.js)

```bash
npx skills add Viprasol-Tech/claude-backtesting-skills --agent claude-code
```

Choose all skills when it asks: some of them share a script.

**Option C: installer** (copies the skills to `~/.claude/skills`, replacing
any existing skills with the same names)

```bash
git clone https://github.com/Viprasol-Tech/claude-backtesting-skills
cd claude-backtesting-skills
bash install.sh                                        # macOS / Linux
powershell -ExecutionPolicy Bypass -File install.ps1   # Windows
```

No API keys, no accounts, no network calls. The scripts need only Python 3.10+.

## 🧰 Bundled scripts

**`bt_metrics.py`** - the backtesting.py SMA example's equity curve. backtesting.py
reports Sharpe **0.56**; the usual daily definition gives **0.76**, and 365-day
annualisation would say **0.92**:

```text
$ python bt_metrics.py equity.csv
bars: 2148 (1 day, 0:00:00 median spacing), 8.53 years, calendar equities, N = 252.0 periods/year
total return 345.31%  CAGR 19.13%  volatility 28.08%
Sharpe 0.764  Sortino 1.151  Calmar 0.408
max drawdown -46.87% (2011-07-26 -> 2012-07-12)  longest underwater 584 days
best period 18.87%  worst -11.25%  positive 50.91%
same returns annualised other ways: sqrt(252) -> 0.764, sqrt(365) -> 0.919 (frameworks differ here)
```

Same strategy, same trades: three "Sharpe ratios". Compare strategies only
with one definition.

**`cost_model.py`** - what turnover does to a good-looking strategy:

```text
$ python cost_model.py drag --cost-bps 18 --trades-per-year 150 --gross-return 0.12
cost drag 27.00% a year (150 round trips x 18 bp x 1 of capital)
gross 12.00% -> net -15.00%  (costs eat the edge)
```

`cost_model.py trade` breaks one round trip into commission, half-spread,
slippage, square-root market impact, SEC and FINRA fees and carry.

## ❓ Questions people ask

### Why does vectorbt raise Index frequency is None when I compute Sharpe?

As of November 2026, vectorbt infers `freq` from the index. Without it, Sharpe and related stats raise "Index frequency is None". A business-day (`B`) index raises "non-fixed frequency" instead. The fix is to pass `freq="1D"`.
[More on this](plugins/backtest-lab/skills/vectorbt/SKILL.md)

### Why do my results change when I port a strategy from backtesting.py to vectorbt?

vectorbt `from_signals` fills at the same bar's close by default (`price=np.inf`), while backtesting.py fills market orders at the next bar's open. Porting without a shift silently adds look-ahead. Shift signals one bar with `entries.vbt.fshift(1)` and use `price=-np.inf`, which fills at the open.
[More on this](plugins/backtest-lab/skills/framework-choice/SKILL.md)

### Why is my backtrader Sharpe ratio negative or meaningless?

The backtrader `SharpeRatio` analyzer defaults to `timeframe=Years`, `annualize=False` and `riskfreerate=0.01`, so it computes Sharpe from yearly returns. With one or two years of data that number is meaningless. A test run gave -1.33 from yearly returns and -0.66 from daily returns. Pass `timeframe=bt.TimeFrame.Days, annualize=True` and an explicit risk-free rate.
[More on this](plugins/backtest-lab/skills/backtrader/SKILL.md)

### What SEC Section 31 and FINRA TAF fees should a backtest charge on US equity sells?

As of November 2026, SEC Section 31 is $20.60 per $1M of sales, from 4 Apr 2026. FINRA TAF is $0.000195 per share, max $9.79 per trade, but TAF is paused for trades from 1 Oct to 31 Dec 2026.
[More on this](plugins/backtest-lab/skills/trading-costs/SKILL.md)

Answers come from the linked skills, checked in November and December 2026. Rules, fees and limits change, so confirm one before you rely on it.

## 🗂️ Repository layout

```text
.claude-plugin/marketplace.json          marketplace manifest
plugins/backtest-lab/
  .claude-plugin/plugin.json             plugin manifest
  skills/<skill>/SKILL.md                one folder per skill
  skills/<skill>/reference.md            sources
  skills/backtest-metrics/scripts/bt_metrics.py
  skills/trading-costs/scripts/cost_model.py
tests/validate_repo.py                   CI: manifests, frontmatter, links, scripts
```

## ⚠️ Disclaimer

This project is for **educational and engineering purposes only** and is
**not financial or investment advice**. A backtest is not a forecast.
Licence notes are general information, not legal advice. Viprasol Tech is
not affiliated with any framework or company mentioned here.

## 🤝 Contributing

Corrections that name the framework version and link its source or docs are
the most valuable contribution: defaults change between releases. See
[CONTRIBUTING.md](CONTRIBUTING.md) and run `python tests/validate_repo.py`
before opening a PR. More free Claude Code packs from Viprasol:
[claude-youtube-analytics-skills](https://github.com/Viprasol-Tech/claude-youtube-analytics-skills) ·
[claude-mt5-skills](https://github.com/Viprasol-Tech/claude-mt5-skills) ·
[claude-trading-risk-skills](https://github.com/Viprasol-Tech/claude-trading-risk-skills) ·
[claude-execution-tca-skills](https://github.com/Viprasol-Tech/claude-execution-tca-skills) ·
[claude-discord-bot-skills](https://github.com/Viprasol-Tech/claude-discord-bot-skills) ·
[claude-freqtrade-skills](https://github.com/Viprasol-Tech/claude-freqtrade-skills) ·
[claude-whatsapp-business-skills](https://github.com/Viprasol-Tech/claude-whatsapp-business-skills) ·
[claude-telegram-bot-skills](https://github.com/Viprasol-Tech/claude-telegram-bot-skills) ·
[claude-broker-api-skills](https://github.com/Viprasol-Tech/claude-broker-api-skills) ·
[claude-trading-skills](https://github.com/Viprasol-Tech/claude-trading-skills) ·
[claude-ml-trading-skills](https://github.com/Viprasol-Tech/claude-ml-trading-skills) ·
[claude-ai-trading-agent-skills](https://github.com/Viprasol-Tech/claude-ai-trading-agent-skills) ·
[claude-market-data-skills](https://github.com/Viprasol-Tech/claude-market-data-skills) ·
[claude-prediction-market-skills](https://github.com/Viprasol-Tech/claude-prediction-market-skills) ·
[claude-options-trading-skills](https://github.com/Viprasol-Tech/claude-options-trading-skills) ·
[claude-prop-firm-skills](https://github.com/Viprasol-Tech/claude-prop-firm-skills) ·
[claude-crypto-bot-skills](https://github.com/Viprasol-Tech/claude-crypto-bot-skills) ·
[claude-tradingview-automation-skills](https://github.com/Viprasol-Tech/claude-tradingview-automation-skills) ·
[claude-fintech-skills](https://github.com/Viprasol-Tech/claude-fintech-skills) ·
[claude-india-stack-skills](https://github.com/Viprasol-Tech/claude-india-stack-skills) ·
[claude-voice-agent-skills](https://github.com/Viprasol-Tech/claude-voice-agent-skills) ·
[claude-video-editing-skills](https://github.com/Viprasol-Tech/claude-video-editing-skills) ·
[claude-audio-editing-skills](https://github.com/Viprasol-Tech/claude-audio-editing-skills).

## 📬 Contact — Viprasol Tech Private Limited

Need a strategy backtested properly, or a research pipeline built? We do that.

- 🌐 Website: [viprasol.com](https://viprasol.com)
- ✉️ Email: [support@viprasol.com](mailto:support@viprasol.com)
- 💬 Telegram: [t.me/viprasol_help](https://t.me/viprasol_help) · 📱 WhatsApp: +91 96336 52112
- 🐙 GitHub: [@Viprasol-Tech](https://github.com/Viprasol-Tech) · 💼 [LinkedIn](https://www.linkedin.com/in/viprasol/) · 𝕏 [@viprasol](https://twitter.com/viprasol)

## License

[MIT](LICENSE) © 2026 Viprasol Tech Private Limited
