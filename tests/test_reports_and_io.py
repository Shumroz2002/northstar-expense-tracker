from datetime import date

import pytest

from expense_tracker.cli import main
from expense_tracker.tracker import ExpenseTracker

CSV = """amount,category,date,payment_method,note
800,rent,2026-11-01,debit,November rent
45.50,food,2026-11-03,debit,
650,electronics,2026-11-12,credit,
abc,food,2026-11-13,cash,bad row
"""


@pytest.fixture
def csv_file(tmp_path):
    path = tmp_path / "expenses.csv"
    path.write_text(CSV)
    return path


@pytest.mark.parametrize(
    "budget, expected",
    [(0, "no budget"), (100, "over budget"), (1000, "near budget"), (5000, "under budget")],
)
def test_budget_status(budget, expected):
    t = ExpenseTracker(budget)
    t.add_expense(950, "rent", date(2026, 11, 1))
    assert t.monthly_report("2026-11")["status"] == expected


def test_large_expense_without_note_warns():
    t = ExpenseTracker(2000)
    t.add_expense(700, "electronics", date(2026, 11, 2))
    t.add_expense(900, "rent", date(2026, 11, 1))
    t.add_expense(600, "travel", date(2026, 11, 5), note="flight")
    warnings = t.monthly_report("2026-11")["warnings"]
    assert warnings == ["Large expense without note: 700"]


def test_payment_method_summary_handles_blank():
    t = ExpenseTracker()
    t.add_expense(10, "food", date(2026, 11, 1), "")
    t.add_expense(30, "food", date(2026, 11, 2), "Debit")
    summary = t.payment_method_summary()
    assert summary["uncategorized"]["count"] == 1
    assert summary["debit"]["average"] == 30


def test_none_amount_rejected():
    with pytest.raises(ValueError):
        ExpenseTracker().add_expense(None, "food", date(2026, 11, 1))


def test_import_csv_skips_bad_rows(csv_file):
    t = ExpenseTracker()
    assert t.import_csv(csv_file) == 3
    assert t.total() == 1495.5


def test_import_missing_file_returns_zero(tmp_path):
    assert ExpenseTracker().import_csv(tmp_path / "missing.csv") == 0


def test_cli_prints_report(csv_file, capsys):
    assert main([str(csv_file), "2026-11", "1000"]) == 0
    out = capsys.readouterr().out
    assert "Imported 3 expenses" in out
    assert "over budget" in out
    assert "WARNING" in out


def test_cli_usage_message(capsys):
    assert main([]) == 1
    assert "Usage" in capsys.readouterr().out
