import re
from collections.abc import Generator
from contextlib import suppress
from datetime import date

import requests
from bs4 import BeautifulSoup
from loguru import logger

from scraper.constants import c

from ._session import retry_session
from ._types import DamReport
from .db import crud, m

REPORT_DATE_PATTERN = re.compile(
    r"State of Dams on\s*(?P<year>\d{4}).{1}(?P<month>\d{1,2}).{1}(?P<day>\d{1,2})",
    re.IGNORECASE,
)

NUMBER_PATTERN = re.compile(
    r"(?:(?P<stale>#)\s*)?(?P<number>[+-]?\d+\s*(?:\.\s*\d+)?$)",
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


def _report_date(
    soup: BeautifulSoup,
) -> date | None:
    logger.debug("Fetching report Date")

    if (header_data := soup.find("table", attrs={"id": "ContentPlaceHolder1_twh"})) is None:
        return None

    if report_match := REPORT_DATE_PATTERN.search(header_data.text.strip()):
        return date(
            year=int(report_match.group("year")),
            month=int(report_match.group("month")),
            day=int(report_match.group("day")),
        )
    return None


def table_to_dicts(table) -> list[dict]:
    headers = [th.get_text(strip=True) for th in table.find_all("th")]

    rows_as_dicts = []
    for tr in table.find_all("tr"):
        cells = [td.get_text(strip=True) for td in tr.find_all("td")]
        if len(cells) == len(headers):  # Skips the header row if it only contains <th> tags
            rows_as_dicts.append(dict(zip(headers, cells, strict=True)))
    return rows_as_dicts


def _report_row(
    soup: BeautifulSoup,
) -> Generator[dict | None]:
    if (table := soup.find("table", attrs={"id": "ContentPlaceHolder1_tw"})) is None:
        return None
    yield from table_to_dicts(table)


def _number_from_row(row: dict[str, str], key: str) -> tuple[float | None, bool]:
    value = None

    if not (_value := row.get(key)):
        return None, False

    if not (match := NUMBER_PATTERN.match(_value.strip())):
        return None, False

    with suppress(Exception):
        value = float(re.sub(r"\s+", "", match["number"]))

    return value, bool(match["stale"])


def dam_reports(
    session: requests.Session,
    province: m.Province,
) -> Generator[DamReport | None]:
    if (soup := _get_soup(session, province)) is None:
        logger.error(f"Could not fetch dam data for dams in {province}")
        return None

    if (report_date := _report_date(soup)) is None:
        logger.error(f"Could not determine report date for dams in {province}")
        return None

    for report_row in _report_row(soup):
        if report_row is None:
            continue

        if (dam_name := report_row.get("Dam")) is None:
            logger.error(f"Missing dam name in report row: {report_row}")
            continue

        level, is_stale = _number_from_row(report_row, "This Week")
        if level is None:
            logger.error(f"Missing level in report row: {report_row}")
            continue

        fsc, _ = _number_from_row(report_row, "FSC")

        yield DamReport(
            dam=dam_name.strip(),
            river=report_row.get("River"),
            fsc=fsc,
            level=level,
            is_stale=is_stale,
            reported_at=report_date,
        )


def scrape_dam_data():
    for province in m.region_mapping:
        logger.debug(f"Starting scrape of dams in {province}")

        with retry_session() as session:
            for dam_report in dam_reports(session, province):
                if dam_report is None:
                    logger.warning("Skipping updates")

                dam_id: int = crud.upsert_dam(dam_report)
                crud.upsert_report(
                    dam_id=dam_id,
                    dam_report=dam_report,
                )
