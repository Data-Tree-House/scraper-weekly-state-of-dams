from datetime import date
from pathlib import Path

import pytest
import requests
from bs4 import BeautifulSoup
from dirty_equals import IsDate, IsPositive, IsPositiveFloat, IsStr

from scraper.core._cpt_scraper import _report_date, _report_row, dam_reports


def _load_soup(name: str):
    return BeautifulSoup(
        (Path(__file__).parent / "reports" / name).read_text(),
        "html.parser",
    )


@pytest.fixture
def complete_report() -> BeautifulSoup:
    return _load_soup("cpt_report.html")


def test_report_date(complete_report):
    assert _report_date(complete_report) == date(2026, 12, 15)


def test_report_row(complete_report):
    rows = list(_report_row(complete_report))

    assert len(rows) == 6

    for row in rows:
        assert "dam" in row
        assert "level" in row
        assert row["level"] == IsPositiveFloat()


def test_dam_reports_integration():
    session = requests.Session()

    dams = list(dam_reports(session))

    assert dams
    one_dam = dams[0]
    assert one_dam.dam == IsStr()
    assert one_dam.level == IsPositive()
    assert one_dam.reported_on == IsDate()
