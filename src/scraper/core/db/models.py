from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, Unicode, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Dam(Base):
    __tablename__ = "dam"

    id: Mapped[int] = mapped_column(
        primary_key=True,
    )

    name: Mapped[str] = mapped_column(
        Unicode(100),
        nullable=False,
        index=True,
        unique=True,
        comment="Name of the dam",
    )

    province: Mapped[str] = mapped_column(
        String(50),
        comment="The province in which the dam is located",
    )

    river: Mapped[str | None] = mapped_column(
        Unicode(255),
        nullable=True,
        comment="The river that supplies the dam",
    )

    latitude: Mapped[float] = mapped_column(
        Numeric(9, 6, asdecimal=False),
        nullable=False,
        comment="An estimate lat of the dam",
    )

    longitude: Mapped[float] = mapped_column(
        Numeric(9, 6, asdecimal=False),
        nullable=False,
        comment="An estimate long of the dam",
    )

    fsc: Mapped[float | None] = mapped_column(
        Numeric(5, 1, asdecimal=False),
        nullable=True,
        comment="Full storage capacity in million cubic meters",
    )

    reports: Mapped[list[Report]] = relationship(
        back_populates="dam",
        cascade="all, delete-orphan",
    )


class Report(Base):
    __tablename__ = "report"

    id: Mapped[int] = mapped_column(primary_key=True)

    dam_id: Mapped[int] = mapped_column(
        ForeignKey("dam.id"),
        comment="The dam this report is referring to",
    )

    reported_on: Mapped[date] = mapped_column(
        Date,
        comment="When DWS reported the dam levels",
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        comment="When the report was synced to the database",
    )

    level: Mapped[float] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        comment="Dam level as a percentage",
    )

    dam: Mapped[Dam] = relationship(
        back_populates="report",
    )
