from datetime import date

from dirty_equals import IsPositiveInt

from scraper.core._types import DamReport
from scraper.core.db import crud, m
from scraper.core.db.client import get_session_maker


class TestUpsertDam:
    def test_dam_upsert(self, mock_engine):
        dam_report = DamReport(
            dam="Wolpie Dam",
            river="Chocolate River",
            fsc=12.3,
            level=122,
            is_outdated=False,
            reported_on=date(2026, 12, 4),
        )

        first_dam_id = crud.upsert_dam(
            engine=mock_engine,
            dam_report=dam_report,
            province=m.Province.WESTERN_CAPE,
        )

        sessionmaker = get_session_maker(mock_engine)
        with sessionmaker() as session:
            dam = session.get(m.Dam, first_dam_id)

            assert dam
            assert dam.name == "Wolpie Dam"
            assert dam.river == "Chocolate River"
            assert dam.fsc == 12.3
            assert dam.latitude is None
            assert dam.longitude is None
            assert dam.id == IsPositiveInt()

        second_dam_id = crud.upsert_dam(
            engine=mock_engine,
            dam_report=dam_report,
            province=m.Province.WESTERN_CAPE,
        )
        assert first_dam_id == second_dam_id


class TestUpsertReport:
    def test_report_upsert(self, mock_engine):
        dam_report = DamReport(
            dam="Wolpie Dam",
            river="Chocolate River",
            fsc=12.3,
            level=122,
            is_outdated=True,
            reported_on=date(2026, 12, 4),
        )

        dam_id = crud.upsert_dam(
            engine=mock_engine,
            dam_report=dam_report,
            province=m.Province.WESTERN_CAPE,
        )
        assert dam_id

        first_report_id = crud.upsert_report(
            engine=mock_engine,
            dam_id=dam_id,
            dam_report=dam_report,
        )
        assert first_report_id

        sessionmaker = get_session_maker(mock_engine)
        with sessionmaker() as session:
            report = session.get(m.Report, first_report_id)

            assert report
            assert report.dam.id == dam_id
            assert report.dam_id == dam_id
            assert report.level == 122
            assert report.is_outdated
            assert report.reported_on == dam_report.reported_on

        second_report_id = crud.upsert_report(
            engine=mock_engine,
            dam_id=dam_id,
            dam_report=dam_report,
        )
        assert second_report_id == first_report_id
