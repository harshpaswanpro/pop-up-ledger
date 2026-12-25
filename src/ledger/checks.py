"""Data checks. A failed check stops the run, so a bad file never becomes a chase list."""

import numpy as np

from .items import NEVER, Items


def run_checks(x: Items) -> list[tuple[str, bool]]:
    known = x.ordered < NEVER
    return [
        ("there are items", len(x) > 0),
        ("no order item appears twice", len(np.unique(x.item)) == len(x)),
        ("every item has an order date", bool(known.all())),
        ("no negative values", bool((x.value >= 0).all())),
        ("receipts and cancellations roughly balance", bool((x.goods_left > -50).all())),
        ("a payment count goes with a payment date", bool(((x.paid_n > 0) == (x.paid < NEVER)).all())),
        ("few invoices before the order", float(np.mean(x.invoice < x.ordered)) < 0.05),
        ("at least 9 in 10 items reach goods, invoice or cancellation", float(np.mean((x.goods < NEVER) | (x.invoice < NEVER) | (x.dropped < NEVER))) > 0.9),
    ]


def require(x: Items) -> None:
    bad = [name for name, ok in run_checks(x) if not ok]
    if bad:
        raise ValueError("data check failed: " + "; ".join(bad))
