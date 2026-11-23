# Northstar Expense Tracker

A small Python library + CLI for tracking personal expenses: add expenses,
import them from CSV, and get category, payment-method and monthly budget reports.

- Language: Python 3.12
- Tests: pytest, coverage via pytest-cov
- Static analysis: SonarQube Cloud via GitHub Actions

## Run tests locally

```bash
pip install --require-hashes -r requirements-dev.lock
pytest --cov=expense_tracker --cov-report=xml --cov-report=term
```

## Run the CLI

```bash
python -m expense_tracker.cli sample_expenses.csv 2026-11 1000
```
