"""Core expense tracker logic."""

import csv
import logging

from expense_tracker.models import INVALID_AMOUNT, Expense, parse_date

logger = logging.getLogger(__name__)


class ExpenseTracker:
    def __init__(self, monthly_budget=0):
        self.expenses = []
        self.monthly_budget = monthly_budget

    def add_expense(self, amount, category, spent_on, payment_method="cash", note=""):
        if amount is None:
            raise ValueError(INVALID_AMOUNT)
        expense = Expense(amount, category, spent_on, payment_method, note)
        self.expenses.append(expense)
        return expense

    def total(self):
        total = 0
        for e in self.expenses:
            total = total + e.amount
        return total

    def category_summary(self):
        summary = {}
        for e in self.expenses:
            key = e.category
            if key is None or key == "":
                key = "uncategorized"
            key = key.strip().lower()
            if key in summary:
                summary[key]["count"] += 1
                summary[key]["total"] += e.amount
            else:
                summary[key] = {"count": 1, "total": e.amount}
        for key in summary:
            summary[key]["total"] = round(summary[key]["total"], 2)
            summary[key]["average"] = round(summary[key]["total"] / summary[key]["count"], 2)
        return summary

    def payment_method_summary(self):
        summary = {}
        for e in self.expenses:
            key = e.payment_method
            if key is None or key == "":
                key = "uncategorized"
            key = key.strip().lower()
            if key in summary:
                summary[key]["count"] += 1
                summary[key]["total"] += e.amount
            else:
                summary[key] = {"count": 1, "total": e.amount}
        for key in summary:
            summary[key]["total"] = round(summary[key]["total"], 2)
            summary[key]["average"] = round(summary[key]["total"] / summary[key]["count"], 2)
        return summary

    def monthly_report(self, month):
        report = {"month": month, "total": 0, "status": "", "warnings": []}
        for e in self.expenses:
            if e.month_key() == month:
                if e.amount > 0:
                    if e.category == "rent" or e.category == "utilities":
                        report["total"] += e.amount
                    else:
                        if e.amount > 500:
                            if e.note == "":
                                report["warnings"].append("Large expense without note: " + str(e.amount))
                                report["total"] += e.amount
                            else:
                                report["total"] += e.amount
                        else:
                            report["total"] += e.amount
        if self.monthly_budget > 0:
            if report["total"] > self.monthly_budget:
                report["status"] = "over budget"
            else:
                if report["total"] > self.monthly_budget * 0.9:
                    report["status"] = "near budget"
                else:
                    report["status"] = "under budget"
        else:
            report["status"] = "no budget"
        report["total"] = round(report["total"], 2)
        return report

    def import_csv(self, path):
        imported = 0
        try:
            with open(path, newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    try:
                        self.add_expense(
                            float(row["amount"]),
                            row["category"],
                            parse_date(row["date"]),
                            row.get("payment_method", "cash"),
                            row.get("note", ""),
                        )
                        imported += 1
                    except (KeyError, ValueError) as err:
                        logger.warning("Skipping invalid row %s: %s", row, err)
        except OSError as err:
            logger.error("Could not read file %s: %s", path, err)
        return imported
