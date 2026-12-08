"""Tiny command line interface for the expense tracker."""

import sys

from expense_tracker.tracker import ExpenseTracker


def main(argv=None):
    """Import a CSV file and print the monthly report. Returns an exit code."""
    argv = argv if argv is not None else sys.argv[1:]
    if len(argv) < 2:
        print("Usage: python -m expense_tracker.cli <file.csv> <YYYY-MM> [budget]")
        return 1
    budget = float(argv[2]) if len(argv) > 2 else 0
    tracker = ExpenseTracker(budget)
    try:
        count = tracker.import_csv(argv[0])
    except ValueError as err:
        print(f"Error: {err}")
        return 2
    report = tracker.monthly_report(argv[1])
    print(f"Imported {count} expenses")
    print(f"{report['month']}: {report['total']} ({report['status']})")
    for warning in report["warnings"]:
        print("WARNING:", warning)
    return 0


if __name__ == "__main__":
    sys.exit(main())
