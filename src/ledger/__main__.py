"""Commands: extract, status, chase, study, report."""

import argparse
import json
import logging
import sys
from pathlib import Path

import yaml

from . import charts, reports, site
from .checks import require, run_checks
from .items import STATES, day_number, load, state
from .study import study

log = logging.getLogger("ledger")


def settings(path: Path) -> dict:
    cfg = yaml.safe_load(path.read_text(encoding="utf8"))
    cfg["data"] = path.parent / cfg["data"]
    return cfg


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="ledger", description="Match orders, goods and invoices, and choose which vendors to chase")
    p.add_argument("--config", type=Path, default=Path("config.yml"))
    sub = p.add_subparsers(dest="command", required=True)
    e = sub.add_parser("extract", help="rebuild the item file from the original event log")
    e.add_argument("source", type=Path)
    s = sub.add_parser("status", help="where every order item stands on a day")
    s.add_argument("date")
    c = sub.add_parser("chase", help="the vendors and deliveries to chase on a day")
    c.add_argument("date")
    c.add_argument("--out", type=Path, default=Path("chase_list.csv"))
    sub.add_parser("study", help="replay the 24 test weeks")
    sub.add_parser("report", help="workbook, chase list, charts and the page")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        cfg = settings(a.config)
        root = a.config.resolve().parent
        if a.command == "extract":
            from .extract import extract

            log.info("%d items written to %s", extract(a.source, cfg["data"]), cfg["data"])
            return 0
        x = load(cfg["data"])
        require(x)
        if a.command == "status":
            now = state(x, day_number(a.date))
            for i, name in enumerate(STATES):
                print(f"{name:22s}{(now == i).sum():>9,}{x.value[now == i].sum():>16,.0f}")
        elif a.command == "chase":
            rows = reports.chase_rows(x, cfg, a.date)
            if not rows:
                log.info("nothing to chase on %s", a.date)
                return 0
            reports.write_csv(rows, a.out)
            log.info("%d deliveries from %d vendors written to %s", len(rows), len({r["vendor"] for r in rows}), a.out)
        elif a.command == "study":
            out = study(x, cfg)
            (root / "reports/results.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf8", newline="\n")
            log.info("%.0f%% fewer needless reminders", out["main"]["fewer_false_alarms"] * 100)
        elif a.command == "report":
            result = json.loads((root / "reports/results.json").read_text(encoding="utf8"))
            for name, ok in run_checks(x):
                log.info("check: %s: %s", name, "ok" if ok else "FAILED")
            on = str(cfg["page_date"])
            reports.write_csv(reports.chase_rows(x, cfg, on), root / "reports/chase_list.csv")
            reports.month_end_pack(x, cfg, on, root / "reports/month_end_pack.xlsx")
            charts.lists(result["main"], root / "assets/lists.png")
            charts.weeks(result["main"], root / "assets/weeks.png")
            site.build(site.page_data(x, cfg, result), root / "docs/index.html")
            log.info("reports, charts and page written")
    except (FileNotFoundError, ValueError, KeyError) as err:
        log.error("%s", err)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
