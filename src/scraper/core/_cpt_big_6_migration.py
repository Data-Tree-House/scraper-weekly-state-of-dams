import csv
from collections import defaultdict
from datetime import date

from scraper.constants import c

from ._types import DamReport
from .db import crud, m
from .db.client import get_engine


def load_big_6_migration_data() -> dict[date, list[DamReport]]:
    # ref: https://odp-cctegis.opendata.arcgis.com/maps/cd9c6624187c4f81bdd14a984a783fd0

    migration_data: dict[date, list[DamReport]] = defaultdict(list)

    data_path = c.repo_dir / "data" / "Dam_Levels_from_2000.csv"
    with data_path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for r in reader:
            r["DATE"] = r["DATE"].replace("Sept", "Sep")
            report_date = date.strptime(r["DATE"], "%d-%b-%y")

            if _wemmer_current := r["WEMMERSHOEK_Current_"]:
                migration_data[report_date].append(
                    DamReport(
                        dam="Wemmershoek Dam",
                        level=float(_wemmer_current),
                        river=None,
                        fsc=None,
                        is_outdated=False,
                        reported_on=report_date,
                    )
                )

            if _steen_lower_current := r["STEENBRAS_LOWER_Current__"]:
                migration_data[report_date].append(
                    DamReport(
                        dam="Steenbras-Lower Dam",
                        level=float(_steen_lower_current),
                        river=None,
                        fsc=None,
                        is_outdated=False,
                        reported_on=report_date,
                    )
                )

            if _steen_upper_current := r["STEENBRAS_UPPER_Current__"]:
                migration_data[report_date].append(
                    DamReport(
                        dam="Steenbras-Upper Dam",
                        level=float(_steen_upper_current),
                        river=None,
                        fsc=None,
                        is_outdated=False,
                        reported_on=report_date,
                    )
                )

            if _voel_current := r["VOËLVLEI__Current__"]:
                migration_data[report_date].append(
                    DamReport(
                        dam="Voelvlei Dam",
                        level=float(_voel_current),
                        river=None,
                        fsc=None,
                        is_outdated=False,
                        reported_on=report_date,
                    )
                )

            # HELY_HUTCHINSON?
            # WOODHEAD?
            # VICTORIA?
            # ALEXANDRA?
            # DE_VILLIERS?
            # KLEINPLAATS
            # LEWIS_GAY

            if _three_current := r["THEEWATERSKLOOF_Current"]:
                migration_data[report_date].append(
                    DamReport(
                        dam="Theewaterskloof Dam",
                        level=float(_three_current),
                        river=None,
                        fsc=None,
                        is_outdated=False,
                        reported_on=report_date,
                    )
                )

            if _berg_current := r["BERG_RIVER_Current__"]:
                migration_data[report_date].append(
                    DamReport(
                        dam="Berg River Dam",
                        level=float(_berg_current),
                        river=None,
                        fsc=None,
                        is_outdated=False,
                        reported_on=report_date,
                    )
                )

    return migration_data


def seed_big_6():
    engine = get_engine()

    for dam_reports in load_big_6_migration_data().values():
        for dam_report in dam_reports:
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
