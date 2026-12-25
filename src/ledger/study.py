"""Replay 24 Mondays and count false alarms for both lists. Nothing from after each Monday is used to choose."""

from concurrent.futures import ProcessPoolExecutor

import numpy as np

from .chase import Waits, flags
from .items import Items, day_date, day_number

DATA_END = 380  # mid January 2019, when the log stops being complete


def weeks(cfg: dict, ahead: int) -> list[int]:
    first = day_number(str(cfg["test_first_monday"]))
    return [d for d in range(first, first + 7 * cfg["test_weeks"], 7) if d + ahead <= DATA_END]


def one_setting(x: Items, cfg: dict, ahead: int, overdue: int, keep_silent: bool = False) -> dict:
    waits, rows = Waits(x), []
    for day in weeks(cfg, ahead):
        f = flags(waits, day, cfg, ahead, overdue, keep_silent)
        stuck = waits.end[f["rows"]] >= day + ahead
        value = waits.value[f["rows"]]
        a, c = f["by_age"], f["by_clock"]
        rows.append([len(stuck), stuck.sum(), a.sum(), (a & stuck).sum(), (c & stuck).sum(), value[stuck].sum(), value[a & stuck].sum(), value[c & stuck].sum()])
    t = np.array(rows, float)
    s = t.sum(0)

    def fewer(m):
        return 1 - (m[..., 2] - m[..., 4]) / (m[..., 2] - m[..., 3])

    draws = np.random.default_rng(cfg["seed"]).integers(0, len(t), (4000, len(t)))
    low, high = np.quantile(fewer(t[draws].sum(1)), [0.025, 0.975])
    return {
        "look_ahead_days": ahead,
        "overdue_days": overdue,
        "weeks": len(t),
        "open_a_week": round(s[0] / len(t)),
        "chased_a_week": round(s[2] / len(t)),
        "right": {"age": round(s[3] / s[2], 4), "clock": round(s[4] / s[2], 4)},
        "stuck_found": {"age": round(s[3] / s[1], 4), "clock": round(s[4] / s[1], 4)},
        "money_found": {"age": round(s[6] / s[5], 4), "clock": round(s[7] / s[5], 4)},
        "fewer_false_alarms": round(float(fewer(s)), 4),
        "range": [round(float(low), 4), round(float(high), 4)],
        "by_week": [
            {"monday": str(day_date(d)), "chased": int(r[2]), "false_age": int(r[2] - r[3]), "false_clock": int(r[2] - r[4])} for d, r in zip(weeks(cfg, ahead), t, strict=True)
        ],
    }


def study(x: Items, cfg: dict, workers: int = 4) -> dict:
    ahead, over = cfg["look_ahead_days"], cfg["overdue_days"]
    settings = {"main": (ahead, over), "overdue_45": (ahead, 45), "overdue_60": (ahead, 60), "ahead_14": (14, over), "ahead_45": (45, over), "with_silent": (ahead, over, True)}
    with ProcessPoolExecutor(workers) as pool:
        jobs = {k: pool.submit(one_setting, x, cfg, *v) for k, v in settings.items()}
        out = {k: j.result() for k, j in jobs.items()}
    for k in list(out)[1:]:
        out[k].pop("by_week")
    return out
