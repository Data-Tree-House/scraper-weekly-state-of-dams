import re
from collections.abc import Generator
from datetime import date

import requests
from bs4 import BeautifulSoup, Tag
from loguru import logger

from scraper.constants import c

from ._cleaning import string_to_number
from ._session import retry_session
from ._types import DamReport
from .db import crud, m
from .db.client import get_engine

REPORT_DATE_PATTERN = re.compile(r".*?\b(?P<report_date>\d{1,2}\s\w+\s\d{4})\b", re.IGNORECASE | re.DOTALL)

DAM_MAPPING = {
    "Berg River": "Berg River Dam",
    "Steenbras Lower": "Steenbras-Lower Dam",
    "Steenbras Upper": "Steenbras-Upper Dam",
    "Theewaterskloof": "Theewaterskloof Dam",
    "Voëlvlei": "Voelvlei Dam",
    "Wemmershoek": "Wemmershoek Dam",
}


def _get_soup(
    session: requests.Session,
) -> BeautifulSoup | None:
    response = session.get(c.cpt_web_url, timeout=30)
    if not response.ok:
        return None

    return BeautifulSoup(
        response.text,
        "html.parser",
    )


def _get_daily_levels_parent_div(
    soup: BeautifulSoup,
) -> Tag | None:
    if (daily_levels_header := soup.find("h2", string=re.compile(r".*Daily levels.*", re.IGNORECASE))) is None:
        logger.error("Could not find daily levels header")
        return None

    if not (daily_levels_parent_div := daily_levels_header.parent):
        logger.error("No parent in daily levels header")
        return None
    return daily_levels_parent_div


def _report_date(
    soup: BeautifulSoup,
) -> date | None:
    if not (daily_levels_parent_div := _get_daily_levels_parent_div(soup)):
        return

    if not (report_match_string := daily_levels_parent_div.find(string=REPORT_DATE_PATTERN)):
        logger.error("Could not find report date within a tag")
        return None

    if not (match := REPORT_DATE_PATTERN.match(report_match_string)):
        return None

    report_date_string = match["report_date"]
    logger.info(f"Identified report date as {report_date_string}")

    try:
        return date.strptime(report_date_string.strip(), "%d %B %Y")
    except ValueError:
        logger.error(f"Could not parse report date: {report_date_string}")
        return None


def _report_row(
    soup: BeautifulSoup,
) -> Generator[dict]:
    if not (daily_levels_parent_div := _get_daily_levels_parent_div(soup)):
        return

    if (table := daily_levels_parent_div.find("table")) is None:
        logger.warning("Could not find table")
        return None

    for tr in table.find_all("tr"):
        if not (td := tr.find_all("td")):
            continue

        if len(td) < 3:
            continue

        _dam, _, _level = td

        dam = _dam.text.strip()
        level = _level.text.strip()

        if not (db_dam_name := DAM_MAPPING.get(dam)):
            continue

        level_float, _ = string_to_number(level)

        if level_float is None:
            logger.error(f"Cannot extract dam percentage for {db_dam_name}")
            continue

        yield {
            "dam": db_dam_name,
            "level": level_float,
        }


def dam_reports(
    session: requests.Session,
) -> Generator[DamReport]:
    if (soup := _get_soup(session)) is None:
        logger.error("Could not fetch dam data for dams in Cape Town")
        return None  # stop generator

    if (report_date := _report_date(soup)) is None:
        logger.error("Could not determine report date for dams in Cape Town")
        return None  # stop generator

    for report_row in _report_row(soup):
        yield DamReport(
            dam=report_row["dam"],
            river=None,
            fsc=None,
            level=report_row["level"],
            is_outdated=False,
            reported_on=report_date,
        )


def scrape_cpt_dam_data():
    engine = get_engine()
    logger.debug("Starting scrape of dams in Cape Town")

    with retry_session() as session:
        for dam_report in dam_reports(session):
            if (
                dam_id := crud.upsert_dam(
                    engine=engine,
                    dam_report=dam_report,
                    province=m.Province.WESTERN_CAPE,
                )
            ) is None:
                continue
            crud.upsert_report(
                engine=engine,
                dam_id=dam_id,
                dam_report=dam_report,
            )
