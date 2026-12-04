import pandas as pd
from openpyxl import Workbook, load_workbook

from cafe.judging import merge_qrels, pool, read_sheets, write_query_sheet


def test_sheet_round_trip(tmp_path):
    cafes = pd.DataFrame(
        {"name": ["Cafe A", "Cafe B"], "address": ["1 A St", "2 B St"]}, index=["a", "b"]
    )
    reviews = {
        cafe_id: pd.DataFrame(
            {"date": ["2022-01-01 10:00:00"] * 3, "stars": [5, 4, 3], "text": ["x", "y", "z"]}
        )
        for cafe_id in ["a", "b"]
    }
    workbook = Workbook()
    write_query_sheet(workbook.create_sheet("Query 3"), "3", "quiet", ["b", "a"], cafes, reviews)
    path = tmp_path / "judge.xlsx"
    workbook.save(path)

    blank, problems = read_sheets([path])
    assert blank == {}
    assert len(problems) == 2

    workbook = load_workbook(path)
    sheet = workbook["Query 3"]
    for row in sheet.iter_rows(min_row=5):
        if row[0].value:
            row[3].value = 2 if row[0].value == "a" else 0
    workbook.save(path)
    assert read_sheets([path]) == ({"3": {"a": 2, "b": 0}}, [])


def test_pool_merges_runs_and_drops_judged_cafes():
    runs = [{"1": ["a", "b", "c"]}, {"1": ["b", "d", "e"]}]
    pooled = pool(runs, judged={"1": {"a": 2}}, k=2)
    assert sorted(pooled["1"]) == ["b", "d"]


def test_pool_order_is_repeatable():
    runs = [{"1": list("abcdefgh")}]
    assert pool(runs, {}, k=8) == pool(runs, {}, k=8)


def test_merge_qrels_reports_conflicts():
    merged, conflicts = merge_qrels({"1": {"a": 2}}, {"1": {"a": 1, "b": 0}})
    assert merged == {"1": {"a": 2, "b": 0}}
    assert conflicts == ["query 1 / a: 2 vs 1"]
