# Guide

Vibe search for Philadelphia cafes. A user types a vibe ("quiet cafe to work with outlets") and gets the 5 best cafes, ranked from what Yelp reviews say about the atmosphere. We keep only the review sentences that describe the vibe, index them with BM25, and judge the top 5 by hand.

Setup and the full command list are in the [README](README.md).

## Where things are

| Path | What is in it |
|---|---|
| `data/` | Yelp data for 630 Philly cafes: `philly_cafes.csv`, `philly_cafe_reviews.csv`, `philly_cafe_sentences.csv`. Not in git; `mise run data` downloads it. |
| `notebooks/IR_Philadelphia_Cafe_Dataset_Cleaning.ipynb` | Builds `data/` from the Yelp dataset: keeps Philly cafes, drops places like gas stations and grocery stores, splits reviews into sentences. Runs in Colab. |
| `lexicon.json` | Extractor v1's word list: terms for 7 vibe dimensions (noise_energy, aesthetic, purpose, pace, light, character, comfort). |
| `notebooks/IR_Extractor_v1.ipynb` | Extractor v1: tags each sentence with the lexicon, builds one document per cafe from tagged sentences, and scores v1 on the test set. Runs in Colab. |
| `labels/test_set/` | Hand-labeled test set: 50 random sentences and 50 sentences with a lexicon term. |
| `labels/llm/` | 500 training and 100 test sentences labeled by an LLM, and the prompt in `run_info.md`. Training data for the classifier. |
| `src/cafe/` | The `cafe` CLI: data checks (`data.py`), test set sampling and checks (`labels.py`), LLM sheets (`llm_labels.py`), BM25 (`search.py`), judging (`judging.py`), metrics (`evaluate.py`). |
| `eval/queries.tsv` | The 10 test queries. |
| `eval/example.qrels` | 3 hand-judged cafes per query, made before pooling. |
| `runs/` | TREC run files: top 5 per query for each system. |
| `judging/` | One judging workbook per judge. |
| `tests/` | pytest tests for the CLI modules. |

## Pipeline

```
Yelp dataset ──► cleaning notebook ──► data/ (cafes, reviews, sentences)
                                          │
                     ┌────────────────────┴──────────────────┐
                     ▼                                       ▼
            all reviews per cafe                   extractor v1 notebook
                     │                             (keeps vibe sentences)
                     ▼                                       ▼
              runs/bm25.run                     runs/bm25_extractor_v1.run
                     └────────────────────┬──────────────────┘
                                          ▼
                          judging/*.xlsx (pooled top 5, graded 0/1/2)
                                          ▼
                                    eval/qrels.txt
                                          ▼
                              P@5, P@5-strict, nDCG@5
```

## Rerun the results

Do the README setup first. Then:

1. **Get the data.** `mise run data`, then `mise run check-data`. It should end with `all 7 checks passed`.
2. **Test set.** Already labeled in `labels/test_set/`. `mise run check-labels` checks every label is valid.
3. **Extractor v1.** Open `notebooks/IR_Extractor_v1.ipynb` in Colab with `philly_cafe_sentences.csv`, `lexicon.json` and the `labels/` folder in the Drive folder it mounts (`MyDrive/ir-project`). It saves `extractor_v1_docs.csv` (one row per cafe) and prints v1's accuracy on the test set.
4. **Baseline run.** `uv run cafe bm25` ranks cafes on all their reviews and writes `runs/bm25.run`.
5. **Extractor v1 run.** Put `extractor_v1_docs.csv` in the repo root, then:

   ```bash
   uv run cafe bm25 --docs extractor_v1_docs.csv --tag bm25-extractor-v1 --output runs/bm25_extractor_v1.run
   ```

6. **Judging.** `uv run cafe judging sheets` pools both runs' top 5 per query and writes one workbook per judge to `judging/`. Each judge grades their queries (0 not a match, 1 partly, 2 clear match). Then `uv run cafe judging collect judging/*.xlsx` writes `eval/qrels.txt`.
7. **Scores.** `uv run cafe eval eval/qrels.txt runs/bm25.run runs/bm25_extractor_v1.run` prints P@5, P@5-strict and nDCG@5 per query and on average.
8. **Tests.** `mise run test`.

## Not in the repo yet

| Part | Status |
|---|---|
| Second labeler agreement on the test set (`mise run agreement`) | [TBD] open PR |
| Extractor v2 (classifier trained on `labels/llm/`) | [TBD] |
| Popularity fix | [TBD] |
| Final `eval/qrels.txt` and scores | [TBD] after judging |
