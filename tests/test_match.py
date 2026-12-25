import numpy as np
import pytest

from ledger.checks import require, run_checks
from ledger.items import NEVER, STATES, day_date, day_number, state
from ledger.match import exceptions


def test_days_go_both_ways():
    assert str(day_date(day_number("2018-09-03"))) == "2018-09-03"


def test_state_follows_the_paper(make):
    x = make([("a", 5, 10), ("a", None, 3)], paid=[20, NEVER], paid_n=[1, 0])
    names = [STATES[state(x, d)[0]] for d in (1, 6, 11, 21)]
    assert names == ["waiting for goods", "waiting for invoice", "waiting for payment", "paid"]
    assert STATES[state(x, 6)[1]] == "invoice came first"
    assert state(x, 0)[0] == -1


def test_each_exception_is_found(make):
    x = make(
        [("a", None, 4), ("a", 5, 6), ("a", 5, 6), ("a", None, 6), ("a", 5, 6)],
        paid=[9, 9, 9, NEVER, 9],
        invoices_left=[1, 2, 1, 1, 1],
        price_changed=[NEVER, NEVER, 8, NEVER, 3],
    )
    found = {k: list(v) for k, v in exceptions(x).items()}
    assert found == {"paid, no goods on record": [0], "more invoices than deliveries": [1], "price changed after the invoice": [2], "invoice came first": [3]}


def test_real_file_passes_its_checks(real):
    assert all(ok for _, ok in run_checks(real))
    assert len(real) == 230_588


def test_bad_file_stops_the_run(make):
    x = make([("a", 1, 2), ("a", 1, 2)], item=["same", "same"])
    with pytest.raises(ValueError, match="appears twice"):
        require(x)


def test_stages_add_up_to_everything_ordered(real):
    day = day_number("2018-09-03")
    s = state(real, day)
    assert np.isin(s, range(-1, 6)).all()
    assert (s >= 0).sum() == (real.ordered < day).sum()
