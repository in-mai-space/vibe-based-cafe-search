import typer

from cafe import data, labels

app = typer.Typer(help="Vibe-based search for Philadelphia cafes.", no_args_is_help=True)
data_app = typer.Typer(help="Get and check the shared data.", no_args_is_help=True)
app.add_typer(data_app, name="data")
labels_app = typer.Typer(help="Make and check the hand-labeled test set.", no_args_is_help=True)
app.add_typer(labels_app, name="labels")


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


@labels_app.command("sample-random")
def sample_random() -> None:
    """Pick 50 random sentences into labels/test_set/random_sentences.csv."""
    write_label_sheet(labels.sample_random_sentences(), labels.RANDOM_SENTENCES)


@labels_app.command("sample-lexicon")
def sample_lexicon() -> None:
    """Pick 50 sentences containing a lexicon term into labels/test_set/lexicon_sentences.csv."""
    write_label_sheet(labels.sample_lexicon_sentences(), labels.LEXICON_SENTENCES)


def write_label_sheet(picked, path) -> None:
    try:
        labels.write_sentences(picked, path)
    except FileExistsError as error:
        typer.echo(f"✗ {error}")
        raise typer.Exit(code=1) from error
    typer.echo(f"✓ wrote {len(picked)} sentences to {path}")


@labels_app.command("check")
def check_labels() -> None:
    """Check every sentence in the test set files has a valid label."""
    failed = 0
    for path in labels.TEST_SET_FILES:
        if not path.exists():
            typer.echo(f"- {path.name}: not created yet")
            continue
        bad = labels.invalid_labels(path)
        for row in bad.itertuples():
            typer.echo(f"✗ {path.name} {row.review_id} {row.sent_idx}: {row.label!r}")
        if len(bad):
            failed += len(bad)
        else:
            typer.echo(f"✓ {path.name}: all rows have a valid label")
    if failed:
        typer.echo(f"\n{failed} rows unlabeled or invalid. Valid: {', '.join(labels.LABELS)}")
        typer.echo("random_sentences.csv:  dimensions, e.g. comfort; light")
        typer.echo("lexicon_sentences.csv: dimension: words from lexicon.json, e.g.")
        typer.echo("                       noise_energy: quiet, busy; pace: grab and go")
        raise typer.Exit(code=1)
