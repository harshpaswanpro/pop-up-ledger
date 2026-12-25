import gzip

from ledger.extract import extract, row

HEAD = '<trace><string key="concept:name" value="45_00010"/><string key="Vendor" value="vendorID_0007"/><string key="Item Category" value="{}"/><string key="Spend area text" value="A &amp; B, C"/>'


def event(name, day, worth="50.0"):
    return f'<event><string key="concept:name" value="{name}"/><float key="Cumulative net worth (EUR)" value="{worth}"/><date key="time:timestamp" value="{day}T10:00:00.000+0000"/></event>'


def trace(*events, category="3-way match, invoice before GR"):
    return HEAD.format(category) + "".join(events)


def test_reads_first_dates_and_counts():
    r = row(
        trace(
            event("Create Purchase Order Item", "2018-02-01"),
            event("Record Goods Receipt", "2018-02-09"),
            event("Record Goods Receipt", "2018-02-05"),
            event("Cancel Invoice Receipt", "2018-02-07"),
        )
    )
    assert (r["vendor"], r["value"], r["goods"][:10], r["goods_n"], r["invoice_cancelled"], r["invoice"]) == ("0007", 50, "2018-02-05", 2, 1, "")


def test_skips_services_consignment_and_impossible_years():
    order = event("Create Purchase Order Item", "2018-02-01")
    assert row(trace(order, category="Consignment")) is None
    assert row(trace(order, event("Record Service Entry Sheet", "2018-02-02"))) is None
    assert row(trace(event("Create Purchase Order Item", "1948-01-26"))) is None


def test_file_is_the_same_every_time(tmp_path):
    source = tmp_path / "log.xes.gz"
    with gzip.open(source, "wt", encoding="utf8") as f:
        f.write("<log>" + trace(event("Create Purchase Order Item", "2018-02-01")) + "</trace></log>")
    out = [tmp_path / "a.gz", tmp_path / "b.gz"]
    assert [extract(source, o) for o in out] == [1, 1]
    text = [gzip.open(o, "rt", encoding="utf8").read() for o in out]
    assert text[0] == text[1] and "A & B; C" in text[0]
