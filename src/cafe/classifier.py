"""Vibe classifier trained on the LLM labels (Ticket 8).

A TF-IDF + logistic regression model with one binary classifier per dimension
(`OneVsRestClassifier`), so a sentence can get several dimensions. It trains only on the 500
sentences in `labels/llm/train_sentences.csv`, never on the 100 test sentences.

Tag expansion rule for Extractor v2 (Ticket 12): the classifier predicts dimensions, not words.
For each predicted dimension, the vibe term added to the sentence is the lexicon word (from the
LLM's training labels for that dimension) whose training sentences are most similar to this
sentence: the nearest TF-IDF centroid. That keeps polarity within a dimension, so a busy
sentence gets "busy" or "crowded" and not "quiet".
"""

from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import KFold
from sklearn.multiclass import OneVsRestClassifier
from sklearn.preprocessing import MultiLabelBinarizer, normalize

from cafe import accuracy, labels, llm_labels

THRESHOLD = 0.7
C = 10.0
NGRAMS = (1, 2)
FOLDS = 5


def parse_words(label: str) -> dict[str, set[str]]:
    """Lexicon words per dimension in a label such as `light: windows; comfort: couches, cozy`."""
    words: dict[str, set[str]] = {}
    for dimension in accuracy.parse(label):
        words[dimension] = set()
    for part in str(label).split(labels.SEPARATOR):
        dimension, _, picked = part.partition(labels.EVIDENCE_SEPARATOR)
        dimension = dimension.strip().lower()
        if dimension in words:
            words[dimension] |= {w.strip() for w in picked.split(labels.WORD_SEPARATOR) if w}
    return words


def load_training(path: Path = llm_labels.TRAIN_SENTENCES) -> pd.DataFrame:
    """The LLM-labeled training sentences. Fails if any of them is in the test set."""
    train = pd.read_csv(path, keep_default_na=False)
    overlap = train.merge(llm_labels.test_set_keys(), on=labels.ID_COLUMNS)
    if len(overlap):
        raise ValueError(f"{len(overlap)} training sentences are in the test set")
    return train


class VibeClassifier:
    def __init__(self, c: float = C, threshold: float = THRESHOLD, use_lexicon: bool = True):
        self.threshold = threshold
        self.use_lexicon = use_lexicon
        self.vectorizer = TfidfVectorizer(sublinear_tf=True, ngram_range=NGRAMS)
        self.patterns = accuracy.dimension_patterns(labels.load_lexicon())
        self.lexicon_binarizer = MultiLabelBinarizer(classes=labels.DIMENSIONS).fit([])
        self.binarizer = MultiLabelBinarizer(classes=labels.DIMENSIONS)
        self.model = OneVsRestClassifier(
            LogisticRegression(C=c, class_weight="balanced", max_iter=2000)
        )

    def fit(self, sentences: list[str], label_strings: list[str]) -> "VibeClassifier":
        features = self.vectorizer.fit_transform(sentences)
        self.model.fit(
            self.with_lexicon(features, sentences),
            self.binarizer.fit_transform(map(accuracy.parse, label_strings)),
        )
        self._fit_centroids(features, [parse_words(label) for label in label_strings])
        return self

    def _fit_centroids(self, features, words: list[dict[str, set[str]]]) -> None:
        rows: dict[tuple[str, str], list[int]] = defaultdict(list)
        for i, sentence_words in enumerate(words):
            for dimension, picked in sentence_words.items():
                for word in picked:
                    rows[dimension, word].append(i)
        self.terms: dict[str, list[str]] = defaultdict(list)
        centroids: dict[str, list[np.ndarray]] = defaultdict(list)
        for (dimension, word), indices in sorted(rows.items()):
            self.terms[dimension].append(word)
            centroids[dimension].append(np.asarray(features[indices].mean(axis=0)).ravel())
        self.centroids = {d: normalize(np.vstack(c)) for d, c in centroids.items()}

    def with_lexicon(self, features, sentences: list[str]):
        if not self.use_lexicon:
            return features
        tags = [accuracy.extractor_v1(s, self.patterns) for s in sentences]
        return hstack([features, csr_matrix(self.lexicon_binarizer.transform(tags))]).tocsr()

    def predict_dimensions(self, sentences: list[str]) -> list[set[str]]:
        features = self.with_lexicon(self.vectorizer.transform(sentences), sentences)
        probabilities = self.model.predict_proba(features)
        return [
            {d for d, p in zip(labels.DIMENSIONS, row, strict=True) if p > self.threshold}
            for row in probabilities
        ]

    def vibe_terms(self, sentences: list[str]) -> list[dict[str, str]]:
        """Predicted dimensions with the vibe term the expansion rule picks for each."""
        features = self.vectorizer.transform(sentences)
        tagged = []
        for i, dimensions in enumerate(self.predict_dimensions(sentences)):
            row = features[i].toarray().ravel()
            tagged.append({d: self.nearest_term(d, row) for d in sorted(dimensions)})
        return tagged

    def nearest_term(self, dimension: str, row: np.ndarray) -> str:
        return self.terms[dimension][int(np.argmax(self.centroids[dimension] @ row))]


