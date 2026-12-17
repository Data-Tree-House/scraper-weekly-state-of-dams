import tomllib
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

SRC_DIR = Path(__file__).resolve(strict=True).parent.parent
REPO_DIR = SRC_DIR.parent


@lru_cache(maxsize=1)
def _load_pyproject() -> dict:
    toml_path = REPO_DIR / "pyproject.toml"
    with toml_path.open("rb") as f:
        data = tomllib.load(f)
    return data


def get_project_attr(attr: str):
    data = _load_pyproject()
    return data.get("project", {}).get(attr, "unknown")


class Constants(BaseSettings):
    # =============== // METADATA // ===============

    name: str = Field(default_factory=lambda: get_project_attr("name"))
    description: str = Field(default_factory=lambda: get_project_attr("description"))
    version: str = Field(default_factory=lambda: get_project_attr("version"))
    enable_structured_logs: bool = True

    # =============== // Database Configurations // ===============
    # dialect[+driver]://user:password@host/dbname[?key=value..]
    # e.g. engine = create_engine("postgresql+psycopg://user:password@localhost:5432/mydb")
    db_connection_string: str = Field(default="")
    db_echo: bool = False

    # =============== // PROJECT SETTINGS // ===============

    dws_web_url: str = "https://www.dws.gov.za/hydrology/Weekly/ProvinceWeek.aspx"
    cpt_web_url: str = "https://www.capetown.gov.za/family-and-home/residential-utility-services/residential-water-and-sanitation-services/this-weeks-dam-levels/"

    # =============== // DIRECTORIES AND PATHS // ===============

    root_dir: Path = SRC_DIR
    repo_dir: Path = REPO_DIR

    model_config = SettingsConfigDict(
        env_file=str(REPO_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )


c = Constants()
