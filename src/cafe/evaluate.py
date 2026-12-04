import math
from collections import defaultdict
from pathlib import Path

Qrels = dict[str, dict[str, int]]
Run = dict[str, list[str]]


def read_qrels(path: Path) -> Qrels:
    """Read `query_id 0 doc_id relevance` lines."""
    qrels: Qrels = defaultdict(dict)
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        query_id, _, doc_id, relevance = line.split()
        qrels[query_id][doc_id] = int(relevance)
    return dict(qrels)


def read_run(path: Path) -> Run:
    """Read `query_id Q0 doc_id rank score tag` lines, ranked by score (highest first)."""
    scored: dict[str, list[tuple[float, str]]] = defaultdict(list)
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        query_id, _, doc_id, _, score, _ = line.split()
        scored[query_id].append((float(score), doc_id))
    return {
        query_id: [doc_id for _, doc_id in sorted(hits, key=lambda hit: -hit[0])]
        for query_id, hits in scored.items()
    }


def precision_at_k(ranked: list[str], judgments: dict[str, int], k: int = 5, min_rel: int = 1):
    hits = sum(judgments.get(doc_id, 0) >= min_rel for doc_id in ranked[:k])
    return hits / k


def ndcg_at_k(ranked: list[str], judgments: dict[str, int], k: int = 5) -> float:
    gains = [judgments.get(doc_id, 0) for doc_id in ranked[:k]]
    ideal = sorted(judgments.values(), reverse=True)[:k]
    ideal_dcg = dcg(ideal)
    if ideal_dcg == 0:
        return 0.0
    return dcg(gains) / ideal_dcg


def dcg(gains: list[int]) -> float:
    return sum(gain / math.log2(rank + 1) for rank, gain in enumerate(gains, start=1))


def evaluate(qrels: Qrels, run: Run, k: int = 5) -> dict[str, dict[str, float]]:
    """Score every query in the qrels. A query missing from the run scores 0.

    P@k counts grades 1 and 2 as relevant; P@k-strict counts only grade 2.
    """
    scores = {}
    for query_id in sorted(qrels, key=sort_key):
        ranked = run.get(query_id, [])
        scores[query_id] = {
            f"P@{k}": precision_at_k(ranked, qrels[query_id], k, min_rel=1),
            f"P@{k}-strict": precision_at_k(ranked, qrels[query_id], k, min_rel=2),
            f"nDCG@{k}": ndcg_at_k(ranked, qrels[query_id], k),
        }
    return scores


def mean_scores(scores: dict[str, dict[str, float]]) -> dict[str, float]:
    metrics = next(iter(scores.values())).keys()
    return {metric: sum(s[metric] for s in scores.values()) / len(scores) for metric in metrics}


def sort_key(query_id: str):
    return (0, int(query_id), "") if query_id.isdigit() else (1, 0, query_id)
