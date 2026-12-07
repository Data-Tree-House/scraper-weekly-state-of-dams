import sys
from dataclasses import dataclass
from pathlib import Path

import typer
from loguru import logger

from scraper.constants import c
from scraper.core import migrate_legacy_reports, scrape_dam_data
from scraper.core._migration import DEFAULT_JSON_PATH

app = typer.Typer(
    name=c.name,
    epilog=c.description,
    add_completion=False,
    suggest_commands=False,
    context_settings={
        "help_option_names": ["-h", "--help"],
    },
)


@dataclass
class AppContext:
    verbose: bool = False


def version_callback(value: bool):
    if value:
        print(c.version)
        raise typer.Exit()


@app.callback()
def main(
    ctx: typer.Context,
    verbose: bool = typer.Option(False, "--verbose", "-v"),
    _version: bool = typer.Option(
        None,
        "--version",
        callback=version_callback,
        is_eager=True,
        help="Show the version and exit.",
    ),
):
    logger.remove()
    logger.add(sys.stderr, level="DEBUG" if verbose else "INFO")
    ctx.obj = AppContext(verbose=verbose)


@app.command()
def scrape(ctx: typer.Context):
    logger.info("Starting scrape of dam data")
    scrape_dam_data()


@app.command()
def migrate(
    ctx: typer.Context,
    json_path: Path = typer.Option(
        DEFAULT_JSON_PATH,
        "--json-path",
        "-p",
        help="Path to the legacy dam-dash reports JSON export.",
        exists=True,
        dir_okay=False,
    ),
    batch_size: int = typer.Option(1000, "--batch-size", "-b", help="Reports inserted per flush."),
    dry_run: bool = typer.Option(False, "--dry-run", help="Parse and transform without writing to the database."),
):
    logger.info(f"Starting migration of legacy data from {json_path}")
    migrate_legacy_reports(json_path=json_path, batch_size=batch_size, dry_run=dry_run)


def run():
    app()
    logger.debug("Finished")


if __name__ == "__main__":
    run()
