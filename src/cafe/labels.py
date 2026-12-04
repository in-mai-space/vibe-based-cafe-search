import json
import re
from pathlib import Path

import pandas as pd

from cafe.data import DATA_DIR, SENTENCES

ROOT = Path(__file__).resolve().parents[2]
LEXICON = ROOT / "lexicon.json"
TEST_SET_DIR = ROOT / "labels" / "test_set"
RANDOM_SENTENCES = TEST_SET_DIR / "random_sentences.csv"
LEXICON_SENTENCES = TEST_SET_DIR / "lexicon_sentences.csv"
TEST_SET_FILES = [RANDOM_SENTENCES, LEXICON_SENTENCES]

NONE = "none"
DIMENSIONS = ["noise_energy", "aesthetic", "purpose", "pace", "light", "character", "comfort"]
LABELS = [*DIMENSIONS, NONE]
SEPARATOR = "; "
EVIDENCE_SEPARATOR = ": "
WORD_SEPARATOR = ", "
ID_COLUMNS = ["review_id", "sent_idx"]

SEED = 42
MIN_WORDS = 4


def load_long_sentences(min_words: int = MIN_WORDS, data_dir: Path = DATA_DIR) -> pd.DataFrame:
    sentences = pd.read_csv(data_dir / SENTENCES)
    return sentences[sentences["sentence"].str.split().str.len() >= min_words]


def to_label_sheet(picked: pd.DataFrame) -> pd.DataFrame:
    return picked[[*ID_COLUMNS, "sentence"]].assign(label="")


def sample_random_sentences(n: int = 50, seed: int = SEED) -> pd.DataFrame:
    return to_label_sheet(load_long_sentences().sample(n=n, random_state=seed))


def load_lexicon(path: Path = LEXICON) -> dict[str, list[str]]:
    return json.loads(path.read_text())


def lexicon_pattern(path: Path = LEXICON) -> re.Pattern:
    terms = [term for terms in load_lexicon(path).values() for term in terms]
    alternatives = "|".join(re.escape(term) for term in sorted(terms, key=len, reverse=True))
    return re.compile(rf"\b(?:{alternatives})\b", re.IGNORECASE)


def sample_lexicon_sentences(n: int = 50, seed: int = SEED) -> pd.DataFrame:
    sentences = load_long_sentences()
    already_picked = pd.read_csv(RANDOM_SENTENCES)[ID_COLUMNS]
    candidates = sentences.merge(already_picked, on=ID_COLUMNS, how="left", indicator=True)
    candidates = candidates[candidates["_merge"] == "left_only"]
    matching = candidates[candidates["sentence"].str.contains(lexicon_pattern())]
    return to_label_sheet(matching.sample(n=n, random_state=seed))


def write_sentences(sentences: pd.DataFrame, path: Path) -> None:
    if path.exists():
        raise FileExistsError(f"{path} already exists. Delete it first if you mean to resample.")
    path.parent.mkdir(parents=True, exist_ok=True)
    sentences.to_csv(path, index=False)


def is_valid_label(label: str) -> bool:
    parts = label.split(SEPARATOR)
    if not label or len(parts) != len(set(parts)):
        return False
    if NONE in parts:
        return parts == [NONE]
    return all(part in DIMENSIONS for part in parts)


def is_valid_lexicon_label(label: str, lexicon: dict[str, list[str]]) -> bool:
    if label == NONE:
        return True
    parts = label.split(SEPARATOR)
    dimensions = [part.partition(EVIDENCE_SEPARATOR)[0] for part in parts]
    if not label or len(dimensions) != len(set(dimensions)):
        return False
    return all(is_valid_lexicon_part(part, lexicon) for part in parts)


def is_valid_lexicon_part(part: str, lexicon: dict[str, list[str]]) -> bool:
    dimension, separator, words = part.partition(EVIDENCE_SEPARATOR)
    if dimension not in DIMENSIONS or not separator:
        return False
    allowed = {term.lower() for term in lexicon[dimension]}
    picked = words.split(WORD_SEPARATOR)
    return len(picked) == len(set(picked)) and all(word in allowed for word in picked)


def invalid_labels(path: Path) -> pd.DataFrame:
    labeled = pd.read_csv(path, keep_default_na=False)
    if path == LEXICON_SENTENCES:
        lexicon = load_lexicon()
        valid = labeled["label"].map(lambda label: is_valid_lexicon_label(label, lexicon)).tolist()
    else:
        valid = labeled["label"].map(is_valid_label).tolist()
    return labeled[[not v for v in valid]]
