import pandas as pd
import pytest

from cafe import agreement


def sheet(rows):
    return pd.DataFrame(rows, columns=["review_id", "sent_idx", "sentence", "label"])


def test_parse_keeps_dimension_names_only():
    assert agreement.parse("noise_energy: quiet, busy; pace: grab and go") == {
        "noise_energy",
        "pace",
    }
    assert agreement.parse("comfort; light") == {"comfort", "light"}
    assert agreement.parse("none") == frozenset()


def test_compare_scores_both_measures():
    first = sheet(
        [
            ("a", 0, "s0", "comfort: cozy"),
            ("b", 1, "s1", "comfort; light"),
            ("c", 2, "s2", "none"),
            ("d", 3, "s3", "pace"),
        ]
    )
    second = sheet(
        [
            ("a", 0, "s0", "comfort"),
            ("b", 1, "s1", "comfort"),
            ("c", 2, "s2", "noise_energy"),
            ("d", 3, "s3", "noise_energy"),
        ]
    )
    pairs = agreement.compare(first, second)
    assert pairs["exact_agree"].tolist() == [True, False, False, False]
    assert pairs["atmosphere_agree"].tolist() == [True, True, False, True]
    assert agreement.rates(pairs) == {"atmosphere": 0.75, "exact": 0.25}


def test_compare_rejects_sentences_not_in_test_set():
    first = sheet([("a", 0, "s0", "none")])
    second = sheet([("z", 9, "s9", "none")])
    with pytest.raises(ValueError, match="not in the test set"):
        agreement.compare(first, second)
