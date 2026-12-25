"""Build the pop-up book: one self-contained page with its data inside."""

import json
from pathlib import Path

import numpy as np

from .chase import Waits, flags
from .items import NEVER, Items, day_date, day_number, state
from .match import exceptions


def street(x: Items) -> list[dict]:
    """How many items sit at each stage every Monday of 2018, and how many moved on that week."""
    out = []
    for day in range(0, 365, 7):
        s = state(x, day)
        moved = [int(((c >= day) & (c < day + 7)).sum()) for c in (x.ordered, x.goods, x.invoice, x.paid)]
        out.append(
            {
                "monday": str(day_date(day)),
                "waiting": [int((s == i).sum()) for i in range(3)],
                "paid": int((s == 3).sum()),
                "value": [round(float(x.value[s == i].sum())) for i in range(3)],
                "moved": moved,
            }
        )
    return out


def desk(x: Items, waits: Waits, cfg: dict, n: int = 8) -> list[dict]:
    """Eight real deliveries for the game, drawn at random from the page date: half ended up stuck, half did not."""
    day = day_number(str(cfg["page_date"]))
    f = flags(waits, day, cfg)
    stuck = waits.end[f["rows"]] >= day + cfg["look_ahead_days"]
    usual = {int(v): waits.usual_days(day, int(v)) for v in np.unique(waits.vendor[f["rows"]])}
    able = np.array([usual[int(v)] is not None for v in waits.vendor[f["rows"]]]) & (f["waited"] >= 5)
    rng = np.random.default_rng(cfg["seed"])
    pick = np.concatenate([rng.choice(np.flatnonzero(able & (stuck == w)), n // 2, replace=False) for w in (True, False)])
    out = []
    for i in rng.permutation(pick):
        r = f["rows"][i]
        end = waits.end[r]
        out.append(
            {
                "vendor": x.vendors[waits.vendor[r]],
                "area": str(x.area[waits.pos[r]]),
                "value": round(float(waits.value[r])),
                "waited": int(f["waited"][i]),
                "usual": round(usual[int(waits.vendor[r])]),
                "earlier": int(((waits.vendor == waits.vendor[r]) & (waits.start + 90 <= day)).sum()),
                "chance": round(float(f["chance"][i]), 2),
                "stuck": bool(stuck[i]),
                "came_after": None if end >= NEVER else int(end - day),
                "age_says": bool(f["by_age"][i]),
                "clock_says": bool(f["by_clock"][i]),
            }
        )
    return out


def city(x: Items, waits: Waits, cfg: dict, n: int = 36) -> dict:
    """The vendors with the most deliveries waiting on the page date, and who each list would chase."""
    day = day_number(str(cfg["page_date"]))
    f = flags(waits, day, cfg)
    stuck = waits.end[f["rows"]] >= day + cfg["look_ahead_days"]
    v = waits.vendor[f["rows"]]
    count = np.bincount(v, minlength=len(x.vendors))
    top = np.argsort(-count, kind="stable")[:n]
    a, c = f["by_age"], f["by_clock"]
    rows = [
        {
            "vendor": x.vendors[t],
            "waiting": int(count[t]),
            "stuck": int(stuck[v == t].sum()),
            "age": [int((a & (v == t)).sum()), int((a & stuck & (v == t)).sum())],
            "clock": [int((c & (v == t)).sum()), int((c & stuck & (v == t)).sum())],
            "usual": waits.usual_days(day, int(t)),
        }
        for t in top
    ]
    return {"vendors": rows, "open": len(v), "chased": int(a.sum()), "right": [int((a & stuck).sum()), int((c & stuck).sum())], "stuck": int(stuck.sum())}


def page_data(x: Items, cfg: dict, result: dict) -> dict:
    waits = Waits(x)
    found = {k: [len(v), round(float(x.value[v].sum()))] for k, v in exceptions(x).items()}
    totals = {"items": len(x), "vendors": len(np.unique(x.vendor)), "value": round(float(x.value.sum()))}
    return {"date": str(cfg["page_date"]), "totals": totals, "street": street(x), "desk": desk(x, waits, cfg), "city": city(x, waits, cfg), "found": found, "result": result}


def build(data: dict, out: Path) -> None:
    page = Path(__file__).with_name("site.html").read_text(encoding="utf8")
    text = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    out.write_text(page.replace("/*DATA*/null", text), encoding="utf8", newline="\n")
