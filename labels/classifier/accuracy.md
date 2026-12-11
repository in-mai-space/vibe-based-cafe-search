# Extractor v1 vs LLM vs classifier

All three taggers scored on the 100 hand-labeled test sentences (`labels/test_set/`) with the
same code (`src/cafe/accuracy.py`). The classifier is the TF-IDF + logistic regression model
from `src/cafe/classifier.py`, trained on the 500 LLM-labeled training sentences only (none of
the 100 test sentences). Reproduce with `mise run classifier-accuracy`.

- **Atmosphere vs none**: both say the sentence has some dimension, or both say `none`.
- **Exact dimensions**: the set of dimensions matches exactly. Lexicon words are ignored.

| Tagger | Sample | n | Atmosphere vs none | Exact dimensions |
|---|---|---:|---:|---:|
| Extractor v1 | all | 100 | 83% | 65% |
| LLM (Claude Opus 5.5) | all | 100 | **94%** | **87%** |
| Classifier | all | 100 | 85% | 67% |
| Extractor v1 | random | 50 | 82% | 80% |
| LLM | random | 50 | 90% | 90% |
| Classifier | random | 50 | 82% | 80% |
| Extractor v1 | lexicon | 50 | 84% | 50% |
| LLM | lexicon | 50 | 98% | 84% |
| Classifier | lexicon | 50 | 88% | 54% |

## What the cheaper method gives up

The classifier learns from the LLM, so the LLM's numbers are its ceiling. On the test set it
gives up **9 points** of atmosphere vs none (94% → 85%) and **20 points** of exact dimensions
(87% → 67%), keeping only 2 of the LLM's 22-point exact-dimension gain over Extractor v1.
The LLM gets 21 sentences right that the classifier gets wrong; the classifier gets 1 right
that the LLM gets wrong ("… many **locals** walking to and fro …", gold `character;
noise_energy`, where the LLM said purpose).

Cross-validation on the training sentences (`mise run classifier-cv`) gives 87% and 74%, so
the classifier agrees with its teacher more on the LLM's own labels than it agrees with the
human labels here, as expected.

## The classifier mostly reproduces Extractor v1

The classifier's dimensions match Extractor v1's exactly on **98 of 100** test sentences. The
model gets Extractor v1's lexicon tags as features (`VibeClassifier.with_lexicon`), one yes/no
input per dimension, and for most dimensions it weights that input two to three times more than
any single word:

| Dimension | Weight on "Extractor v1 tagged this" | Largest word weights |
|---|---:|---|
| comfort | 7.8 | atmosphere 2.6, warming 2.1 |
| light | 7.1 | lit 2.5, room is 2.4 |
| character | 6.7 | little neighborhood 2.3, hidden 2.2 |
| purpose | 6.5 | work 3.6, group 2.6 |
| noise_energy | 6.4 | moms 2.1, sleeping babies 2.1 |
| aesthetic | 5.7 | cute 5.0, adorable 2.7 |
| pace | 3.0 | stay 2.6, fast 2.6 |

So it inherits Extractor v1's two kinds of error:

- **Vibe words missing from the lexicon** are still missed: "Very **cute** gelato place",
  "Really **fancy** coffee shop", "**Unique** cafes … **cool** neighborhood", "**business
  partners**", "**packed** … **took the coffee to go**", "hang out **for a while**". The LLM
  gets all of these.
- **Lexicon words used in a non-vibe sense** are still tagged: "very light, **airy**, creamy"
  tiramisu, "crack the **windows** open", "an **upscale** burger menu", "**meeting** somebody at
  CPK". The LLM avoids all of these.

The two sentences where it differs from Extractor v1 are both fixes, and both are the word
`takeout`: "we will not eat there or do **takeout** from there again" and "a tiny Chinese
**takeout** container" (gold `none`, Extractor v1 `pace`). Here the training data taught it
that `takeout` alone is not enough for pace.

### Why a learned word like "cute" isn't enough

The classifier did learn "cute" as an aesthetic word: it appears in 11 training sentences and
the LLM labeled all 11 aesthetic. But a word's weight is multiplied by its TF-IDF value, which
is normalized per sentence and so shrinks as the sentence gets longer, while the Extractor v1
input is always a full 1. For aesthetic, the model starts at −3.18 (about 4%) and needs a score
above +0.85 to pass the 70% cutoff:

| Sentence | TF-IDF of "cute" | "cute" adds | Total score | Probability |
|---|---:|---:|---:|---:|
| Very cute gelato place with lots of options and other menu items like coffee. | 0.20 | +1.01 | −1.05 | 26% |
| Such a cute cafe. | 0.45 | +2.23 | +0.49 | 62% |

Both come out `none`. A lexicon match alone (+5.7 for aesthetic) nearly decides the answer;
a word outside the lexicon almost never can.

## Takeaway

On this test set the classifier is a small improvement on Extractor v1 (+2 points on both
measures, all from the lexicon sample), not a cheap stand-in for the LLM. Its settings are not
the cause. We checked each option with 5-fold cross-validation on the 500 training sentences,
scored against the LLM's labels, without touching the test set (reproduce with
`mise run classifier-experiments`):

- **Dropping the Extractor v1 inputs** makes it much worse: atmosphere vs none falls from 87%
  to 62% and exact dimensions from 74% to 56%. With 500 examples the words alone carry too
  little signal, so relying on the lexicon is the right call for this model.
- **Lowering the cutoff** catches more words like "cute" but adds more wrong dimensions than
  right ones: exact dimensions falls from 74% at 0.7 to 72% at 0.5 and 66% at 0.3. The current
  cutoff is about the best.
- **More training data** of the same kind barely helps: on random subsets of the training
  sentences, exact dimensions is 72% with 100 sentences and 73–74% from 200 to 500. With more
  data the model agrees with Extractor v1 more often (91% → 97%), not less.

The limit is the kind of model. A bag-of-words classifier can only learn a paraphrase like
"cute" or "packed" from many sentences containing that exact word, and the lexicon already
covers the common ones. Trained on LLM labels, it converges back to the lexicon it was given.
A model that represents meaning, such as one built on sentence embeddings, could generalize
from "charming" to "cute" without dozens of examples; that is future work. The lexicon stays
fixed: its misses were found on the test set, so changing it now would tune to the test set,
and the test set, LLM labels, classifier, Extractor v1 and v2 documents, runs and qrels were
all built on it.
