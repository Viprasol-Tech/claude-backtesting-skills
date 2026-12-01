# Contributing

Thanks for helping people get backtests they can trust. Fixes, new skills, better
checklists and corrections are all welcome.

## Ways to help

- **Fix a fact.** Frameworks change their defaults between versions; name the version and link the source or docs. If a rule, limit
  or header is out of date, open a PR with a link to the official source.
- **Improve a skill.** Each skill is a folder in `plugins/backtest-lab/skills/`
  with a `SKILL.md` (YAML frontmatter `name` + `description`, then instructions).
- **Add a skill.** Same layout. Keep `SKILL.md` under 500 lines; put long
  reference material in a separate file linked from it.
- **Improve the scripts** in `backtest-metrics/scripts` and `trading-costs/scripts`.
  They must stay standard-library only and keep their `--self-test` passing.

## Before you open a PR

```bash
python tests/validate_repo.py
python plugins/backtest-lab/skills/backtest-metrics/scripts/bt_metrics.py --self-test
python plugins/backtest-lab/skills/trading-costs/scripts/cost_model.py --self-test
```

Code samples must run as written with the version you name; tests use
synthetic data. Never include broker keys or paid data.

## Ground rules

- Accuracy over volume: cite official docs for platform facts.
- Legal and tax notes are general information, not advice; cite the framework's docs or source.
- Never include personal data, account ids or keys.
