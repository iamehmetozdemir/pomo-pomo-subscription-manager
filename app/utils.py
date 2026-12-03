"""Small validation helpers shared by all route modules."""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

CURRENCIES = ("TRY", "USD", "EUR", "GBP")
INTERVALS = ("weekly", "monthly", "quarterly", "yearly")

# Monthly-equivalent cost of a subscription (used in SQL text of the CQ files).
MONTHLY_FACTOR = {"weekly": "52/12", "monthly": "1", "quarterly": "1/3", "yearly": "1/12"}


def clean(value):
    """Strip a form value; empty string becomes None."""
    if value is None:
        return None
    value = value.strip()
    return value or None


def parse_decimal(value):
    value = clean(value)
    if value is None:
        return None
    try:
        return Decimal(value.replace(",", "."))
    except InvalidOperation:
        raise ValueError(f"'{value}' is not a valid number")


def parse_int(value):
    value = clean(value)
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        raise ValueError(f"'{value}' is not a valid whole number")


def parse_date(value):
    value = clean(value)
    if value is None:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"'{value}' is not a valid date (YYYY-MM-DD)")


def parse_datetime(value):
    value = clean(value)
    if value is None:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        raise ValueError(f"'{value}' is not a valid date and time")


def pick(value, allowed, default=None):
    """Return value only if it is one of the allowed choices (whitelist)."""
    return value if value in allowed else default
