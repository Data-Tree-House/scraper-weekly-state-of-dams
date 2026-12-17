import sys
from dataclasses import dataclass

import typer
from loguru import logger

from scraper.constants import c
from scraper.core import scrape_cpt_dam_data, scrape_dws_dam_data, seed_big_6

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
    logger.add(sys.stderr, level="DEBUG" if verbose else "INFO", serialize=c.enable_structured_logs)
    ctx.obj = AppContext(verbose=verbose)


@app.command("scrape-dws")
def scrape_dws(ctx: typer.Context):
    with logger.contextualize(scraper_type="dws"):
        logger.info("Starting scrape of dam data")
        scrape_dws_dam_data()
        logger.info("Scraper finished")


@app.command("scrape-cpt")
def scrape_cpt(ctx: typer.Context):
    with logger.contextualize(scraper_type="cpt"):
        logger.info("Starting scrape of dam data")
        scrape_cpt_dam_data()
        logger.info("Scraper finished")


@app.command("cpt-big-6-seed")
def cpt_big_6_seed(ctx: typer.Context):
    logger.info("Starting big 6 seeding from 2000 data")
    seed_big_6()


@app.command("log-test")
def log_test():
    logger.debug("This is a debug log")
    logger.info("This is an info log test", extra={"some": "extra"})
    logger.success("This is a success log")
    logger.warning("This is a warning log")
    logger.error("This is an error log")

    with logger.contextualize(some="context"):
        logger.info("Some context log")

    logger.bind(foo="bar")
    logger.info("All logs will have this bind")

    try:
        0 / 0
    except Exception:
        logger.exception("This is an exception log", extra={"something": "went wrong"})


def run():
    app()
    logger.debug("Finished")


if __name__ == "__main__":
    run()
