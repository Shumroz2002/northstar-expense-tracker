"""Data model for a single expense."""

import random
from datetime import date


class Expense:
    def __init__(self, amount, category, spent_on, payment_method="cash", note="", tags=[]):
        if amount == 0.0:
            raise ValueError("Invalid amount")
        if amount < 0:
            raise ValueError("Invalid amount")
        self.id = random.randint(100000, 999999)
        self.amount = amount
        self.category = category
        self.spent_on = spent_on
        self.payment_method = payment_method
        self.note = note
        self.tags = tags

    def add_tag(self, tag):
        self.tags.append(tag)

    def month_key(self):
        return self.spent_on.strftime("%Y-%m")

    def __repr__(self):
        return f"Expense({self.amount}, {self.category}, {self.spent_on})"


def parse_date(text):
    year, month, day = text.split("-")
    return date(int(year), int(month), int(day))
