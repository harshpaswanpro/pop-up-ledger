"""Turn the published event log (XES, gzipped) into one row per purchase order item."""

import gzip
import html
import re
from pathlib import Path

FIELD = re.compile(r'key="([^"]+)" value="([^"]*)"')
EVENT = re.compile(r"<event>(.*?)</event>", re.S)
COLUMNS = [
    "item",
    "vendor",
    "area",
    "value",
    "ordered",
    "goods",
    "invoice",
    "dropped",
    "paid",
    "goods_n",
    "goods_cancelled",
    "invoice_n",
    "invoice_cancelled",
    "paid_n",
    "price_changed",
]
FIRST = {
    "Create Purchase Order Item": "ordered",
    "Record Goods Receipt": "goods",
    "Record Invoice Receipt": "invoice",
    "Clear Invoice": "paid",
    "Delete Purchase Order Item": "dropped",
    "Cancel Goods Receipt": "dropped",
}
COUNT = {
    "Record Goods Receipt": "goods_n",
    "Cancel Goods Receipt": "goods_cancelled",
    "Record Invoice Receipt": "invoice_n",
    "Cancel Invoice Receipt": "invoice_cancelled",
    "Clear Invoice": "paid_n",
}


def traces(path: Path):
    """Read the file in pieces, so 729 MB never sits in memory at once."""
    rest = ""
    with gzip.open(path, "rt", encoding="utf8") as f:
        while block := f.read(1 << 24):
            *whole, rest = (rest + block).split("</trace>")
            yield from whole


def row(trace: str) -> dict | None:
    """One order item, or None when it needs no three-way match (services, limits, consignment)."""
    start = trace.find("<trace>")
    first = trace.find("<event>")
    if start < 0 or first < 0:
        return None
    head = {k: html.unescape(v) for k, v in FIELD.findall(trace[start:first])}
    if not head["Item Category"].startswith("3-way"):
        return None
    out = dict.fromkeys(COLUMNS, "")
    out.update(item=head["concept:name"], vendor=head["Vendor"].removeprefix("vendorID_"), area=head.get("Spend area text", ""))
    out.update(dict.fromkeys(COUNT.values(), 0))
    for text in EVENT.findall(trace):
        e = dict(FIELD.findall(text))
        name, when = e["concept:name"], e["time:timestamp"][:16]
        if name == "Record Service Entry Sheet":
            return None
        if name in COUNT:
            out[COUNT[name]] += 1
        if name in FIRST and (not out[FIRST[name]] or when < out[FIRST[name]]):
            out[FIRST[name]] = when
        if name == "Create Purchase Order Item":
            out["value"] = round(float(e["Cumulative net worth (EUR)"]))
        if name == "Change Price":
            out["price_changed"] = max(out["price_changed"], when)
    keep = "2018-01-01" <= out["ordered"] < "2019-02-01"
    return out if keep else None


def extract(source: Path, target: Path) -> int:
    rows = [r for t in traces(source) if (r := row(t))]
    rows.sort(key=lambda r: (r["ordered"], r["item"]))
    with gzip.GzipFile(target, "wb", mtime=0) as raw:
        lines = [",".join(COLUMNS)] + [",".join(str(r[c]).replace(",", ";") for c in COLUMNS) for r in rows]
        raw.write(("\n".join(lines) + "\n").encode())
    return len(rows)
