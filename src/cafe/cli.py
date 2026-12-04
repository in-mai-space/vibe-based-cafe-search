import typer

from cafe import data

app = typer.Typer(help="Vibe-based search for Philadelphia cafes.", no_args_is_help=True)
data_app = typer.Typer(help="Get and check the shared data.", no_args_is_help=True)
app.add_typer(data_app, name="data")


@data_app.command()
def download() -> None:
    """Download the CSVs from the shared Drive into data/."""
    data.download()


@data_app.command()
def check() -> None:
    """Check row counts and that IDs link up across files."""
    checks = data.check()
    for passed, message in checks:
        typer.echo(f"{'✓' if passed else '✗'} {message}")
    failed = sum(not passed for passed, _ in checks)
    if failed:
        typer.echo(f"\n{failed} of {len(checks)} checks failed")
        raise typer.Exit(code=1)
    typer.echo(f"\nall {len(checks)} checks passed")