def train(path: Path = llm_labels.TRAIN_SENTENCES) -> VibeClassifier:
    data = load_training(path)
    return VibeClassifier().fit(data["sentence"].tolist(), data["label"].tolist())


def cross_validate(
    data: pd.DataFrame, folds: int = FOLDS, seed: int = labels.SEED, **model_args
) -> dict:
    """K-fold scores on the training sentences: the two accuracy measures and vibe-term accuracy.

    Vibe-term accuracy counts, for each dimension the LLM labeled with words, whether the
    expansion rule picks one of the LLM's words (given the dimension, so it scores the rule alone).
    """
    sentences, label_strings = data["sentence"].tolist(), data["label"].tolist()
    gold = pd.Series([accuracy.parse(label) for label in label_strings])
    predicted = pd.Series([set()] * len(data), dtype=object)
    term_hits, term_total = 0, 0
    splits = KFold(folds, shuffle=True, random_state=seed).split(sentences)
    for train_idx, test_idx in splits:
        model = VibeClassifier(**model_args).fit(
            [sentences[i] for i in train_idx], [label_strings[i] for i in train_idx]
        )
        held_out = [sentences[i] for i in test_idx]
        for i, dims in zip(test_idx, model.predict_dimensions(held_out), strict=True):
            predicted[i] = dims
        features = model.vectorizer.transform(held_out)
        for row, i in zip(features, test_idx, strict=True):
            for dimension, picked in parse_words(label_strings[i]).items():
                if picked and dimension in model.terms:
                    term_total += 1
                    term_hits += model.nearest_term(dimension, row.toarray().ravel()) in picked
    scored = accuracy.correct(gold, predicted)
    patterns = accuracy.dimension_patterns(labels.load_lexicon())
    extractor = pd.Series([accuracy.extractor_v1(s, patterns) for s in sentences])
    return {
        "n": len(data),
        "atmosphere_vs_none": scored["atmos_correct"].mean(),
        "exact_dimensions": scored["exact_correct"].mean(),
        "vibe_term": term_hits / term_total,
        "same_as_extractor_v1": (predicted == extractor).mean(),
    }


def test_set_predictions(model: VibeClassifier | None = None) -> pd.DataFrame:
    """The 100 test sentences with gold, Extractor v1, LLM and classifier dimensions (Ticket 11).

    The classifier is trained on the 500 LLM-labeled training sentences only.
    """
    rows = accuracy.predictions()
    model = model or train()
    rows["classifier"] = model.predict_dimensions(rows["sentence"].tolist())
    return rows


CUTOFFS = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
TRAINING_SIZES = [100, 200, 300, 400]
SUBSETS = 5


def experiments(data: pd.DataFrame) -> pd.DataFrame:
    """Cross-validated checks of the classifier's settings, on the training sentences only.

    Without the Extractor v1 inputs, at each cutoff, and on random subsets of the training
    sentences (averaged over `SUBSETS` draws) to see whether more data would help.
    """
    rows = [{"experiment": "current settings", **cross_validate(data)}]
    rows.append({"experiment": "no Extractor v1 inputs", **cross_validate(data, use_lexicon=False)})
    for cutoff in CUTOFFS:
        rows.append({"experiment": f"cutoff {cutoff}", **cross_validate(data, threshold=cutoff)})
    for size in TRAINING_SIZES:
        draws = pd.DataFrame(
            cross_validate(data.sample(size, random_state=k), seed=k) for k in range(SUBSETS)
        )
        rows.append({"experiment": f"{size} sentences", **draws.mean().to_dict()})
    return pd.DataFrame(rows)
