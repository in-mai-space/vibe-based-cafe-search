import pandas as pd

from cafe import labels

LLM_DIR = labels.ROOT / "labels" / "llm"
TRAIN_SENTENCES = LLM_DIR / "train_sentences.csv"
TEST_SENTENCES = LLM_DIR / "test_sentences.csv"
TRAIN_SIZE = 500


def test_set_keys() -> pd.DataFrame:
    sheets = [pd.read_csv(path) for path in labels.TEST_SET_FILES]
    return pd.concat(sheets)[labels.ID_COLUMNS]


def without(sentences: pd.DataFrame, excluded: pd.DataFrame) -> pd.DataFrame:
    merged = sentences.merge(excluded, on=labels.ID_COLUMNS, how="left", indicator=True)
    return merged[merged["_merge"] == "left_only"].drop(columns="_merge")


def sample_training_sentences(n: int = TRAIN_SIZE, seed: int = labels.SEED) -> pd.DataFrame:
    candidates = without(labels.load_long_sentences(), test_set_keys())
    random_half = candidates.sample(n=n // 2, random_state=seed)
    rest = without(candidates, random_half[labels.ID_COLUMNS])
    matching = rest[rest["sentence"].str.contains(labels.lexicon_pattern())]
    lexicon_half = matching.sample(n=n - n // 2, random_state=seed)
    picked = pd.concat([random_half, lexicon_half]).sample(frac=1, random_state=seed)
    return labels.to_label_sheet(picked)


def test_sentences_sheet() -> pd.DataFrame:
    sheets = [pd.read_csv(path, keep_default_na=False) for path in labels.TEST_SET_FILES]
    combined = pd.concat(sheets)[[*labels.ID_COLUMNS, "sentence"]]
    return combined.sample(frac=1, random_state=labels.SEED).assign(label="")
