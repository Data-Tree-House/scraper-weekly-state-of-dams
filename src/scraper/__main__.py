import sys
from dataclasses import dataclass

import typer
from loguru import logger

from scraper.constants import c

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
def hello(ctx: typer.Context, name: str):
    logger.debug(f"hello called with {name=} {c.db_connection_string=}")
    print(f"Hello {name}")


def run():
    app()
    logger.debug("Finished")


if __name__ == "__main__":
    run()
