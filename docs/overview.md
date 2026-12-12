# Overview

**Finanpy** is a personal finance management web application built with **Python + Django full stack**. The project's premise is **simplicity and no over engineering**: native Django features and nothing beyond the scope described in the [PRD](../PRD.md).

## Stack

| Layer | Technology |
|---|---|
| Language | Python (virtual environment created with Python 3.14) |
| Framework | Django 6.1.2 |
| Database | SQLite (Django default, `db.sqlite3` file) |
| Frontend (defined in the PRD) | Django Template Language + TailwindCSS |

Installed dependencies (`requirements.txt`):

- `Django==6.1.2`
- `asgiref==3.13.0`
- `sqlparse==0.6.1`
- `tzdata==2026.6`

Development tools (not in `requirements.txt`): `ruff`, the PEP 8 linter configured in `ruff.toml`, and `coverage`, the test coverage tool configured in `.coveragerc`.

## Project apps

| App | Responsibility |
|---|---|
| `core` | Django project: global settings (`settings.py`) and root URLs |
| `users` | System user |
| `profiles` | User profile |
| `accounts` | Bank accounts |
| `categories` | Transaction categories |
| `transactions` | Income and expense transactions |
| `transfers` | Transfers between the user's own accounts (not income or expenses) |

> Current state: Sprints 0–7 are implemented: custom user, profile, bank accounts (with computed balance), categories and transactions (CRUD, month/type filters, filtered totals, pagination). Sprint 8 is done: dashboard (total balance, month income/expenses/result, latest transactions, accounts), design system review and code review (`ruff check .` clean). Sprint 9 is done: automated tests in every app and in `core/tests.py`, with coverage measured by `coverage` (minimum of 80%). Sprint 10 is done: optional Docker setup (`Dockerfile`, `docker-compose.yml` with the SQLite database in a volume; see [setup](setup.md#docker-optional)). Sprint 13 is done: one main account per user (`Account.is_main`, preselected for new transactions and as the source of new transfers) and transfers between accounts (`transfers` app), which change the account balances but never the income/expense totals. Sprint 14 is done: new design system with complete light and dark modes (semantic color tokens in `base.html`) and a theme preference in the profile (`Profile.theme`: system, light or dark). Sprint 15 is done: a first-access tutorial in three missions (first account, category and transaction) with a spotlight that points at the next action, which can be skipped and taken again from the profile (`Profile.onboarding_completed`). Sprint 16 is done: an optional bonus mission at the end of the tutorial (second account and first transfer) and one-time contextual tips (hide balances, language and theme, main account, transaction filters), stored in `Profile.onboarding_bonus` and `Profile.seen_tips`.
