"""seed

Revision ID: 36af19e071cc
Revises: 2805df2411fb
Create Date: 2026-12-02 17:09:41.342179

"""

import csv
from collections.abc import Sequence
from pathlib import Path

import sqlalchemy as sa
from alembic import op

from scraper.core.db.models import Province

# revision identifiers, used by Alembic.
revision: str = "36af19e071cc"
down_revision: str | Sequence[str] | None = "2805df2411fb"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


CSV_PATH = Path(__file__).parent.parent / "data" / f"dam-seed-{revision}.csv"

province_enum = sa.Enum(
    "WESTERN_CAPE",
    "EASTERN_CAPE",
    "NORTHERN_CAPE",
    "FREE_STATE",
    "KWAZULU_NATAL",
    "NORTH_WEST",
    "GAUTENG",
    "MPUMALANGA",
    "LIMPOPO",
    name="province",
    create_type=False,  # type already created by the initial migration
)

dam = sa.table(
    "dam",
    sa.column("name", sa.Unicode(100)),
    sa.column("province", province_enum),
    sa.column("river", sa.Unicode(255)),
    sa.column("latitude", sa.Numeric(9, 6, asdecimal=False)),
    sa.column("longitude", sa.Numeric(9, 6, asdecimal=False)),
    sa.column("fsc", sa.Numeric(5, 1, asdecimal=False)),
)


def _rows():
    with CSV_PATH.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for r in reader:
            yield {
                "name": r["name"].strip(),
                # DB enum stores member names (WESTERN_CAPE), not display values (Western Cape)
                "province": Province(r["province"].strip()).name,
                "river": r["river"].strip() or None,
                "latitude": float(r["latitude"]),
                "longitude": float(r["longitude"]),
                "fsc": float(r["fsc"]) if r["fsc"].strip() else None,
            }


def upgrade():
    op.bulk_insert(dam, list(_rows()))


def downgrade():
    names = [r["name"] for r in _rows()]
    op.execute(dam.delete().where(dam.c.name.in_(names)))
