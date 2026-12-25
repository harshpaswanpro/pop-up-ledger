from dataclasses import replace

import numpy as np
import pytest

from ledger.chase import Waits, flags
from ledger.items import NEVER, day_number


def history(n=40):
    """`slow` always takes 40 days. `never` stops billing after day 5 or not at all."""
    return [("slow", d, d + 40) for d in range(n)] + [("never", d, d + 5 if d % 4 == 0 else None) for d in range(n)]


def test_learns_each_vendors_own_pace(make):
    x = make(history() + [("slow", 165, None), ("never", 165, None)])
    w = Waits(x)
    rows = np.array([80, 81])
    slow, never = w.stuck_chance(200, rows, 30, 1)
    assert slow < 0.1 and never > 0.9


def test_usual_days_is_the_middle_wait(make):
    w = Waits(make(history()))
    assert w.usual_days(200, w_vendor(w, "slow")) == 40
    assert w.usual_days(200, w_vendor(w, "never")) is None
    assert w.usual_days(20, w_vendor(w, "slow")) is None


def w_vendor(w, name):
    return ["never", "slow"].index(name)


def test_silent_vendors_are_set_apart(make):
    w = Waits(make([("quiet", d, None) for d in range(10)] + [("normal", d, d + 3) for d in range(10)]))
    normal, quiet = w.silent(100, 8, 0.2, 45)
    assert quiet and not normal


def test_both_lists_are_the_same_length(real, cfg):
    f = flags(Waits(real), day_number("2018-09-03"), cfg)
    assert f["by_age"].sum() == f["by_clock"].sum() == 5689


def test_nothing_after_the_day_changes_the_list(real, cfg):
    """The rule must not see the future: hide everything after the day and compare."""
    day = day_number("2018-09-03")
    hidden = {k: np.where(getattr(real, k) >= day, NEVER, getattr(real, k)) for k in ("goods", "invoice", "dropped")}
    a, b = Waits(real), Waits(replace(real, **hidden))
    fa, fb = flags(a, day, cfg), flags(b, day, cfg)
    assert list(real.item[a.pos[fa["rows"]]]) == list(real.item[b.pos[fb["rows"]]])
    assert np.allclose(fa["chance"], fb["chance"]) and (fa["by_clock"] == fb["by_clock"]).all()


@pytest.mark.parametrize("day", ["2018-07-02", "2018-12-10"])
def test_chances_are_chances(real, cfg, day):
    c = flags(Waits(real), day_number(day), cfg)["chance"]
    assert (c > 0).all() and (c < 1).all()
