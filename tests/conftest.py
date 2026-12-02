import tempfile
import uuid
from collections.abc import Generator
from contextlib import suppress
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine

TEST_DIR = Path(__file__).parent
TEMP_DIR = TEST_DIR / "temp"
REPO_ROOT = TEST_DIR.parent


def _temp_name(name: str) -> str:
    return f"{name}_{uuid.uuid8()}"


@pytest.fixture
def named_temp_dir(request) -> Generator[Path]:
    name = request.node.name
    temp_dir = TEMP_DIR / f"{_temp_name(name)}"
    temp_dir.mkdir(parents=True)
    with tempfile.TemporaryDirectory(dir=TEMP_DIR) as tmp:
        yield Path(tmp)


def _delete_temp_db():
    for db in TEMP_DIR.glob("*.db"):
        with suppress(Exception):
            db.unlink(missing_ok=True)


@pytest.fixture(scope="session", autouse=True)
def cleanup_db_files():
    TEMP_DIR.mkdir(exist_ok=True)

    _delete_temp_db()

    yield

    _delete_temp_db()


@pytest.fixture(scope="class")
def mock_engine(request) -> Generator[Engine]:
    # ====> Get DB path
    name = request.cls.__name__
    db_path = TEMP_DIR / f"{_temp_name(name)}.db"
    db_url = f"sqlite:///{db_path}"

    # ====> Run migration
    alembic_config = Config(REPO_ROOT / "alembic.ini")
    alembic_config.set_main_option("sqlalchemy.url", db_url)
    alembic_config.attributes["configure_logger"] = False
    alembic_config.attributes["override_url"] = False
    command.upgrade(alembic_config, "head")

    # ====> Create engine
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    yield engine

    # ====> Clean
    engine.dispose()
    db_path.unlink(missing_ok=True)
