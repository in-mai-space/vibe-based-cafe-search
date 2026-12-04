import random
from pathlib import Path

import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from cafe.data import CAFES, DATA_DIR, REVIEWS
from cafe.evaluate import Qrels, Run, sort_key

JUDGES = {
    "alan_nguyen": ["1", "2", "3"],
    "mai_nguyen": ["4", "5", "6"],
    "sanjana_singhania": ["7", "8", "9", "10"],
}

HEADER = ["business_id", "cafe", "address", "label", "evidence", "date", "stars", "review"]
HEADER_ROW = 4
LABEL_COLUMN = HEADER.index("label") + 1
WIDTHS = [12, 24, 24, 8, 30, 11, 6, 100]
LABEL_FILL = PatternFill("solid", fgColor="FFF2CC")
SEED = 6200


def pool(runs: list[Run], judged: Qrels, k: int = 5) -> dict[str, list[str]]:
    """Unjudged cafes from every run's top k, per query, in a shuffled order that hides the run."""
    pooled = {}
    for query_id in sorted({q for run in runs for q in run}, key=sort_key):
        cafes = {doc_id for run in runs for doc_id in run.get(query_id, [])[:k]}
        unjudged = sorted(cafes - judged.get(query_id, {}).keys())
        random.Random(f"{SEED}-{query_id}").shuffle(unjudged)
        pooled[query_id] = unjudged
    return pooled


def recent_reviews(data_dir: Path = DATA_DIR, n: int = 10) -> pd.DataFrame:
    reviews = pd.read_csv(data_dir / REVIEWS, usecols=["business_id", "stars", "text", "date"])
    reviews = reviews.sort_values("date", ascending=False)
    return reviews.groupby("business_id").head(n)


def write_sheets(
    pooled: dict[str, list[str]],
    queries: dict[str, str],
    out_dir: Path,
    judges: dict[str, list[str]] = JUDGES,
    data_dir: Path = DATA_DIR,
) -> list[Path]:
    cafes = pd.read_csv(data_dir / CAFES, usecols=["business_id", "name", "address"])
    cafes = cafes.set_index("business_id")
    reviews = {
        business_id: group for business_id, group in recent_reviews(data_dir).groupby("business_id")
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for judge, query_ids in judges.items():
        workbook = Workbook()
        workbook.remove(workbook.active)
        for query_id in query_ids:
            sheet = workbook.create_sheet(f"Query {query_id}")
            write_query_sheet(sheet, query_id, queries[query_id], pooled[query_id], cafes, reviews)
        path = out_dir / f"{judge}.xlsx"
        workbook.save(path)
        paths.append(path)
    return paths


def write_query_sheet(sheet, query_id, query, cafe_ids, cafes, reviews) -> None:
    sheet["A1"] = f"Query {query_id}: {query}"
    sheet["A1"].font = Font(bold=True, size=14)
    sheet["A2"] = (
        "Grade each cafe 0, 1 or 2 in the yellow label column, using this query's rubric. "
        "Add the key evidence (a short quote) in the evidence column."
    )
    for column, title in enumerate(HEADER, start=1):
        sheet.cell(HEADER_ROW, column, title).font = Font(bold=True)
    for column, width in zip("ABCDEFGH", WIDTHS, strict=True):
        sheet.column_dimensions[column].width = width
    sheet.freeze_panes = f"A{HEADER_ROW + 1}"

    validation = DataValidation(type="list", formula1='"0,1,2"', allow_blank=True)
    sheet.add_data_validation(validation)

    first_row = HEADER_ROW + 1
    for business_id in cafe_ids:
        cafe = cafes.loc[business_id]
        for column, value in enumerate([business_id, cafe["name"], cafe["address"]], start=1):
            sheet.cell(first_row, column, value)
        cafe_reviews = list(reviews[business_id].itertuples())
        for row, review in enumerate(cafe_reviews, start=first_row):
            sheet.cell(row, HEADER.index("date") + 1, review.date[:10])
            sheet.cell(row, HEADER.index("stars") + 1, review.stars)
            sheet.cell(row, HEADER.index("review") + 1, review.text)
        last_row = first_row + len(cafe_reviews) - 1

        label = sheet.cell(first_row, LABEL_COLUMN)
        label.fill = LABEL_FILL
        validation.add(label)
        for row in sheet.iter_rows(min_row=first_row, max_row=last_row):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        for column in range(1, LABEL_COLUMN + 2):
            sheet.merge_cells(
                start_row=first_row, end_row=last_row, start_column=column, end_column=column
            )
        first_row = last_row + 2


def read_sheets(paths: list[Path]) -> tuple[Qrels, list[str]]:
    """Read labels back from judged workbooks. Also returns a list of problems found."""
    qrels: Qrels = {}
    problems = []
    for path in paths:
        for sheet in load_workbook(path, read_only=True).worksheets:
            query_id = sheet.title.removeprefix("Query ").strip()
            rows = sheet.iter_rows(min_row=HEADER_ROW + 1, max_col=LABEL_COLUMN, values_only=True)
            for business_id, name, _, label in rows:
                if not business_id:
                    continue
                if label is None or str(label).strip() not in {"0", "1", "2"}:
                    problems.append(f"{path.name} / {sheet.title} / {name}: label is {label!r}")
                    continue
                qrels.setdefault(query_id, {})[business_id] = int(str(label).strip())
    return qrels, problems


def merge_qrels(*all_qrels: Qrels) -> tuple[Qrels, list[str]]:
    merged: Qrels = {}
    conflicts = []
    for qrels in all_qrels:
        for query_id, judgments in qrels.items():
            for business_id, label in judgments.items():
                previous = merged.setdefault(query_id, {}).setdefault(business_id, label)
                if previous != label:
                    conflicts.append(f"query {query_id} / {business_id}: {previous} vs {label}")
    return merged, conflicts


def write_qrels(qrels: Qrels, path: Path) -> None:
    with path.open("w") as f:
        for query_id in sorted(qrels, key=sort_key):
            for business_id, label in sorted(qrels[query_id].items()):
                f.write(f"{query_id} 0 {business_id} {label}\n")
