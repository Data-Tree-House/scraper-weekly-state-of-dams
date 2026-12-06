import re
from collections.abc import Generator
from datetime import date

import requests
from bs4 import BeautifulSoup
from loguru import logger

from scraper.constants import c

from ._cleaning import number_from_row, table_to_dicts
from ._session import retry_session
from ._types import DamReport
from .db import crud, m
from .db.client import get_engine

REPORT_DATE_PATTERN = re.compile(
    r"State of Dams on\s*(?P<year>\d{4}).{1}(?P<month>\d{1,2}).{1}(?P<day>\d{1,2})",
    re.IGNORECASE,
)


def _url_from_province(province: m.Province) -> str:
    region_code = m.region_mapping[province]
    return f"{c.web_url}?region={region_code}"


def _get_soup(
    session: requests.Session,
    province: m.Province,
) -> BeautifulSoup | None:
    url = _url_from_province(province)

    response = session.get(url, timeout=30)
    if not response.ok:
        return None

    return BeautifulSoup(
        response.text,
        "html.parser",
    )


def find_soup(
    soup: BeautifulSoup,
    name: str,
    candidates: list[dict],
):
    element = None
    for attr_dict in candidates:
        element = soup.find(name, attrs=attr_dict)
        if element:
            break
    return element


def _report_date(
    soup: BeautifulSoup,
) -> date | None:
    logger.debug("Fetching report Date")

    if (
        header_data := find_soup(
            soup,
            "table",
            [
                {"id": "ctl00_ContentPlaceHolder1_twh"},
                {"id": "ContentPlaceHolder1_twh"},
            ],
        )
    ) is None:
        return None

    if report_match := REPORT_DATE_PATTERN.search(header_data.text.strip()):
        return date(
            year=int(report_match.group("year")),
            month=int(report_match.group("month")),
            day=int(report_match.group("day")),
        )
    return None


def _report_row(
    soup: BeautifulSoup,
) -> Generator[dict]:
    if (
        table := find_soup(
            soup,
            "table",
            [
                {"id": "ctl00_ContentPlaceHolder1_tw"},
                {"id": "ContentPlaceHolder1_tw"},
            ],
        )
    ) is None:
        logger.warning("Could not find table")
        return None
    yield from table_to_dicts(table)


def dam_reports(
    session: requests.Session,
    province: m.Province,
) -> Generator[DamReport]:
    if (soup := _get_soup(session, province)) is None:
        logger.error(f"Could not fetch dam data for dams in {province}")
        return None  # stop generator

    if (report_date := _report_date(soup)) is None:
        logger.error(f"Could not determine report date for dams in {province}")
        return None  # stop generator

    for report_row in _report_row(soup):
        if (dam_name := report_row.get("Dam")) is None:
            logger.error(f"Missing dam name in report row: {report_row}")
            continue

        level, is_outdated = number_from_row(report_row, "This Week")
        if level is None:
            logger.error(f"Missing level in report row: {report_row}")
            continue

        fsc, _ = number_from_row(report_row, "FSC")

        yield DamReport(
            dam=dam_name.strip(),
            river=report_row.get("River"),
            fsc=fsc,
            level=level,
            is_outdated=is_outdated,
            reported_on=report_date,
        )


def scrape_dam_data():
    engine = get_engine()

    for province in m.region_mapping:
        logger.debug(f"Starting scrape of dams in {province}")

        with retry_session() as session:
            for dam_report in dam_reports(session, province):
                if (
                    dam_id := crud.upsert_dam(
                        engine=engine,
                        dam_report=dam_report,
                        province=province,
                    )
                ) is None:
                    continue
                crud.upsert_report(
                    engine=engine,
                    dam_id=dam_id,
                    dam_report=dam_report,
                )
