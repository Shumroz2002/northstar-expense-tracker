"""Core expense tracker logic."""

import csv
import logging
import os

from expense_tracker.models import INVALID_AMOUNT, Expense, parse_date

logger = logging.getLogger(__name__)

UNCATEGORIZED = "uncategorized"
FIXED_CATEGORIES = {"rent", "utilities"}
LARGE_EXPENSE_LIMIT = 500
NEAR_BUDGET_RATIO = 0.9


class ExpenseTracker:
    """Stores expenses and produces summaries and monthly budget reports."""

    def __init__(self, monthly_budget=0):
        self.expenses = []
        self.monthly_budget = monthly_budget

    def add_expense(self, amount, category, spent_on, payment_method="cash", note=""):
        """Create an expense, store it and return it."""
        if amount is None:
            raise ValueError(INVALID_AMOUNT)
        expense = Expense(amount, category, spent_on, payment_method, note)
        self.expenses.append(expense)
        return expense

    def total(self):
        """Return the sum of all expenses, rounded to cents."""
        # Round to cents: float addition drifts (0.1 + 0.2 != 0.3)
        return round(sum(e.amount for e in self.expenses), 2)

    def category_summary(self):
        """Return total spent per category."""
        return self._summarize_by(lambda e: e.category)

    def payment_method_summary(self):
        """Return total spent per payment method."""
        return self._summarize_by(lambda e: e.payment_method)

    def _summarize_by(self, key_func):
        summary = {}
        for e in self.expenses:
            key = (key_func(e) or UNCATEGORIZED).strip().lower()
            entry = summary.setdefault(key, {"count": 0, "total": 0})
            entry["count"] += 1
            entry["total"] += e.amount
        for entry in summary.values():
            entry["total"] = round(entry["total"], 2)
            entry["average"] = round(entry["total"] / entry["count"], 2)
        return summary

    def monthly_report(self, month):
        """Return the total, budget status and warnings for one month."""
        month_expenses = [e for e in self.expenses if e.month_key() == month]
        total = round(sum(e.amount for e in month_expenses), 2)
        warnings = [
            f"Large expense without note: {e.amount}"
            for e in month_expenses
            if self._needs_note(e)
        ]
        return {
            "month": month,
            "total": total,
            "status": self._budget_status(total),
            "warnings": warnings,
        }

    @staticmethod
    def _needs_note(expense):
        return (
            expense.category.strip().lower() not in FIXED_CATEGORIES
            and expense.amount > LARGE_EXPENSE_LIMIT
            and not expense.note
        )

    def _budget_status(self, total):
        if self.monthly_budget <= 0:
            return "no budget"
        if total > self.monthly_budget:
            return "over budget"
        if total > self.monthly_budget * NEAR_BUDGET_RATIO:
            return "near budget"
        return "under budget"

    @staticmethod
    def _safe_path(path, base_dir=None):
        """Only allow a plain .csv file name inside base_dir (path traversal guard)."""
        raw = os.fspath(path)
        name = os.path.basename(raw)
        if name != raw or name in ("", ".", ".."):
            raise ValueError("Refusing path with directory parts: use a file name only")
        if not name.lower().endswith(".csv"):
            raise ValueError("Only .csv files can be imported")
        base = os.path.realpath(base_dir or os.getcwd())
        return os.path.join(base, name)

    def import_csv(self, path, base_dir=None):
        """Import expenses from a CSV file and return how many were added.

        Invalid rows are skipped with a warning. A missing file raises OSError.
        """
        imported = 0
        safe_path = self._safe_path(path, base_dir)
        with open(safe_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                try:
                    self.add_expense(
                        float(row["amount"]),
                        row["category"],
                        parse_date(row["date"]),
                        row.get("payment_method") or "cash",
                        row.get("note") or "",
                    )
                    imported += 1
                # Short rows give None values, which raise TypeError or AttributeError
                except (KeyError, ValueError, TypeError, AttributeError) as err:
                    logger.warning("Skipping invalid row %s: %s", row, err)
        return imported
