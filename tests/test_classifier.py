import pandas as pd
import pytest

from cafe import classifier
from cafe.classifier import VibeClassifier, parse_words

SENTENCES = [
    "So quiet and peaceful in here.",
    "Quiet room, nobody talking.",
    "Super loud music all night.",
    "Loud and noisy crowd.",
    "Sunny window seats.",
    "The windows let the sun in.",
    "Great bagels.",
    "Good coffee, fair price.",
]
LABELS = [
    "noise_energy: quiet",
    "noise_energy: quiet",
    "noise_energy: loud",
    "noise_energy: loud",
    "light: windows",
    "light: windows",
    "none",
    "none",
]


@pytest.fixture(scope="module")
def model():
    return VibeClassifier(c=10).fit(SENTENCES, LABELS)


def test_parse_words_groups_words_by_dimension():
    assert parse_words("light: windows; comfort: couches, cozy") == {
        "light": {"windows"},
        "comfort": {"couches", "cozy"},
    }
    assert parse_words("comfort; light") == {"comfort": set(), "light": set()}
    assert parse_words("none") == {}


def test_predicts_dimensions_and_none(model):
    assert model.predict_dimensions(["Quiet and peaceful.", "Great bagels."]) == [
        {"noise_energy"},
        set(),
    ]


def test_vibe_term_keeps_polarity_within_a_dimension(model):
    tagged = model.vibe_terms(["Really quiet room.", "So loud and noisy."])
    assert tagged == [{"noise_energy": "quiet"}, {"noise_energy": "loud"}]


def test_load_training_rejects_test_sentences(tmp_path, monkeypatch):
    keys = pd.DataFrame({"review_id": ["r1"], "sent_idx": [0]})
    monkeypatch.setattr(classifier.llm_labels, "test_set_keys", lambda: keys)
    path = tmp_path / "train.csv"
    pd.DataFrame(
        {"review_id": ["r1"], "sent_idx": [0], "sentence": ["Quiet."], "label": ["none"]}
    ).to_csv(path, index=False)
    with pytest.raises(ValueError, match="1 training sentences are in the test set"):
        classifier.load_training(path)


def test_test_set_predictions_adds_classifier_dimensions(monkeypatch, model):
    rows = pd.DataFrame({"sentence": ["Loud and noisy crowd.", "Great bagels."]})
    monkeypatch.setattr(classifier.accuracy, "predictions", lambda: rows.copy())
    predicted = classifier.test_set_predictions(model)
    assert predicted["classifier"].tolist() == model.predict_dimensions(rows["sentence"].tolist())


def test_without_lexicon_inputs_uses_words_only():
    model = VibeClassifier(use_lexicon=False).fit(SENTENCES, LABELS)
    features = model.vectorizer.transform(SENTENCES)
    assert model.with_lexicon(features, SENTENCES).shape == features.shape
