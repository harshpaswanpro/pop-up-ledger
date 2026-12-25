"""Load the order items and say where each one stands on a given day."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

import duckdb
import numpy as np

DAY0 = datetime(2018, 1, 1)
NEVER = 1e9
STATES = ["waiting for goods", "waiting for invoice", "waiting for payment", "paid", "invoice came first", "cancelled"]


def day_number(d: date | str) -> int:
    d = date.fromisoformat(d) if isinstance(d, str) else d
    return (d - DAY0.date()).days


def day_date(n: int) -> date:
    return DAY0.date() + timedelta(days=int(n))


@dataclass
class Items:
    item: np.ndarray
    vendor: np.ndarray  # position in `vendors`
    vendors: list[str]
    area: np.ndarray
    value: np.ndarray
    ordered: np.ndarray  # dates are days since 1 January 2018, NEVER when it did not happen
    goods: np.ndarray
    invoice: np.ndarray
    dropped: np.ndarray
    paid: np.ndarray
    price_changed: np.ndarray
    goods_left: np.ndarray  # receipts minus cancelled receipts
    invoices_left: np.ndarray
    paid_n: np.ndarray

    def __len__(self) -> int:
        return len(self.item)


def load(path: Path) -> Items:
    when = ", ".join(f"coalesce(epoch({c} - timestamp '2018-01-01') / 86400, {NEVER}) as {c}" for c in ["ordered", "goods", "invoice", "dropped", "paid", "price_changed"])
    types = "{'item':'varchar','vendor':'varchar','area':'varchar','value':'double','ordered':'timestamp','goods':'timestamp','invoice':'timestamp','dropped':'timestamp','paid':'timestamp','price_changed':'timestamp'}"
    q = f"""select item, vendor, coalesce(area, 'Not given') as area, value, {when}, goods_n - goods_cancelled as goods_left,
            invoice_n - invoice_cancelled as invoices_left, paid_n from read_csv(?, types={types}) order by ordered, item"""
    t = duckdb.connect().execute(q, [str(path)]).fetchnumpy()
    t = {k: np.asarray(v) for k, v in t.items()}
    vendors, code = np.unique(t.pop("vendor").astype(str), return_inverse=True)
    return Items(vendor=code, vendors=list(vendors), **t)


def state(x: Items, day: float) -> np.ndarray:
    """Where each item stands on the morning of `day`: a position in STATES, or -1 if not ordered yet."""
    goods, invoice = x.goods < day, x.invoice < day
    out = np.select([x.paid < day, x.dropped < day, goods & invoice, goods, invoice], [3, 5, 2, 1, 4], 0)
    return np.where(x.ordered < day, out, -1)
