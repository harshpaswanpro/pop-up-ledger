from pathlib import Path

import numpy as np
import pytest
import yaml

from ledger.items import NEVER, Items, load

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope="session")
def cfg():
    return yaml.safe_load((ROOT / "config.yml").read_text(encoding="utf8"))


@pytest.fixture(scope="session")
def real():
    return load(ROOT / "data/items.csv.gz")


@pytest.fixture
def make():
    """Build a small set of items from (vendor, goods day, invoice day), with any other field as a list."""

    def build(rows, **other):
        n = len(rows)
        vendors = sorted({r[0] for r in rows})
        day = {k: np.array([NEVER if r[i] is None else r[i] for r in rows], float) for i, k in ((1, "goods"), (2, "invoice"))}
        base = {
            "item": np.array([f"i{i}" for i in range(n)]),
            "vendor": np.array([vendors.index(r[0]) for r in rows]),
            "vendors": vendors,
            "area": np.array(["Paint"] * n),
            "value": np.full(n, 100.0),
            "ordered": np.zeros(n),
            "dropped": np.full(n, NEVER),
            "paid": np.full(n, NEVER),
            "price_changed": np.full(n, NEVER),
            "goods_left": (day["goods"] < NEVER).astype(int),
            "invoices_left": (day["invoice"] < NEVER).astype(int),
            "paid_n": np.zeros(n, int),
        }
        return Items(**(base | day | {k: np.array(v) for k, v in other.items()}))

    return build
