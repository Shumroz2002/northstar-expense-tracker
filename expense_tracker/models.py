"""Data model for a single expense."""

import math
import uuid
from datetime import date

INVALID_AMOUNT = "Invalid amount"


class Expense:
    """A single expense with amount, category, date, payment method and tags."""

    def __init__(self, amount, category, spent_on, payment_method="cash", note="", tags=None):
        if amount is None or not math.isfinite(amount) or round(amount, 2) <= 0:
            raise ValueError(INVALID_AMOUNT)
        self.id = uuid.uuid4().hex
        self.amount = amount
        self.category = category
        self.spent_on = spent_on
        self.payment_method = payment_method
        self.note = note
        self.tags = list(tags) if tags is not None else []

    def add_tag(self, tag):
        """Attach a tag to this expense."""
        self.tags.append(tag)

    def month_key(self):
        """Return the month of this expense as YYYY-MM."""
        return self.spent_on.strftime("%Y-%m")

    def __repr__(self):
        return f"Expense({self.amount}, {self.category}, {self.spent_on})"


def parse_date(text):
    """Convert a YYYY-MM-DD string into a date object."""
    year, month, day = text.split("-")
    return date(int(year), int(month), int(day))
