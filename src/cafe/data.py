from pathlib import Path
from typing import NamedTuple

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

DRIVE_FOLDER_URL = "https://drive.google.com/drive/folders/1qPj7KF3A1UM-qaC490nJGeMFa1SuA-M4"

CAFES = "philly_cafes.csv"
REVIEWS = "philly_cafe_reviews.csv"
SENTENCES = "philly_cafe_sentences.csv"

EXPECTED_ROWS = {
    CAFES: 630,
    REVIEWS: 92_640,
    SENTENCES: 692_238,
}


def download(data_dir: Path = DATA_DIR) -> None:
    import gdown

    gdown.download_folder(url=DRIVE_FOLDER_URL, output=str(data_dir), quiet=False)


class Check(NamedTuple):
    passed: bool
    message: str


def check(data_dir: Path = DATA_DIR, expected_rows: dict[str, int] = EXPECTED_ROWS) -> list[Check]:
    missing = missing_files(data_dir, expected_rows)
    if missing:
        return missing

    frames = load(data_dir)
    return row_count_checks(frames, expected_rows) + unique_id_checks(frames) + link_checks(frames)


def missing_files(data_dir: Path, expected_rows: dict[str, int]) -> list[Check]:
    return [
        Check(False, f"missing {data_dir / name}. Run `cafe data download`.")
        for name in expected_rows
        if not (data_dir / name).exists()
    ]


def load(data_dir: Path) -> dict[str, pd.DataFrame]:
    return {
        CAFES: pd.read_csv(data_dir / CAFES, usecols=["business_id"]),
        REVIEWS: pd.read_csv(data_dir / REVIEWS, usecols=["review_id", "business_id"]),
        SENTENCES: pd.read_csv(data_dir / SENTENCES, usecols=["review_id"]),
    }


def row_count_checks(frames: dict[str, pd.DataFrame], expected_rows: dict[str, int]) -> list[Check]:
    checks = []
    for name, expected in expected_rows.items():
        actual = len(frames[name])
        if actual == expected:
            checks.append(Check(True, f"{name}: {actual:,} rows"))
        else:
            checks.append(Check(False, f"{name}: {actual:,} rows, expected {expected:,}"))
    return checks


def unique_id_checks(frames: dict[str, pd.DataFrame]) -> list[Check]:
    return [
        no_duplicates(frames[CAFES], CAFES, "business_id"),
        no_duplicates(frames[REVIEWS], REVIEWS, "review_id"),
    ]


def link_checks(frames: dict[str, pd.DataFrame]) -> list[Check]:
    return [
        all_linked(frames[REVIEWS], REVIEWS, "reviews", frames[CAFES], CAFES, "business_id"),
        all_linked(
            frames[SENTENCES], SENTENCES, "sentences", frames[REVIEWS], REVIEWS, "review_id"
        ),
    ]


def no_duplicates(frame: pd.DataFrame, name: str, column: str) -> Check:
    count = frame[column].duplicated().sum()
    return Check(count == 0, f"{name}: {count:,} duplicate {column}")


def all_linked(
    child: pd.DataFrame,
    child_name: str,
    rows_label: str,
    parent: pd.DataFrame,
    parent_name: str,
    column: str,
) -> Check:
    orphans = (~child[column].isin(parent[column])).sum()
    return Check(
        orphans == 0, f"{child_name}: {orphans:,} {rows_label} not linked to {parent_name}"
    )
