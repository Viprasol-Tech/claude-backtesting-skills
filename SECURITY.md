# Security policy

## Reporting a vulnerability

Please report security problems privately through
[GitHub security advisories](https://github.com/Viprasol-Tech/claude-backtesting-skills/security/advisories/new)
or by email to [support@viprasol.com](mailto:support@viprasol.com). Do not open a public issue.
We aim to reply within 3 working days.

## Scope

- The bundled scripts (`bt_metrics.py`, `cost_model.py`) do arithmetic on
  numbers and CSV files you pass in. They make no network calls and never
  need keys.
- Skill instructions that could lead an assistant to leak keys or place
  unintended live orders.

## Keep secrets out of chats

These skills never need your keys. Never paste broker or data-vendor API
keys into an issue, pull request or chat. If one has been exposed, revoke it
with the provider immediately.
