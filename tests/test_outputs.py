import csv
import json
from pathlib import Path

import pytest
from openpyxl import load_workbook

from ledger import reports, site
from ledger.__main__ import main
from ledger.study import one_setting

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope="session")
def saved():
    return json.loads((ROOT / "reports/results.json").read_text(encoding="utf8"))


def test_published_result_can_be_repeated(real, cfg, saved):
    again = one_setting(real, cfg, 30, 30)
    for key in ("right", "stuck_found", "money_found"):
        assert again[key] == pytest.approx(saved["main"][key], abs=0.002)
    assert again["fewer_false_alarms"] == pytest.approx(saved["main"]["fewer_false_alarms"], abs=0.005)


def test_weeks_add_up_to_the_headline(saved):
    m = saved["main"]
    age, clock = (sum(w[k] for w in m["by_week"]) for k in ("false_age", "false_clock"))
    assert 1 - clock / age == pytest.approx(m["fewer_false_alarms"], abs=1e-4)


def test_chase_command_writes_a_list(tmp_path):
    out = tmp_path / "list.csv"
    assert main(["--config", str(ROOT / "config.yml"), "chase", "2018-10-01", "--out", str(out)]) == 0
    rows = list(csv.DictReader(out.open(encoding="utf8")))
    assert len(rows) > 1000 and all(int(r["days_waiting"]) >= 0 for r in rows)


def test_missing_file_is_a_clear_failure(tmp_path):
    assert main(["--config", str(tmp_path / "none.yml"), "status", "2018-10-01"]) == 1


def test_workbook_agrees_with_the_list(real, cfg, tmp_path):
    path = tmp_path / "pack.xlsx"
    reports.month_end_pack(real, cfg, "2018-09-03", path)
    book = load_workbook(path)
    rows = reports.chase_rows(real, cfg, "2018-09-03")
    assert book["Deliveries to chase"].max_row == len(rows) + 3
    assert book["Vendors to email"].max_row == len({r["vendor"] for r in rows}) + 3
    assert book["Where things stand"]["B10"].value == "=SUM(B4:B9)"


def test_page_is_complete(real, cfg, saved, tmp_path):
    data = site.page_data(real, cfg, saved)
    assert len(data["desk"]) == 8 and sum(d["stuck"] for d in data["desk"]) == 4
    assert data["street"][35]["waiting"] == [10339, 14748, 27407]
    out = tmp_path / "index.html"
    site.build(data, out)
    page = out.read_text(encoding="utf8")
    assert "/*DATA*/" not in page and "src=" not in page
