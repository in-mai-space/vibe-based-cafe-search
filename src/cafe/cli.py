from pathlib import Path
from typing import Annotated

import pandas as pd
import typer

from cafe import (
    accuracy,
    agreement,
    classifier,
    data,
    evaluate,
    extractor_v2,
    judging,
    labels,
    llm_labels,
    search,
)

app = typer.Typer(help="Vibe-based search for Philadelphia cafes.", no_args_is_help=True)
data_app = typer.Typer(help="Get and check the shared data.", no_args_is_help=True)
app.add_typer(data_app, name="data")
labels_app = typer.Typer(help="Make and check the hand-labeled test set.", no_args_is_help=True)
app.add_typer(labels_app, name="labels")
llm_app = typer.Typer(help="Sentence sheets for LLM labeling (B+).", no_args_is_help=True)
app.add_typer(llm_app, name="llm")
judging_app = typer.Typer(help="Make judging sheets and read labels back.", no_args_is_help=True)
app.add_typer(judging_app, name="judging")
classifier_app = typer.Typer(
    help="Vibe classifier trained on the LLM labels (A-).", no_args_is_help=True
)
app.add_typer(classifier_app, name="classifier")

EXAMPLE_QRELS = search.ROOT / "eval" / "example.qrels"
DEFAULT_RUNS = [search.RUNS_DIR / "bm25.run", search.RUNS_DIR / "bm25_extractor_v1.run"]


@judging_app.command()
def sheets(
    runs: Annotated[list[Path] | None, typer.Argument(help="Run files to pool.")] = None,
    judged: Path = EXAMPLE_QRELS,
    out_dir: Path = search.ROOT / "judging",
    k: int = 5,
) -> None:
    """Pool each run's top k per query, drop judged cafes, and write one workbook per judge."""
    pooled = judging.pool(
        [evaluate.read_run(path) for path in runs or DEFAULT_RUNS], evaluate.read_qrels(judged), k
    )
    paths = judging.write_sheets(pooled, search.load_queries(), out_dir)
    for judge, query_ids in judging.JUDGES.items():
        counts = ", ".join(f"Q{q}: {len(pooled[q])}" for q in query_ids)
        typer.echo(f"{judge}: {counts}")
    typer.echo(f"\nwrote {len(paths)} workbooks to {out_dir}")


@judging_app.command()
def collect(
    workbooks: list[Path],
    judged: Path = EXAMPLE_QRELS,
    output: Path = search.ROOT / "eval" / "qrels.txt",
) -> None:
    """Read labels from judged workbooks, add the existing labels, and write one qrels file."""
    labels, problems = judging.read_sheets(workbooks)
    merged, conflicts = judging.merge_qrels(evaluate.read_qrels(judged), labels)
    for problem in problems + conflicts:
        typer.echo(f"✗ {problem}")
    if problems or conflicts:
        typer.echo(f"\n{len(problems) + len(conflicts)} problems; qrels not written")
        raise typer.Exit(code=1)
    judging.write_qrels(merged, output)
    total = sum(len(j) for j in merged.values())
    typer.echo(f"wrote {total} judgments for {len(merged)} queries to {output}")


@app.command()
def bm25(
    output: Path = search.RUNS_DIR / "bm25.run",
    queries: Path = search.QUERIES_FILE,
    k: int = 5,
    docs: Annotated[
        Path | None,
        typer.Option(help="CSV with business_id,text columns. Default: each cafe's reviews."),
    ] = None,
    tag: Annotated[str, typer.Option(help="Run tag in the last column of the run file.")] = "bm25",
) -> None:
    """Rank cafes with BM25 and write a TREC run file."""
    doc_ids, texts = search.load_docs_csv(docs) if docs else search.load_cafe_docs()
    hits = search.bm25_search(doc_ids, texts, search.load_queries(queries), k=k)
    search.write_run(hits, output, run_tag=tag)
    typer.echo(f"wrote {len(hits)} lines to {output}")


@app.command("bm25-share")
def bm25_share(
    output: Path = search.RUNS_DIR / "bm25_share.run",
    queries: Path = search.QUERIES_FILE,
    k: int = 5,
    tag: Annotated[str, typer.Option(help="Run tag in the last column of the run file.")] = (
        "bm25-share"
    ),
) -> None:
    """Rank cafes by the share of their sentences that match the query (popularity fix)."""
    cafe_ids, sentences = search.load_sentences()
    hits = search.share_search(cafe_ids, sentences, search.load_queries(queries), k=k)
    search.write_run(hits, output, run_tag=tag)
    typer.echo(f"wrote {len(hits)} lines to {output}")


