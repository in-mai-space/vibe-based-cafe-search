import math

import pytest

from cafe.evaluate import evaluate, mean_scores, ndcg_at_k, precision_at_k, read_qrels, read_run

JUDGMENTS = {"a": 2, "b": 1, "c": 0, "d": 2}


def test_precision_counts_grade_one_and_up_by_default():
    assert precision_at_k(["a", "b", "c", "x", "y"], JUDGMENTS) == 2 / 5


def test_precision_with_stricter_threshold():
    assert precision_at_k(["a", "b", "c", "x", "y"], JUDGMENTS, min_rel=2) == 1 / 5


def test_unjudged_docs_count_as_not_relevant():
    assert precision_at_k(["x", "y", "z"], JUDGMENTS) == 0
    assert ndcg_at_k(["x", "y", "z"], JUDGMENTS) == 0


def test_ndcg_perfect_ranking_is_one():
    assert ndcg_at_k(["a", "d", "b", "c"], JUDGMENTS) == pytest.approx(1.0)


def test_ndcg_by_hand():
    # gains 1, 0, 2 at ranks 1-3; ideal gains 2, 2, 1 at ranks 1-3
    dcg = 1 + 0 + 2 / math.log2(4)
    ideal = 2 + 2 / math.log2(3) + 1 / math.log2(4)
    assert ndcg_at_k(["b", "c", "a"], JUDGMENTS) == pytest.approx(dcg / ideal)


def test_ndcg_with_no_relevant_judgments_is_zero():
    assert ndcg_at_k(["a"], {"a": 0}) == 0


def test_query_missing_from_run_scores_zero():
    scores = evaluate({"1": {"a": 2}, "2": {"b": 1}}, {"1": ["a"]})
    assert scores["2"] == {"P@5": 0, "P@5-strict": 0, "nDCG@5": 0}
    assert mean_scores(scores) == {
        "P@5": pytest.approx(0.1),
        "P@5-strict": pytest.approx(0.1),
        "nDCG@5": pytest.approx(0.5),
    }


def test_strict_precision_ignores_grade_one():
    scores = evaluate({"1": JUDGMENTS}, {"1": ["a", "b", "c", "d", "x"]})
    assert scores["1"]["P@5"] == 3 / 5
    assert scores["1"]["P@5-strict"] == 2 / 5


def test_read_files(tmp_path):
    qrels = tmp_path / "qrels"
    qrels.write_text("1 0 a 2\n1 0 b 0\n")
    run = tmp_path / "run"
    run.write_text("1 Q0 b 2 1.5 bm25\n1 Q0 a 1 3.0 bm25\n")
    assert read_qrels(qrels) == {"1": {"a": 2, "b": 0}}
    assert read_run(run) == {"1": ["a", "b"]}
