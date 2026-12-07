import json
from collections.abc import Iterable
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from loguru import logger
from sqlalchemy import select

from scraper.constants import REPO_DIR
from scraper.core.db import m
from scraper.core.db.client import get_engine, get_session_maker

DEFAULT_JSON_PATH = REPO_DIR / "dam-dash.reports.json"


def _parse_mongo_date(record: dict[str, Any], key: str) -> datetime | None:
    raw = record.get(key)
    if not isinstance(raw, dict) or (iso := raw.get("$date")) is None:
        return None
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None


def _dam_attrs(record: dict[str, Any]) -> dict[str, Any] | None:
    """Extract Dam fields from a legacy record. Returns None if unusable."""
    if not (name := (record.get("dam") or "").strip()):
        return None

    try:
        province = m.Province(record.get("province"))
    except ValueError:
        logger.warning(f"Unknown province {record.get('province')!r} for dam {name}")
        return None

    lat_long = record.get("lat_long")
    latitude, longitude = (None, None)
    if (
        isinstance(lat_long, list)
        and len(lat_long) == 2
        and isinstance(lat_long[0], (int, float))
        and isinstance(lat_long[1], (int, float))
    ):
        latitude, longitude = float(lat_long[0]), float(lat_long[1])

    capacity = record.get("full_storage_capacity")
    fsc = round(capacity / 1_000_000, 1) if isinstance(capacity, (int, float)) else None

    return {
        "name": name,
        "province": province,
        "river": (record.get("river") or "").strip() or None,
        "latitude": latitude,
        "longitude": longitude,
        "fsc": fsc,
    }


def _report_attrs(record: dict[str, Any]) -> dict[str, Any] | None:
    """Extract Report fields from a legacy record. Returns None if unusable."""
    if (reported := _parse_mongo_date(record, "report_date")) is None:
        return None

    if (level := record.get("this_week")) is None:
        return None

    return {
        "dam_name": (record.get("dam") or "").strip(),
        "reported_on": reported.date(),
        "level": float(level),
        "created_at": _parse_mongo_date(record, "scrape_datetime"),
        "is_outdated": False,
    }


def _unique_dams(records: Iterable[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Dedupe dams by name, backfilling missing attributes from later records."""
    dams: dict[str, dict[str, Any]] = {}
    for record in records:
        if (attrs := _dam_attrs(record)) is None:
            continue
        if (existing := dams.get(attrs["name"])) is None:
            dams[attrs["name"]] = attrs
            continue
        for key in ("river", "latitude", "longitude", "fsc"):
            if existing[key] is None and attrs[key] is not None:
                existing[key] = attrs[key]
    return dams


def _unique_reports(records: Iterable[dict[str, Any]]) -> dict[tuple[str, date], dict[str, Any]]:
    """Dedupe reports by (dam, report date), keeping the most recently scraped record."""
    epoch = datetime.min.replace(tzinfo=UTC)
    reports: dict[tuple[str, date], dict[str, Any]] = {}
    for record in records:
        if (attrs := _report_attrs(record)) is None:
            continue
        key = (attrs["dam_name"], attrs["reported_on"])
        existing = reports.get(key)
        if existing is None or (attrs["created_at"] or epoch) > (existing["created_at"] or epoch):
            reports[key] = attrs
    return reports


def migrate_legacy_reports(
    json_path: Path = DEFAULT_JSON_PATH,
    batch_size: int = 1000,
    dry_run: bool = False,
) -> None:
    """Migrate the MongoDB-style dam-dash JSON export into the relational schema."""
    logger.info(f"Reading legacy data from {json_path}")
    records: list[dict[str, Any]] = json.loads(json_path.read_text(encoding="utf-8"))
    logger.info(f"Loaded {len(records)} legacy records")

    dams = _unique_dams(records)
    reports = _unique_reports(records)
    skipped = len(records) - len(reports)
    if skipped:
        logger.warning(f"Skipped {skipped} records missing a report date or level")
    logger.info(f"Found {len(dams)} unique dams and {len(reports)} unique reports")

    if dry_run:
        logger.info("Dry run: not writing to the database")
        return

    sessionmaker = get_session_maker(get_engine())
    with sessionmaker() as session:
        existing_names = set(session.scalars(select(m.Dam.name)).all())
        new_dams = [m.Dam(**attrs) for name, attrs in dams.items() if name not in existing_names]
        session.add_all(new_dams)
        session.flush()
        logger.success(f"Inserted {len(new_dams)} new dams ({len(existing_names)} already existed)")

        dam_ids = {name: dam_id for name, dam_id in session.execute(select(m.Dam.name, m.Dam.id)).all()}

        existing_reports = set(
            session.execute(select(m.Report.dam_id, m.Report.reported_on)).all(),
        )

        inserted = 0
        batch: list[m.Report] = []
        for (dam_name, reported_on), attrs in reports.items():
            if (dam_id := dam_ids.get(dam_name)) is None:
                logger.warning(f"No dam found for report of {dam_name!r} ({reported_on})")
                continue
            if (dam_id, reported_on) in existing_reports:
                continue
            batch.append(
                m.Report(
                    dam_id=dam_id,
                    reported_on=attrs["reported_on"],
                    level=attrs["level"],
                    created_at=attrs["created_at"],
                    is_outdated=attrs["is_outdated"],
                ),
            )
            if len(batch) >= batch_size:
                session.add_all(batch)
                session.flush()
                inserted += len(batch)
                batch.clear()

        if batch:
            session.add_all(batch)
            session.flush()
            inserted += len(batch)

        session.commit()
        logger.success(f"Inserted {inserted} new reports ({len(reports) - inserted} already existed or were skipped)")