@app.command("eval")
def eval_command(
    qrels: Path,
    runs: list[Path],
    k: int = 5,
) -> None:
    """Compute P@k (grades 1-2), P@k-strict (grade 2 only) and nDCG@k for each run file."""
    judgments = evaluate.read_qrels(qrels)
    means = {}
    for run_path in runs:
        scores = evaluate.evaluate(judgments, evaluate.read_run(run_path), k)
        metrics = list(next(iter(scores.values())))
        typer.echo(f"\n{run_path.name}")
        typer.echo(f"{'query':>6}" + "".join(f"  {m:>10}" for m in metrics))
        rows = {**scores, "mean": evaluate.mean_scores(scores)}
        for query_id, s in rows.items():
            typer.echo(f"{query_id:>6}" + "".join(f"  {s[m]:>10.3f}" for m in metrics))
        means[run_path.name] = rows["mean"]

    if len(means) > 1:
        width = max(len(name) for name in means)
        typer.echo("\nall systems (mean over queries)")
        typer.echo(f"{'run':<{width}}" + "".join(f"  {m:>10}" for m in metrics))
        for name, s in means.items():
            typer.echo(f"{name:<{width}}" + "".join(f"  {s[m]:>10.3f}" for m in metrics))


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


@labels_app.command("agreement")
def labels_agreement(second: Path = agreement.SECOND_LABELER) -> None:
    """Compare a second labeler's labels with the test set, using the two scoring measures."""
    pairs = agreement.compare(
        agreement.load_test_labels(), pd.read_csv(second, keep_default_na=False)
    )
    for name, rate in agreement.rates(pairs).items():
        typer.echo(f"{name:>10} agreement: {rate:.0%} of {len(pairs)}")
    disagreements = pairs[~pairs["exact_agree"]]
    typer.echo(f"\n{len(disagreements)} disagreements")
    for row in disagreements.itertuples():
        typer.echo(
            f"\n{row.sentence}\n  test set: {row.label_first}\n  second:   {row.label_second}"
        )


@llm_app.command("accuracy")
def llm_accuracy() -> None:
    """Score Extractor v1 and the LLM labels against the hand-labeled test set."""
    echo_accuracy(accuracy.accuracy_table(accuracy.predictions(), ["extractor_v1", "llm"]))


def echo_accuracy(table) -> None:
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


@classifier_app.command("cv")
def classifier_cv(folds: int = classifier.FOLDS) -> None:
    """Cross-validate the classifier on the 500 LLM-labeled training sentences."""
    scores = classifier.cross_validate(classifier.load_training(), folds)
    typer.echo(f"{folds}-fold cross-validation on {scores['n']} training sentences")
    typer.echo(f"  atmosphere vs none  {scores['atmosphere_vs_none']:.0%}")
    typer.echo(f"  exact dimensions    {scores['exact_dimensions']:.0%}")
    typer.echo(f"  vibe term           {scores['vibe_term']:.0%}")


@classifier_app.command("accuracy")
def classifier_accuracy() -> None:
    """Score Extractor v1, the LLM labels and the classifier on the 100 test sentences."""
    rows = classifier.test_set_predictions()
    echo_accuracy(accuracy.accuracy_table(rows, ["extractor_v1", "llm", "classifier"]))


@classifier_app.command("experiments")
def classifier_experiments() -> None:
    """Cross-validate other settings: no Extractor v1 inputs, other cutoffs, less training data."""
    table = classifier.experiments(classifier.load_training())
    typer.echo(f"{'experiment':<24} {'atmos vs none':>13}  {'exact dims':>10}  {'same as v1':>10}")
    for row in table.itertuples():
        typer.echo(
            f"{row.experiment:<24} {row.atmosphere_vs_none:>13.0%}  "
            f"{row.exact_dimensions:>10.0%}  {row.same_as_extractor_v1:>10.0%}"
        )


@classifier_app.command("predict")
def classifier_predict(sentences: list[str]) -> None:
    """Train on the LLM labels and print each sentence's dimensions and vibe terms."""
    for sentence, terms in zip(sentences, classifier.train().vibe_terms(sentences), strict=True):
        label = "; ".join(f"{d}: {w}" for d, w in terms.items()) or labels.NONE
        typer.echo(f"{label}\t{sentence}")


@app.command("extractor-v2")
def extractor_v2_command(output: Path = extractor_v2.DOCS_FILE) -> None:
    """Keep atmosphere sentences, add their vibe terms, and write one document per cafe."""
    read, kept, cafes = extractor_v2.run(output)
    typer.echo(f"kept {kept:,} of {read:,} sentences ({kept / read:.0%})")
    typer.echo(f"wrote {cafes} cafe documents to {output}")
