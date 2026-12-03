from datetime import date
from pathlib import Path

import pytest
import requests
from bs4 import BeautifulSoup

from scraper.core._scraper import _report_date, _report_row, dam_reports
from scraper.core.db import m


def _load_soup(name: str):
    return BeautifulSoup(
        (Path(__file__).parent / "reports" / name).read_text(),
        "html.parser",
    )


@pytest.fixture
def complete_report() -> BeautifulSoup:
    return _load_soup("complete.html")


@pytest.fixture
def missing_report_date() -> BeautifulSoup:
    return _load_soup("missing_report_date.html")


def test_report_date(complete_report):
    assert _report_date(complete_report) == date(2026, 11, 30)


def test_missing_report_date(missing_report_date):
    assert _report_date(missing_report_date) is None


def test_report_row(complete_report):
    list(_report_row(complete_report))


def test_dam_reports_integration():
    session = requests.Session()
    list(dam_reports(session, m.Province.WESTERN_CAPE))
