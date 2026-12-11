# information-retrieval

## Setup

1. Install mise.

   | OS | Command |
   |---|---|
   | Mac | `brew install mise` |
   | Linux / WSL | `curl https://mise.run \| sh` |
   | Windows | `winget install jdx.mise` |

2. Install Python and uv.

   ```bash
   mise trust && mise install
   ```

3. Install packages and git hooks.

   ```bash
   mise run setup
   ```

4. Download the data into `data/`.

   ```bash
   mise run data
   ```

5. Check the data. It should end with `all 7 checks passed`.

   ```bash
   mise run check-data
   ```

## Commands

| Command | What it does |
|---|---|
| `mise run setup` | Install packages and git hooks |
| `mise run data` | Download the CSVs from the shared Drive into `data/` |
| `mise run check-data` | Check row counts and that IDs link up across files |
| `mise run sample-random-sentences` | Pick 50 random sentences into `labels/test_set/random_sentences.csv` |
| `mise run sample-lexicon-sentences` | Pick 50 sentences containing a lexicon term into `labels/test_set/lexicon_sentences.csv` |
| `mise run check-labels` | Check every sentence has a valid label (random: `comfort; light`; lexicon: `noise_energy: quiet, busy; pace: grab and go` using words from `lexicon.json`; or `none`) |
| `mise run agreement` | Atmosphere-vs-none and exact-dimension agreement between `labels/test_set/second_labeler.csv` and the test set, plus every disagreement |
| `mise run llm-sample` | Write 500 training sentences (none from the test set) and the 100 test sentences into `labels/llm/` |
| `mise run llm-accuracy` | Score Extractor v1 and the LLM labels against the 100 hand-labeled test sentences: atmosphere vs none, and exact dimensions, overall and by sample (see `labels/llm/accuracy.md`) |
| `mise run classifier-accuracy` | Score Extractor v1, the LLM labels and the classifier (trained on the 500 LLM-labeled sentences) on the 100 hand-labeled test sentences (see `labels/classifier/accuracy.md`) |
| `mise run classifier-experiments` | Cross-validate the classifier on the training sentences without the Extractor v1 inputs, at other cutoffs, and on smaller training sets (about a minute) |
| `mise run classifier-cv` | Cross-validate the TF-IDF + logistic regression classifier on the 500 LLM-labeled training sentences: atmosphere vs none, exact dimensions, and how often the tag expansion rule picks the LLM's vibe word |
| `mise run lint` | Find code problems (ruff) |
| `mise run format` | Auto-format code (ruff) |
| `mise run test` | Run tests (pytest) |
| `uv run cafe bm25` | Rank cafes for `eval/queries.tsv` with BM25 and write the top 5 per query to `runs/bm25.run` |
| `uv run cafe bm25 --docs extractor_v2_docs.csv --output runs/bm25_extractor_v2.run --tag bm25-extractor-v2` | BM25 over the Extractor v2 documents (run `mise run extractor-v2` first) |
| `uv run cafe bm25-share` | Popularity fix: rank cafes by the share of their sentences that match the query instead of the total, and write `runs/bm25_share.run` |
| `uv run cafe eval eval/example.qrels runs/bm25.run` | P@5 (grades 1–2 relevant), P@5-strict (grade 2 only) and nDCG@5, per query and on average, for one or more run files |
| `uv run cafe eval eval/qrels.txt runs/*.run > eval/results_a.txt` | Score every system against round 1 + round 2 labels; with more than one run it ends with an all-systems table of the means |
| `uv run cafe judging collect judging/round2/*.xlsx --judged eval/qrels.txt` | Add the round 2 labels to `eval/qrels.txt` |
| `uv run cafe judging sheets` | Pool both runs' top 5 per query, drop cafes already in `eval/example.qrels`, and write one workbook per judge to `judging/` |
| `uv run cafe judging collect judging/*.xlsx` | Read the labels back, add the existing ones, and write `eval/qrels.txt` |
| `uv run cafe classifier predict "The couches by the fireplace are lovely."` | Train the classifier and print each sentence's dimensions and the vibe term Extractor v2 would add |
| `mise run extractor-v2` | Run the classifier on every sentence, keep the atmosphere ones with their vibe terms added, and write one document per cafe to `extractor_v2_docs.csv` |
| `uv run cafe --help` | List all `cafe` CLI commands |
