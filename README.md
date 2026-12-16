# Vibe search for Philadelphia cafes

Search 630 Philadelphia cafes (92,640 Yelp reviews) with natural language queries like "quiet cafe to work with outlets". Each cafe is represented by its reviews and returned in a ranked list.

## What we did

### B: lexicon, Extractor v1, BM25 baseline

1. **Collection.** We filtered the Yelp Open Dataset to Philadelphia businesses in Cafes, Coffee & Tea, and Tea Rooms, then split the reviews into sentences. See `notebooks/IR_Philadelphia_Cafe_Dataset_Cleaning.ipynb`.
2. **Mood lexicon.** We built 67 vibe terms grouped into 7 dimensions: noise_energy, aesthetic, purpose, pace, light, character, comfort. See `lexicon.json`.
3. **Extractor v1.** A sentence gets a dimension if it contains a lexicon term from that dimension. Each cafe's tagged sentences become its document. See `notebooks/IR_Extractor_v1.ipynb`.
4. **Test set.** We hand-labeled 100 sentences: 50 random and 50 containing a lexicon term. See `labels/test_set/random_sentences.csv` and `labels/test_set/lexicon_sentences.csv`. Extractor v1 gets 83% right on atmosphere vs none and 65% on the exact dimensions.
5. **Queries and judgments.** We wrote 10 queries with narratives (`eval/queries.tsv`) and judged the top 5 cafes from each system on a 0 to 2 scale. The judge workbooks are in `judging/`, and all labels are in `eval/qrels.txt`.
6. **Search.** We ranked cafes with BM25 over all reviews (`runs/bm25.run`) and over Extractor v1 sentences only (`runs/bm25_extractor_v1.run`).

### B+: LLM labels and judge agreement

1. **LLM labels.** Claude Opus 5.5 labeled 500 new sentences plus the 100 test sentences, using the prompt in `labels/llm/run_info.md`. See `labels/llm/train_sentences.csv` and `labels/llm/test_sentences.csv`.
2. **LLM check.** The LLM gets 94% on atmosphere vs none and 87% on exact dimensions, against 83% and 65% for Extractor v1. See `labels/llm/accuracy.md`.
3. **Judge agreement.** A second team member labeled 30 test sentences without seeing our labels. We agree on 90% for atmosphere vs none and 77% for exact dimensions. See `labels/test_set/agreement.md`.

### A-: classifier

1. **Classifier.** TF-IDF with logistic regression, trained on the 500 LLM-labeled sentences. See `src/cafe/classifier.py`.
2. **Comparison.** On the 100 test sentences:

   | Tagger | Atmosphere vs none | Exact dimensions |
   |---|---:|---:|
   | Extractor v1 | 83% | 65% |
   | LLM | 94% | 87% |
   | Classifier | 85% | 67% |

   See `labels/classifier/accuracy.md`.

### A: Extractor v2, popularity fix, error analysis

1. **Extractor v2.** The classifier tags every sentence in the collection. We keep the atmosphere sentences, add each one's predicted vibe terms to its text, and rank cafes with BM25. See `src/cafe/extractor_v2.py` and `runs/bm25_extractor_v2.run`.
2. **Popularity fix.** Cafes are scored by the share of their sentences that match the query, not the total, so cafes with thousands of reviews do not win every query. See `share_search` in `src/cafe/search.py` and `runs/bm25_share.run`.
3. **Results.** Every system against all judgments (`eval/results_a.txt`):

   | System | P@5 | P@5-strict | nDCG@5 |
   |---|---:|---:|---:|
   | BM25, all reviews | 0.860 | 0.500 | 0.702 |
   | BM25, Extractor v1 | 0.760 | 0.500 | 0.604 |
   | BM25, Extractor v2 | 0.740 | 0.440 | 0.586 |
   | Popularity fix | 0.780 | 0.480 | 0.641 |

   P@5 counts grade 1 or 2 as relevant. P@5-strict counts grade 2 only.
4. **Error analysis.** For the 3 worst queries (8, 2, 9), we explain why non-relevant cafes ranked highly: ambiguous words, sarcasm and stance, popular cafes, and old reviews of closed places. See `eval/error_analysis.md`.

