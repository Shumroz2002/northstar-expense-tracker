"""SQLite storage, so expenses are still there after the program closes."""

import sqlite3
from datetime import date

from expense_tracker.models import Expense

SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses (
    id             TEXT PRIMARY KEY,
    amount_cents   INTEGER NOT NULL CHECK (amount_cents > 0),
    category       TEXT NOT NULL,
    spent_on       TEXT NOT NULL,
    payment_method TEXT NOT NULL,
    note           TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_expenses_spent_on ON expenses(spent_on);
CREATE TABLE IF NOT EXISTS settings (
    name  TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


class ExpenseStore:
    """Reads and writes expenses. Use it in a `with` block so it always closes."""

    def __init__(self, db_path):
        self._conn = sqlite3.connect(db_path)
        self._conn.executescript(SCHEMA)

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self._conn.close()

    def add_many(self, expenses):
        """Save expenses in one transaction: either all are saved or none."""
        rows = [
            # Money is stored as whole cents because floats cannot hold 0.10 exactly
            (e.id, round(e.amount * 100), e.category, e.spent_on.isoformat(),
             e.payment_method, e.note)
            for e in expenses
        ]
        with self._conn:
            self._conn.executemany("INSERT INTO expenses VALUES (?, ?, ?, ?, ?, ?)", rows)

    def find(self, month=None, category=None):
        """Return expenses, oldest first, optionally for one month or category."""
        rows = self._conn.execute(
            """
            SELECT id, amount_cents, category, spent_on, payment_method, note
            FROM expenses
            WHERE (:month IS NULL OR substr(spent_on, 1, 7) = :month)
              AND (:category IS NULL OR lower(category) = lower(:category))
            ORDER BY spent_on, rowid
            """,
            {"month": month, "category": category},
        )
        return [self._to_expense(row) for row in rows]

    def delete(self, id_prefix):
        """Delete the one expense whose id starts with id_prefix and return it."""
        matches = [e for e in self.find() if id_prefix and e.id.startswith(id_prefix)]
        if not matches:
            raise ValueError(f"No expense with id {id_prefix!r}")
        if len(matches) > 1:
            raise ValueError(f"Id {id_prefix!r} matches {len(matches)} expenses: use more of it")
        with self._conn:
            self._conn.execute("DELETE FROM expenses WHERE id = ?", (matches[0].id,))
        return matches[0]

    def get_budget(self):
        """Return the saved monthly budget, or 0 if none was set."""
        row = self._conn.execute("SELECT value FROM settings WHERE name = 'budget'").fetchone()
        return float(row[0]) if row else 0

    def set_budget(self, amount):
        """Save the monthly budget."""
        with self._conn:
            self._conn.execute(
                "INSERT OR REPLACE INTO settings VALUES ('budget', ?)", (str(amount),)
            )

    @staticmethod
    def _to_expense(row):
        expense_id, cents, category, spent_on, payment_method, note = row
        expense = Expense(
            cents / 100, category, date.fromisoformat(spent_on), payment_method, note
        )
        expense.id = expense_id
        return expense
