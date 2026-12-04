from loguru import logger
from sqlalchemy import Engine, select

from scraper.core._types import DamReport
from scraper.core.db import m
from scraper.core.db.client import get_session_maker


def upsert_dam(
    engine: Engine,
    dam_report: DamReport,
    province: m.Province,
) -> int | None:
    sessionmaker = get_session_maker(engine)
    try:
        with sessionmaker() as session:
            existing_dam_stmt = select(m.Dam).where(m.Dam.name == dam_report.dam)
            if (existing_dam := session.scalars(existing_dam_stmt).one_or_none()) is not None:
                return existing_dam.id

            new_dam = m.Dam(
                name=dam_report.dam,
                river=dam_report.river,
                province=province,
                latitude=None,
                longitude=None,
                fsc=dam_report.fsc,
            )
            session.add(new_dam)
            session.commit()
            session.refresh(new_dam)
            logger.success(f"Created new dam: {new_dam.name} ({new_dam.id})")
        return new_dam.id
    except Exception as e:
        logger.exception(f"Could not insert dam {dam_report.dam} due to {e}")
        return None


def upsert_report(
    engine: Engine,
    dam_id: int,
    dam_report: DamReport,
) -> int | None:
    sessionmaker = get_session_maker(engine)
    try:
        with sessionmaker() as session:
            if (dam := session.get(m.Dam, dam_id)) is None:
                logger.warning(f"No dam exists for {dam_id=}")
                return

            existing_report_stmt = select(m.Report).where(
                m.Report.reported_on == dam_report.reported_on,
                m.Report.dam_id == dam.id,
            )
            if (existing_report := session.scalars(existing_report_stmt).one_or_none()) is not None:
                logger.warning(f"Report already exists for {dam.name} ({dam_report.reported_on})")
                return existing_report.id

            new_report = m.Report(
                dam=dam,
                reported_on=dam_report.reported_on,
                is_outdated=dam_report.is_outdated,
                level=dam_report.level,
            )
            session.add(new_report)
            session.commit()
            session.refresh(new_report)

            logger.success(f"Saved report for {dam.name} ({new_report.id})")
            return new_report.id
    except Exception as e:
        logger.exception(f"Could not insert report for {dam_report.dam} due to {e}")
        return None
