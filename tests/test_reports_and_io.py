from datetime import date

import pytest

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
    assert t.import_csv(csv_file.name, base_dir=csv_file.parent) == 3
    assert t.total() == 1495.5


def test_import_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        ExpenseTracker().import_csv("missing.csv", base_dir=tmp_path)


def test_import_skips_short_rows(tmp_path):
    (tmp_path / "short.csv").write_text("amount,category,date\n5\n7,food,2026-11-01\n")
    assert ExpenseTracker().import_csv("short.csv", base_dir=tmp_path) == 1


@pytest.mark.parametrize("amount", [float("nan"), float("inf"), 0.001])
def test_unusable_amounts_rejected(amount):
    with pytest.raises(ValueError):
        ExpenseTracker().add_expense(amount, "food", date(2026, 11, 1))


def test_fixed_category_ignores_case():
    t = ExpenseTracker()
    t.add_expense(900, "Rent", date(2026, 11, 1))
    assert t.monthly_report("2026-11")["warnings"] == []


def test_import_rejects_path_traversal(tmp_path):
    with pytest.raises(ValueError):
        ExpenseTracker().import_csv("../../etc/passwd.csv", base_dir=tmp_path)


def test_import_rejects_non_csv(tmp_path):
    with pytest.raises(ValueError):
        ExpenseTracker().import_csv("notes.txt", base_dir=tmp_path)


def test_import_rejects_absolute_path(csv_file):
    with pytest.raises(ValueError):
        ExpenseTracker().import_csv(str(csv_file), base_dir=csv_file.parent)
