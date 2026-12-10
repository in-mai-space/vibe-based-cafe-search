from cafe.search import bm25_search, share_search, write_run

DOC_IDS = ["quiet", "loud", "bagel"]
DOCS = [
    "A quiet cafe with plenty of outlets for working on a laptop.",
    "Loud music and a crowded bar, fun for groups.",
    "Grab a bagel to go, quick counter service.",
]


def test_bm25_ranks_matching_doc_first():
    hits = bm25_search(DOC_IDS, DOCS, {"1": "quiet outlets", "2": "quick bagel"}, k=2)
    assert [(h.query_id, h.rank) for h in hits] == [("1", 1), ("1", 2), ("2", 1), ("2", 2)]
    assert hits[0].doc_id == "quiet"
    assert hits[2].doc_id == "bagel"


def test_write_run_trec_format(tmp_path):
    hits = bm25_search(DOC_IDS, DOCS, {"7": "loud music"}, k=1)
    path = tmp_path / "bm25.run"
    write_run(hits, path, run_tag="bm25")
    query_id, q0, doc_id, rank, score, tag = path.read_text().split()
    assert (query_id, q0, doc_id, rank, tag) == ("7", "Q0", "loud", "1", "bm25")
    assert float(score) > 0


def test_share_search_ignores_review_count():
    # "big" has more quiet sentences in total, but "small" has a larger share of them.
    cafe_ids = ["big"] * 10 + ["small"] * 2
    sentences = ["So quiet here."] * 3 + ["Great bagels."] * 7 + ["Quiet and calm.", "Nice."]
    hits = share_search(cafe_ids, sentences, {"1": "quiet"}, k=2)
    assert [(h.doc_id, h.score) for h in hits] == [("small", 0.5), ("big", 0.3)]


def test_share_search_handles_unknown_query_terms():
    hits = share_search(["a", "b"], ["quiet cafe", "loud bar"], {"1": "quiet zzzunknown"}, k=2)
    assert [h.doc_id for h in hits] == ["a", "b"]
    assert hits[0].score == 1.0
