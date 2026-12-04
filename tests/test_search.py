from cafe.search import bm25_search, write_run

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
