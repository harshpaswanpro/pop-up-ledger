"""The files a finance desk would open: a chase list and a month-end workbook."""

import csv
from pathlib import Path

import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from .chase import Waits, flags
from .items import STATES, Items, day_date, day_number, state
from .match import CHECKS, exceptions


def chase_rows(x: Items, cfg: dict, on: str) -> list[dict]:
    """Every delivery to chase on one day, grouped by vendor, biggest vendor balance first."""
    day, waits = day_number(on), Waits(x)
    f = flags(waits, day, cfg)
    usual, out = {}, []
    for r, waited, chance in zip(f["rows"][f["by_clock"]], f["waited"][f["by_clock"]], f["chance"][f["by_clock"]], strict=True):
        v = int(waits.vendor[r])
        if v not in usual:
            usual[v] = waits.usual_days(day, v)
        out.append(
            {
                "vendor": x.vendors[v],
                "order_item": x.item[waits.pos[r]],
                "arrived": str(day_date(np.floor(waits.start[r]))),
                "days_waiting": int(waited),
                "vendor_usual_days": "" if usual[v] is None else round(usual[v]),
                "chance_still_open_in_30_days": round(float(chance), 2),
                "value": round(float(waits.value[r])),
            }
        )
    total = {}
    for r in out:
        total[r["vendor"]] = total.get(r["vendor"], 0) + r["value"]
    return sorted(out, key=lambda r: (-total[r["vendor"]], r["vendor"], -r["value"], r["order_item"]))


def write_csv(rows: list[dict], path: Path) -> None:
    with open(path, "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def _sheet(book: Workbook, title: str, note: str, head: list[str], rows: list[list], widths: list[int]):
    ws = book.create_sheet(title)
    ws.append([note])
    ws["A1"].font = Font(italic=True, color="555555")
    ws.append([])
    ws.append(head)
    for c in ws[3]:
        c.font, c.fill, c.alignment = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F3A5F"), Alignment(wrap_text=True, vertical="top")
    for r in rows:
        ws.append(r)
    for i, w in enumerate(widths):
        ws.column_dimensions["ABCDEFGHIJ"[i]].width = w
    ws.freeze_panes = "A4"
    if rows:
        ws.auto_filter.ref = f"A3:{'ABCDEFGHIJ'[len(head) - 1]}{len(rows) + 3}"
    return ws


def month_end_pack(x: Items, cfg: dict, on: str, path: Path) -> None:
    day = day_number(on)
    rows = chase_rows(x, cfg, on)
    book = Workbook()
    book.remove(book.active)

    now = state(x, day)
    ws = _sheet(
        book,
        "Where things stand",
        f"Every three-way-match order item placed since 1 January 2018, on the morning of {on}.",
        ["Stage", "Items", "Value"],
        [[s, int((now == i).sum()), float(x.value[now == i].sum())] for i, s in enumerate(STATES)],
        [26, 14, 18],
    )
    last = 3 + len(STATES)
    ws.append(["Total", f"=SUM(B4:B{last})", f"=SUM(C4:C{last})"])
    for c in ws[last + 1]:
        c.font = Font(bold=True)

    n = len(rows) + 3
    vendors = list(dict.fromkeys(r["vendor"] for r in rows))
    by = [[v, f"=COUNTIF('Deliveries to chase'!A$4:A${n},A{i})", f"=SUMIF('Deliveries to chase'!A$4:A${n},A{i},'Deliveries to chase'!G$4:G${n})"] for i, v in enumerate(vendors, 4)]
    _sheet(
        book,
        "Vendors to email",
        "One email per vendor covers all of its late invoices. Largest balance first.",
        ["Vendor", "Deliveries without an invoice", "Value"],
        by,
        [14, 20, 18],
    )
    head = ["Vendor", "Order item", "Goods arrived", "Days waiting", "Usual days for this vendor", "Chance still open in 30 days", "Value"]
    _sheet(
        book,
        "Deliveries to chase",
        "Goods are here, the invoice is not, and this vendor's own record says it will not fix itself soon.",
        head,
        [list(r.values()) for r in rows],
        [12, 20, 14, 10, 16, 16, 14],
    )

    found = [
        [reason, x.vendors[x.vendor[i]], x.item[i], float(x.value[i]), CHECKS[reason]]
        for reason, pos in exceptions(x).items()
        for i in pos[np.argsort(-x.value[pos], kind="stable")]
    ]
    _sheet(
        book,
        "Look at these",
        "Order, goods and invoice do not agree. Uses the whole file, not only this date.",
        ["Reason", "Vendor", "Order item", "Value", "What it means"],
        found,
        [34, 10, 20, 14, 70],
    )
    for ws in book:
        for col in ws.iter_cols(min_row=3, max_row=3):
            if col[0].value == "Value":
                for c in ws[col[0].column_letter][3:]:
                    c.number_format = "#,##0"
    for c in book["Deliveries to chase"]["F"][3:]:
        c.number_format = "0%"
    book.save(path)
