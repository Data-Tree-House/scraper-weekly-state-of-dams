import re
from contextlib import suppress

from bs4 import BeautifulSoup

NUMBER_PATTERN = re.compile(
    r"(?:(?P<stale>#)\s*)?(?P<number>[+-]?\d+\s*(?:\.\s*\d+)?$)",
)


def string_to_number(number: str) -> tuple[float | None, bool]:
    value = None

    if not (match := NUMBER_PATTERN.match(number.strip())):
        return None, False

    with suppress(Exception):
        value = float(re.sub(r"\s+", "", match["number"]))

    return value, bool(match["stale"])


def number_from_row(row: dict[str, str], key: str) -> tuple[float | None, bool]:
    if not (_value := row.get(key)):
        return None, False
    return string_to_number(_value)


def table_to_dicts(table) -> list[dict]:
    headers = [th.get_text(strip=True) for th in table.find_all("th")]

    rows_as_dicts = []
    for tr in table.find_all("tr"):
        cells = [td.get_text(strip=True) for td in tr.find_all("td")]
        if len(cells) == len(headers):  # Skips the header row if it only contains <th> tags
            rows_as_dicts.append(dict(zip(headers, cells, strict=True)))
    return rows_as_dicts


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
