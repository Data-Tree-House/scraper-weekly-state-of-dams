from scraper.core._types import DamReport
from scraper.core.db import m


def upsert_dam(
    dam_report: DamReport,
) -> int:
    m.Dam
    return 1


def upsert_report(
    dam_id: int,
    dam_report: DamReport,
) -> int:
    # checks if a report for this dam already exists
    return 0
