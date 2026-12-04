import pandas as pd

from cafe.accuracy import accuracy_table, dimension_patterns, extractor_v1, parse

PATTERNS = dimension_patterns({"light": ["windows", "dimly lit"], "comfort": ["cozy"]})


def test_parse_reads_dimensions_with_or_without_words():
    assert parse("comfort; light") == {"comfort", "light"}
    assert parse("light: dimly lit, windows; comfort: cozy") == {"light", "comfort"}


def test_parse_none_is_empty():
    assert parse("none") == set()


def test_extractor_matches_whole_words_case_insensitively():
    assert extractor_v1("Dimly lit and COZY.", PATTERNS) == {"light", "comfort"}
    assert extractor_v1("Cozyness", PATTERNS) == set()
    assert extractor_v1(float("nan"), PATTERNS) == set()


def test_accuracy_table_scores_both_numbers_overall_and_by_sample():
    rows = pd.DataFrame(
        {
            "source": ["random", "random", "lexicon", "lexicon"],
            "gold": [{"light"}, set(), {"light", "comfort"}, set()],
            "tagger": [{"light"}, {"pace"}, {"light"}, set()],
        }
    )
    table = accuracy_table(rows, ["tagger"]).set_index("sample")
    assert table.loc["all", "atmosphere_vs_none"] == 3 / 4
    assert table.loc["all", "exact_dimensions"] == 2 / 4
    assert table.loc["lexicon", "atmosphere_vs_none"] == 1
    assert table.loc["lexicon", "exact_dimensions"] == 1 / 2
    assert table.loc["random", "exact_dimensions"] == 1 / 2
