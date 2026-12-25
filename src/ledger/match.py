"""The three-way match: does the order agree with the goods and the invoice?"""

import numpy as np

from .items import NEVER, Items

CHECKS = {
    "paid, no goods on record": "Money went out but no delivery is recorded.",
    "more invoices than deliveries": "May be a part-invoice, or the same delivery billed twice.",
    "price changed after the invoice": "The order was edited to a new price once the invoice was in.",
    "invoice came first": "The invoice is in but the goods are not, so it should stay unpaid.",
}


def exceptions(x: Items) -> dict[str, np.ndarray]:
    """Positions of the items a person should look at, by reason, using everything known at the end of the data."""
    paid = x.paid < NEVER
    billed = x.invoice < NEVER
    return {
        "paid, no goods on record": np.flatnonzero(paid & (x.goods_left <= 0)),
        "more invoices than deliveries": np.flatnonzero((x.goods_left > 0) & (x.invoices_left > x.goods_left)),
        "price changed after the invoice": np.flatnonzero(billed & (x.price_changed < NEVER) & (x.price_changed > x.invoice)),
        "invoice came first": np.flatnonzero(billed & (x.goods >= NEVER) & ~paid & (x.dropped >= NEVER) & (x.invoices_left > 0)),
    }
