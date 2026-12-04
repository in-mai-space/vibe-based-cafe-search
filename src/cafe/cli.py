from pathlib import Path

import typer

from cafe import accuracy, data, evaluate, labels, llm_labels, search

app = typer.Typer(help="Vibe-based search for Philadelphia cafes.", no_args_is_help=True)
data_app = typer.Typer(help="Get and check the shared data.", no_args_is_help=True)
app.add_typer(data_app, name="data")
labels_app = typer.Typer(help="Make and check the hand-labeled test set.", no_args_is_help=True)
app.add_typer(labels_app, name="labels")
llm_app = typer.Typer(help="Sentence sheets for LLM labeling (B+).", no_args_is_help=True)
app.add_typer(llm_app, name="llm")


@app.command()
def bm25(
    output: Path = search.RUNS_DIR / "bm25.run",
    queries: Path = search.QUERIES_FILE,
    k: int = 5,
) -> None:
    """Rank cafes (all reviews joined into one document) with BM25 and write a TREC run file."""
    doc_ids, docs = search.load_cafe_docs()
    hits = search.bm25_search(doc_ids, docs, search.load_queries(queries), k=k)
    search.write_run(hits, output, run_tag="bm25")
    typer.echo(f"wrote {len(hits)} lines to {output}")


@app.command("eval")
def eval_command(
    qrels: Path,
    runs: list[Path],
    k: int = 5,
) -> None:
    """Compute P@k (grades 1-2), P@k-strict (grade 2 only) and nDCG@k for each run file."""
    judgments = evaluate.read_qrels(qrels)
    for run_path in runs:
        scores = evaluate.evaluate(judgments, evaluate.read_run(run_path), k)
        metrics = list(next(iter(scores.values())))
        typer.echo(f"\n{run_path.name}")
        typer.echo(f"{'query':>6}" + "".join(f"  {m:>10}" for m in metrics))
        rows = {**scores, "mean": evaluate.mean_scores(scores)}
        for query_id, s in rows.items():
            typer.echo(f"{query_id:>6}" + "".join(f"  {s[m]:>10.3f}" for m in metrics))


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


@llm_app.command("accuracy")
def llm_accuracy() -> None:
    """Score Extractor v1 and the LLM labels against the hand-labeled test set."""
    table = accuracy.accuracy_table(accuracy.predictions(), ["extractor_v1", "llm"])
    typer.echo(f"{'tagger':<13} {'sample':<8} {'n':>4}  {'atmos vs none':>13}  {'exact dims':>10}")
    for row in table.itertuples():
        typer.echo(
            f"{row.tagger:<13} {row.sample:<8} {row.n:>4}  "
            f"{row.atmosphere_vs_none:>13.0%}  {row.exact_dimensions:>10.0%}"
        )


@llm_app.command("sample")
def llm_sample() -> None:
    """Write the 500 training sentences and the 100 test sentences into labels/llm/."""
    write_label_sheet(llm_labels.sample_training_sentences(), llm_labels.TRAIN_SENTENCES)
    write_label_sheet(llm_labels.test_sentences_sheet(), llm_labels.TEST_SENTENCES)
