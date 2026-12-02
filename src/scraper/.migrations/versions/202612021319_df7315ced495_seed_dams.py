"""seed dams

Revision ID: df7315ced495
Revises: cc7b77128e7a
Create Date: 2026-12-02 13:19:36.903244

"""

import csv
from collections.abc import Sequence
from pathlib import Path

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "df7315ced495"
down_revision: str | Sequence[str] | None = "cc7b77128e7a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


CSV_PATH = Path(__file__).parent.parent / "data" / f"dam-seed-{revision}.csv"

dam = sa.table(
    "dam",
    sa.column("name", sa.Unicode(100)),
    sa.column("province", sa.String(50)),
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
                "province": r["province"].strip(),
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
