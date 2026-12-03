from datetime import date
from pathlib import Path

import pytest
import requests
from bs4 import BeautifulSoup

from scraper.core._scraper import _number_from_row, _report_date, _report_row, dam_reports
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
    rows = list(_report_row(complete_report))

    row = rows[0]
    assert row is not None
    assert "Dam" in row
    assert "River" in row
    assert "FSC" in row
    assert "This Week" in row


def test_dam_reports_integration():
    session = requests.Session()
    list(dam_reports(session, m.Province.WESTERN_CAPE))


@pytest.mark.parametrize(
    ("input_data", "expected_value", "expected_is_stale"),
    [
        pytest.param(
            {"This Week": "110.3"},
            110.3,
            False,
            id="Number",
        ),
        pytest.param(
            {"This Week": "-110.3"},
            -110.3,
            False,
            id="Negative",
        ),
        pytest.param(
            {"This Week": " 110.3 "},
            110.3,
            False,
            id="Spaces",
        ),
        pytest.param(
            {"This Week": "110 . 3"},
            110.3,
            False,
            id="Weird spaces",
        ),
        pytest.param(
            {"This Week": "110"},
            110,
            False,
            id="No decimals",
        ),
        pytest.param(
            {"This Week": "0000"},
            0,
            False,
            id="Nothing",
        ),
        pytest.param(
            {"This Week": ""},
            None,
            False,
            id="Empty",
        ),
        pytest.param(
            {"This Week": "    "},
            None,
            False,
            id="Spaces",
        ),
        pytest.param(
            {"This Week": "# 110.3"},
            110.3,
            True,
            id="Number with stale hash",
        ),
    ],
)
def test_number_from_row(
    input_data: dict,
    expected_value: float | None,
    expected_is_stale: bool,
):
    value, is_stale = _number_from_row(input_data, "This Week")

    assert value == expected_value
    assert is_stale == expected_is_stale
