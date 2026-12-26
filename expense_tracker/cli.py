"""Command line interface for the expense tracker."""

import argparse
import csv
import math
import os
import sqlite3
import sys
from collections import Counter
from datetime import date, datetime

from expense_tracker.models import Expense
from expense_tracker.storage import ExpenseStore
from expense_tracker.tracker import ExpenseTracker

DEFAULT_DB = "northstar.db"
SHORT_ID = 8


def _money(text):
    value = float(text)
    if not math.isfinite(value) or value < 0:
        raise ValueError(text)
    return value


def _month(text):
    return datetime.strptime(text, "%Y-%m").strftime("%Y-%m")


def _tracker(store, **filters):
    tracker = ExpenseTracker(store.get_budget())
    tracker.expenses = store.find(**filters)
    return tracker


def _identity(expense):
    return (round(expense.amount * 100), expense.category, expense.spent_on,
            expense.payment_method, expense.note)


def cmd_add(store, args):
    """Save one expense."""
    expense = Expense(args.amount, args.category, args.date, args.method, args.note)
    store.add_many([expense])
    print(f"Added {expense.id[:SHORT_ID]}: {expense.amount:.2f} {expense.category}")


def cmd_list(store, args):
    """Print saved expenses as a table."""
    tracker = _tracker(store, month=args.month, category=args.category)
    if not tracker.expenses:
        print("No expenses found")
        return
    print(f"{'ID':<10}{'DATE':<12}{'AMOUNT':>10}  {'CATEGORY':<15}{'METHOD':<10}NOTE")
    for e in tracker.expenses:
        print(f"{e.id[:SHORT_ID]:<10}{e.spent_on.isoformat():<12}{e.amount:>10.2f}  "
              f"{e.category:<15}{e.payment_method:<10}{e.note}")
    print(f"{len(tracker.expenses)} expenses, total {tracker.total():.2f}")


def cmd_delete(store, args):
    """Delete one expense by the start of its id."""
    expense = store.delete(args.id)
    print(f"Deleted {expense.id[:SHORT_ID]}: {expense.amount:.2f} {expense.category}")


def cmd_import(store, args):
    """Import a CSV, skipping rows that were already saved by an earlier import."""
    incoming = ExpenseTracker()
    incoming.import_csv(args.file)
    # Count copies instead of using a set, so two identical coffees in one file both stay
    saved = Counter(_identity(e) for e in store.find())
    new = []
    for expense in incoming.expenses:
        key = _identity(expense)
        if saved[key] > 0:
            saved[key] -= 1
        else:
            new.append(expense)
    store.add_many(new)
    skipped = len(incoming.expenses) - len(new)
    print(f"Imported {len(new)} expenses, skipped {skipped} already saved")


def cmd_budget(store, args):
    """Save the monthly budget."""
    store.set_budget(args.amount)
    print(f"Monthly budget set to {args.amount:.2f}")


def cmd_report(store, args):
    """Print the budget status and category breakdown for one month."""
    tracker = _tracker(store, month=args.month)
    report = tracker.monthly_report(args.month)
    print(f"{report['month']}: {report['total']:.2f} ({report['status']})")
    summary = (tracker.payment_method_summary() if args.by == "method"
               else tracker.category_summary())
    for name, row in sorted(summary.items(), key=lambda item: -item[1]["total"]):
        share = 100 * row["total"] / report["total"]
        print(f"  {name:<15}{row['total']:>10.2f}{share:>7.1f}%")
    for warning in report["warnings"]:
        print("WARNING:", warning)


def cmd_export(store, args):
    """Write every expense to a CSV that the import command can read back."""
    expenses = store.find()
    with open(args.file, "x", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["amount", "category", "date", "payment_method", "note"])
        for e in expenses:
            writer.writerow([f"{e.amount:.2f}", e.category, e.spent_on, e.payment_method, e.note])
    print(f"Exported {len(expenses)} expenses to {args.file}")


def build_parser():
    """Describe every command and its options."""
    parser = argparse.ArgumentParser(prog="northstar", description="Track personal expenses")
    parser.add_argument("--db", default=os.environ.get("NORTHSTAR_DB", DEFAULT_DB),
                        help=f"database file (default: {DEFAULT_DB})")
    commands = parser.add_subparsers(required=True, metavar="command")

    def command(name, handler):
        sub = commands.add_parser(name, help=handler.__doc__)
        sub.set_defaults(handler=handler)
        return sub

    add = command("add", cmd_add)
    add.add_argument("amount", type=_money)
    add.add_argument("category")
    add.add_argument("--date", type=date.fromisoformat, default=date.today(), help="YYYY-MM-DD")
    add.add_argument("--method", default="cash")
    add.add_argument("--note", default="")

    listing = command("list", cmd_list)
    listing.add_argument("--month", type=_month, help="YYYY-MM")
    listing.add_argument("--category")

    command("delete", cmd_delete).add_argument("id", help="id shown by the list command")
    command("import", cmd_import).add_argument("file", help="CSV file in this folder")
    command("budget", cmd_budget).add_argument("amount", type=_money)

    report = command("report", cmd_report)
    report.add_argument("month", type=_month, help="YYYY-MM")
    report.add_argument("--by", choices=["category", "method"], default="category")

    command("export", cmd_export).add_argument("file", help="new CSV file to create")
    return parser


def main(argv=None):
    """Run one command. Returns 0 on success and 2 on a user error."""
    args = build_parser().parse_args(argv)
    try:
        with ExpenseStore(args.db) as store:
            args.handler(store, args)
    except (ValueError, OSError, sqlite3.Error) as err:
        print(f"Error: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
