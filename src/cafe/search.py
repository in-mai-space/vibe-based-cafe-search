import csv
from pathlib import Path
from typing import NamedTuple

import bm25s
import pandas as pd
import Stemmer

from cafe.data import DATA_DIR, REVIEWS, SENTENCES

ROOT = Path(__file__).resolve().parents[2]
QUERIES_FILE = ROOT / "eval" / "queries.tsv"
RUNS_DIR = ROOT / "runs"


class Hit(NamedTuple):
    query_id: str
    doc_id: str
    rank: int
    score: float


def load_queries(path: Path = QUERIES_FILE) -> dict[str, str]:
    with path.open(newline="") as f:
        return {query_id: text for query_id, text in csv.reader(f, delimiter="\t")}


def load_cafe_docs(data_dir: Path = DATA_DIR) -> tuple[list[str], list[str]]:
    reviews = pd.read_csv(data_dir / REVIEWS, usecols=["business_id", "text"])
    docs = reviews.groupby("business_id")["text"].apply(lambda texts: "\n".join(texts.dropna()))
    return docs.index.tolist(), docs.tolist()


def load_docs_csv(path: Path) -> tuple[list[str], list[str]]:
    """Read a CSV with one row per cafe and `business_id`, `text` columns."""
    docs = pd.read_csv(path, usecols=["business_id", "text"])
    return docs["business_id"].tolist(), docs["text"].fillna("").tolist()


def load_sentences(data_dir: Path = DATA_DIR) -> tuple[list[str], list[str]]:
    """Every review sentence and the cafe it belongs to."""
    sentences = pd.read_csv(data_dir / SENTENCES, usecols=["business_id", "sentence"])
    sentences = sentences.dropna(subset=["sentence"])
    return sentences["business_id"].tolist(), sentences["sentence"].tolist()


def tokenize(texts: list[str], return_ids: bool = True):
    return bm25s.tokenize(
        texts,
        stopwords="en",
        stemmer=Stemmer.Stemmer("english"),
        return_ids=return_ids,
        show_progress=False,
    )


def bm25_search(
    doc_ids: list[str], docs: list[str], queries: dict[str, str], k: int = 5
) -> list[Hit]:
    retriever = bm25s.BM25()
    retriever.index(tokenize(docs), show_progress=False)

    query_ids = list(queries)
    results, scores = retriever.retrieve(
        tokenize([queries[q] for q in query_ids]), k=k, show_progress=False
    )

    hits = []
    for i, query_id in enumerate(query_ids):
        for rank in range(k):
            doc_id = doc_ids[results[i, rank]]
            hits.append(Hit(query_id, doc_id, rank + 1, float(scores[i, rank])))
    return hits


def share_search(
    cafe_ids: list[str], sentences: list[str], queries: dict[str, str], k: int = 5
) -> list[Hit]:
    """Rank cafes by the share of their sentences that match the query.

    A sentence matches if it contains any query term. Scoring the share instead of the
    total keeps cafes with thousands of reviews from ranking highly for every query.
    """
    retriever = bm25s.BM25()
    retriever.index(tokenize(sentences), show_progress=False)
    cafes = pd.Series(cafe_ids)

    hits = []
    for query_id, query in queries.items():
        matches = pd.Series(retriever.get_scores(tokenize([query], return_ids=False)[0]) > 0)
        share = matches.groupby(cafes).mean()
        ranked = sorted(share.items(), key=lambda item: (-item[1], item[0]))[:k]
        for rank, (cafe_id, score) in enumerate(ranked, start=1):
            hits.append(Hit(query_id, cafe_id, rank, float(score)))
    return hits


def write_run(hits: list[Hit], path: Path, run_tag: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        for hit in hits:
            f.write(f"{hit.query_id} Q0 {hit.doc_id} {hit.rank} {hit.score:.4f} {run_tag}\n")
