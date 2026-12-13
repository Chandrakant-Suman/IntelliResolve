"""Synthetic ledger calculations with intentional defects for investigation.

Each row is (transaction_id, amount, status, customer, agent). Statuses are
"paid", "pending" and "reversed". IntelliResolve may propose replacements for
these functions; sandbox/acceptance.json holds the trusted expectations.
"""


def collections_total(rows):
    """Dashboard total of collected payments."""
    return sum(amount for tx, amount, status, *_ in rows if status == "paid")


def report_total(rows):
    """Exported report total of settled collections."""
    return sum(amount for tx, amount, status, *_ in rows)
