from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from scraper.constants import c


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    connect_args = {}
    if "sqlite" in c.db_connection_string:
        connect_args = {"check_same_thread": False}
    return create_engine(
        c.db_connection_string,
        echo=c.db_echo,
        echo_pool=c.db_echo,
        pool_pre_ping=True,
        pool_size=5,
        pool_recycle=3600,
        connect_args=connect_args,
    )


@lru_cache(maxsize=1)
def get_session_maker(
    engine: Engine | None = None,
) -> sessionmaker[Session]:
    return sessionmaker(
        bind=engine or get_engine(),
        expire_on_commit=False,  # I hate expiring records!
    )
