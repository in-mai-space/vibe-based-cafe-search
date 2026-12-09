"""Score vibe taggers against the hand-labeled test set.

Ports the scoring from notebooks/IR_Extractor_v1.ipynb (cells 5, 6, 9, 10) so the
same two accuracy numbers can be computed for Extractor v1 and for the LLM labels:

- atmosphere vs none: both say "some dimension" or both say "none"
- exact dimensions: the set of dimensions matches exactly (words are ignored)
"""

import re
from pathlib import Path

import pandas as pd

from cafe import labels, llm_labels

SOURCES = {"random": labels.RANDOM_SENTENCES, "lexicon": labels.LEXICON_SENTENCES}


def dimension_patterns(lexicon: dict[str, list[str]]) -> dict[str, re.Pattern]:
    return {
        dim: re.compile(r"\b(" + "|".join(re.escape(t) for t in terms) + r")\b", re.IGNORECASE)
        for dim, terms in lexicon.items()
    }


def extractor_v1(sentence: str, patterns: dict[str, re.Pattern]) -> set[str]:
    """Extractor v1: a dimension is tagged when any of its lexicon terms appears."""
    if not isinstance(sentence, str):
        return set()
    return {dim for dim, pat in patterns.items() if pat.search(sentence)}


def parse(label: str) -> set[str]:
    """Dimensions in a label such as `comfort; light` or `light: windows; comfort: cozy`."""
    dims = {part.split(":")[0].strip().lower() for part in str(label).split(";")}
    return set() if dims == {labels.NONE} else dims


def load_gold() -> pd.DataFrame:
    sheets = [
        pd.read_csv(path, keep_default_na=False).assign(source=source)
        for source, path in SOURCES.items()
    ]
    gold = pd.concat(sheets, ignore_index=True)
    return gold.assign(gold=gold["label"].map(parse))


def load_llm_labels(path: Path = llm_labels.TEST_SENTENCES) -> pd.DataFrame:
    llm = pd.read_csv(path, keep_default_na=False)
    return llm[labels.ID_COLUMNS].assign(llm_label=llm["label"], llm=llm["label"].map(parse))


def predictions() -> pd.DataFrame:
    """Gold labels joined with Extractor v1's tags and the LLM's labels, one row per sentence."""
    patterns = dimension_patterns(labels.load_lexicon())
    gold = load_gold()
    gold["extractor_v1"] = gold["sentence"].map(lambda s: extractor_v1(s, patterns))
    merged = gold.merge(load_llm_labels(), on=labels.ID_COLUMNS, how="left", validate="1:1")
    missing = merged["llm"].isna().sum()
    if missing:
        raise ValueError(f"{missing} test sentences have no LLM label")
    return merged


def correct(gold: pd.Series, pred: pd.Series) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "atmos_correct": gold.map(bool) == pred.map(bool),
            "exact_correct": gold == pred,
        }
    )


def accuracy_table(rows: pd.DataFrame, taggers: list[str]) -> pd.DataFrame:
    """Accuracy per tagger, overall and by sample (random / lexicon)."""
    out = []
    for tagger in taggers:
        scored = correct(rows["gold"], rows[tagger]).assign(source=rows["source"])
        groups = {"all": scored, **dict(list(scored.groupby("source")))}
        for sample, group in groups.items():
            out.append(
                {
                    "tagger": tagger,
                    "sample": sample,
                    "n": len(group),
                    "atmosphere_vs_none": group["atmos_correct"].mean(),
                    "exact_dimensions": group["exact_correct"].mean(),
                }
            )
    return pd.DataFrame(out)
