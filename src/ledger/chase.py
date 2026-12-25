"""Which deliveries without an invoice need a reminder, and which will sort themselves out?

The ordinary rule chases everything older than 30 days. This one asks a better question:
of this vendor's earlier deliveries that had waited just as long, how many were still
waiting 30 days later? Only facts known on the day are used.
"""

import numpy as np

from .items import Items


class Waits:
    """Deliveries that arrived before their invoice, and how long each waited."""

    def __init__(self, x: Items):
        self.pos = np.flatnonzero((x.goods < 390) & (x.invoice > x.goods) & (x.value > 0) & (x.dropped > x.goods))
        self.start = x.goods[self.pos]
        self.end = np.minimum(x.invoice, x.dropped)[self.pos]
        self.invoice = x.invoice[self.pos]
        self.vendor = x.vendor[self.pos]
        self.value = x.value[self.pos]
        self.n_vendors = len(x.vendors)

    def open_on(self, day: float) -> np.ndarray:
        return np.flatnonzero((self.start < day) & (self.end >= day))

    def silent(self, day: float, min_deliveries: int, max_invoiced_share: float, judged_after_days: int) -> np.ndarray:
        """Vendors that almost never bill through this system. Reminders are not the fix for them."""
        old = np.flatnonzero(self.start + judged_after_days <= day)
        n = np.bincount(self.vendor[old], minlength=self.n_vendors)
        billed = np.bincount(self.vendor[old], weights=self.invoice[old] < day, minlength=self.n_vendors)
        return (n >= min_deliveries) & (billed / np.maximum(n, 1) < max_invoiced_share)

    def stuck_chance(self, day: float, rows: np.ndarray, ahead: int, blend: float) -> np.ndarray:
        """Chance that each open delivery in `rows` still has no invoice `ahead` days from now."""
        out = np.zeros(len(rows))
        waited = np.floor(day - self.start[rows])
        past = np.flatnonzero(self.start < day)
        length = self.end[past] - self.start[past]
        for w in np.unique(waited):
            now = np.flatnonzero(waited == w)
            alike = past[(self.start[past] + w + ahead <= day) & (length > w)]  # reached this wait, and the answer is known
            stayed = self.end[alike] - self.start[alike] > w + ahead
            everyone = (stayed.sum() + 1) / (len(alike) + 2) if len(alike) else 0.9
            n = np.bincount(self.vendor[alike], minlength=self.n_vendors)
            k = np.bincount(self.vendor[alike], weights=stayed, minlength=self.n_vendors)
            v = self.vendor[rows[now]]
            out[now] = (k[v] + blend * everyone) / (n[v] + blend)
        return out

    def usual_days(self, day: float, vendor: int, settled: int = 90, least: int = 8) -> float | None:
        """Days by which half of this vendor's earlier deliveries had an invoice."""
        old = (self.vendor == vendor) & (self.start + settled <= day)
        if old.sum() < least:
            return None
        waits = np.where(self.end[old] < day, self.end[old] - self.start[old], np.inf)
        middle = float(np.sort(waits)[(len(waits) - 1) // 2])
        return middle if np.isfinite(middle) else None


def flags(waits: Waits, day: float, cfg: dict, ahead: int | None = None, overdue: int | None = None, keep_silent: bool = False) -> dict[str, np.ndarray]:
    """Two lists of the same length for one day: the ordinary overdue list and the vendor-clock list."""
    ahead = ahead or cfg["look_ahead_days"]
    overdue = overdue or cfg["overdue_days"]
    rows = waits.open_on(day)
    if not keep_silent:
        rows = rows[~waits.silent(day, **cfg["silent_vendor"])[waits.vendor[rows]]]
    waited = day - waits.start[rows]
    chance = waits.stuck_chance(day, rows, ahead, cfg["blend"])
    by_age = waited > overdue
    order = np.lexsort((rows, -waited, -np.round(chance, 9)))[: by_age.sum()]
    by_clock = np.zeros(len(rows), bool)
    by_clock[order] = True
    return {"rows": rows, "waited": waited, "chance": chance, "by_age": by_age, "by_clock": by_clock}
