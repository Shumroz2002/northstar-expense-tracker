from datetime import date

import pytest

from expense_tracker.tracker import ExpenseTracker


def make_tracker():
    t = ExpenseTracker(monthly_budget=1000)
    t.add_expense(800, "rent", date(2026, 11, 1))
    t.add_expense(45.5, "Food", date(2026, 11, 3), "debit")
    t.add_expense(20, "food", date(2026, 11, 9), "cash")
    t.add_expense(60, "transport", date(2026, 10, 30), "credit")
    return t


def test_total():
    assert make_tracker().total() == 925.5


def test_category_summary_groups_case_insensitive():
    summary = make_tracker().category_summary()
    assert summary["food"]["count"] == 2
    assert summary["food"]["total"] == 65.5


def test_monthly_report_under_budget():
    report = make_tracker().monthly_report("2026-11")
    assert report["total"] == 865.5
    assert report["status"] == "under budget"


def test_negative_amount_rejected():
    with pytest.raises(ValueError):
        ExpenseTracker().add_expense(-5, "food", date(2026, 11, 1))


def test_total_has_no_float_drift():
    # Independently tested risk: Sonar does not flag float money drift
    t = ExpenseTracker()
    for _ in range(3):
        t.add_expense(0.1, "snacks", date(2026, 11, 1))
    assert t.total() == 0.3