## How to reproduce it

### Setup

1. Install mise.

   | OS | Command |
   |---|---|
   | Mac | `brew install mise` |
   | Linux / WSL | `curl https://mise.run \| sh` |
   | Windows | `winget install jdx.mise` |

2. Install Python, uv, packages and git hooks.

   ```bash
   mise trust && mise install
   mise run setup
   ```

3. Download the data into `data/` and check it. The check should end with `all 7 checks passed`.

   ```bash
   mise run data
   mise run check-data
   ```

4. Run the tests.

   ```bash
   mise run test
   ```

### Rerun each step

Each command rewrites the file it names, so `git diff` shows whether you got the same result.

| Step | Command | Output |
|---|---|---|
| Collection | Run `notebooks/IR_Philadelphia_Cafe_Dataset_Cleaning.ipynb` in Google Colab | CSVs in the shared Drive (what `mise run data` downloads) |
| Sample the test set | `mise run sample-random-sentences`, `mise run sample-lexicon-sentences` | `labels/test_set/*_sentences.csv` (refuses if the file exists) |
| Check the hand labels | `mise run check-labels` | prints problems, if any |
| Extractor v1 | Run `notebooks/IR_Extractor_v1.ipynb` in Google Colab, then download `extractor_v1_docs.csv` from Drive into the repo root | `extractor_v1_docs.csv` |
| BM25 baseline | `uv run cafe bm25` | `runs/bm25.run` |
| BM25 over Extractor v1 | `uv run cafe bm25 --docs extractor_v1_docs.csv --output runs/bm25_extractor_v1.run --tag bm25-extractor-v1` | `runs/bm25_extractor_v1.run` |
| Judging sheets | `uv run cafe judging sheets` | one workbook per judge in `judging/` |
| Read judgments back | `uv run cafe judging collect judging/*.xlsx`, then `uv run cafe judging collect judging/round2/*.xlsx --judged eval/qrels.txt` | `eval/qrels.txt` |
| Sample sentences for the LLM | `mise run llm-sample` | `labels/llm/*_sentences.csv` (refuses if the file exists) |
| LLM labels | Give Claude the prompt in `labels/llm/run_info.md` with the sentence sheets | the `label` column in `labels/llm/*_sentences.csv` |
| LLM vs Extractor v1 | `mise run llm-accuracy` | prints the table in `labels/llm/accuracy.md` |
| Judge agreement | `mise run agreement` | prints the numbers in `labels/test_set/agreement.md` |
| Classifier comparison | `mise run classifier-accuracy` | prints the table in `labels/classifier/accuracy.md` |
| Classifier cross-validation | `mise run classifier-cv`, `mise run classifier-experiments` | prints scores |
| Try the classifier | `uv run cafe classifier predict "The couches by the fireplace are lovely."` | prints dimensions and vibe terms |
| Extractor v2 | `mise run extractor-v2` | `extractor_v2_docs.csv` |
| BM25 over Extractor v2 | `uv run cafe bm25 --docs extractor_v2_docs.csv --output runs/bm25_extractor_v2.run --tag bm25-extractor-v2` | `runs/bm25_extractor_v2.run` |
| Popularity fix | `uv run cafe bm25-share` | `runs/bm25_share.run` |
| Score the B systems on round 1 judgments | `uv run cafe judging collect judging/*.xlsx --output qrels_round1.txt`, then `uv run cafe eval qrels_round1.txt runs/bm25.run runs/bm25_extractor_v1.run` | the numbers in `eval/results_b.txt` |
| Score every system | `uv run cafe eval eval/qrels.txt runs/*.run > eval/results_a.txt` | `eval/results_a.txt` |

The sampling steps will not overwrite the labeled files. Delete or move a file first to sample it again.

### Other commands

| Command | What it does |
|---|---|
| `mise run lint` | Find code problems (ruff) |
| `mise run format` | Auto-format code (ruff) |
| `uv run cafe --help` | List all `cafe` CLI commands |
