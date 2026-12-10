from pathlib import Path

import pandas as pd

from cafe import classifier, labels
from cafe.data import DATA_DIR, SENTENCES

DOCS_FILE = labels.ROOT / "extractor_v2_docs.csv"
BATCH_SIZE = 50_000


def expand(sentence: str, terms: dict[str, str]) -> str:
    return " ".join([sentence, *(terms[d] for d in sorted(terms))])


def tag(model, sentences: pd.DataFrame, batch_size: int = BATCH_SIZE) -> pd.DataFrame:
    rows = []
    for start in range(0, len(sentences), batch_size):
        batch = sentences.iloc[start : start + batch_size]
        texts = batch["sentence"].tolist()
        for business_id, sentence, terms in zip(
            batch["business_id"], texts, model.vibe_terms(texts), strict=True
        ):
            if terms:
                rows.append((business_id, expand(sentence, terms)))
    return pd.DataFrame(rows, columns=["business_id", "text"])


def build_docs(tagged: pd.DataFrame) -> pd.DataFrame:
    return tagged.groupby("business_id", sort=True)["text"].apply(" ".join).reset_index()


def load_sentences(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    sentences = pd.read_csv(data_dir / SENTENCES, usecols=["business_id", "sentence"])
    return sentences.dropna(subset=["sentence"])


def run(output: Path = DOCS_FILE) -> tuple[int, int, int]:
    sentences = load_sentences()
    tagged = tag(classifier.train(), sentences)
    docs = build_docs(tagged)
    docs.to_csv(output, index=False)
    return len(sentences), len(tagged), len(docs)
