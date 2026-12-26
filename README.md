# Northstar Expense Tracker

A command-line app for tracking personal expenses. Expenses are saved in a SQLite
database, so they are still there the next time you run it. The app itself uses only the
Python standard library.

## Try it

Needs Python 3.12 or newer.

```bash
python -m expense_tracker.cli import sample_expenses.csv
python -m expense_tracker.cli budget 1000
python -m expense_tracker.cli report 2026-11
```

```
2026-11: 1515.50 (over budget)
  rent               800.00   52.8%
  electronics        650.00   42.9%
  food                65.50    4.3%
WARNING: Large expense without note: 650.0
```

## Commands

| Command | What it does |
|---|---|
| `add 12.50 food --note lunch` | Save an expense (`--date`, `--method` optional) |
| `list --month 2026-11 --category food` | Show expenses, with optional filters |
| `delete 3f9a1c2b` | Delete one, using the id from `list` |
| `import expenses.csv` | Import a CSV from this folder, skipping invalid rows |
| `budget 1000` | Save a monthly budget |
| `report 2026-11 --by method` | Budget status and breakdown for a month |
| `export backup.csv` | Save everything to a new CSV |

Data goes in `northstar.db`. Use `--db other.db` before the command to change that.

## How it is organised

```
cli.py  ──►  tracker.py   totals, summaries, budget status, CSV reading
        ──►  storage.py   SQLite: the only file that contains SQL
             models.py    one Expense, with validation
```

## Design choices

- **Money is stored as whole cents.** Floats cannot hold values like 0.10 exactly.
- **Importing the same file twice is safe.** Rows already saved are skipped, but two
  identical purchases inside one file are both kept.
- **SQL uses parameters**, never string building, which prevents SQL injection.
- **Import only accepts a file name in the current folder**, which blocks path traversal.

## Tests

```bash
pip install --require-hashes -r requirements-dev.lock
pytest --cov
```

GitHub Actions runs the tests and a SonarQube Cloud scan on every push to `main`.
