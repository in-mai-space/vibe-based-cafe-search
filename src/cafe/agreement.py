import pandas as pd

from cafe import accuracy, labels

SECOND_LABELER = labels.TEST_SET_DIR / "second_labeler.csv"


def load_test_labels() -> pd.DataFrame:
    sheets = [pd.read_csv(path, keep_default_na=False) for path in labels.TEST_SET_FILES]
    return pd.concat(sheets)[[*labels.ID_COLUMNS, "sentence", "label"]]


def compare(first: pd.DataFrame, second: pd.DataFrame) -> pd.DataFrame:
    pairs = second[[*labels.ID_COLUMNS, "label"]].merge(
        first, on=labels.ID_COLUMNS, how="left", suffixes=("_second", "_first"), indicator=True
    )
    missing = pairs[pairs["_merge"] == "left_only"]
    if len(missing):
        raise ValueError(f"{len(missing)} sentences are not in the test set: {missing.head()}")
    scored = accuracy.correct(
        pairs["label_first"].map(accuracy.parse), pairs["label_second"].map(accuracy.parse)
    )
    return pairs.drop(columns="_merge").assign(
        atmosphere_agree=scored["atmos_correct"], exact_agree=scored["exact_correct"]
    )


def rates(pairs: pd.DataFrame) -> dict[str, float]:
    return {
        "atmosphere": pairs["atmosphere_agree"].mean(),
        "exact": pairs["exact_agree"].mean(),
    }
