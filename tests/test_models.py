from datetime import date

import pytest

from expense_tracker.models import Expense, parse_date


def test_zero_amount_rejected():
    with pytest.raises(ValueError):
        Expense(0, "food", date(2026, 11, 1))


def test_tags_are_not_shared_between_expenses():
    a = Expense(5, "food", date(2026, 11, 1))
    b = Expense(6, "food", date(2026, 11, 1))
    a.add_tag("lunch")
    assert a.tags == ["lunch"]
    assert b.tags == []


def test_ids_are_unique():
    a = Expense(5, "food", date(2026, 11, 1))
    b = Expense(5, "food", date(2026, 11, 1))
    assert a.id != b.id


def test_month_key_and_repr():
    e = Expense(12.5, "books", date(2026, 3, 7))
    assert e.month_key() == "2026-03"
    assert "books" in repr(e)


def test_parse_date():
    assert parse_date("2026-11-22") == date(2026, 11, 22)
