# LLM labels vs Extractor v1

Scored on the 100 hand-labeled test sentences (`labels/test_set/`) with the scoring from
`notebooks/IR_Extractor_v1.ipynb` (now `src/cafe/accuracy.py`). The LLM's labels from
`labels/llm/test_sentences.csv` stand in for the extractor's tags. Reproduce with
`mise run llm-accuracy`.

- **Atmosphere vs none**: both say the sentence has some dimension, or both say `none`.
- **Exact dimensions**: the set of dimensions matches exactly. Lexicon words are ignored.

| Tagger | Sample | n | Atmosphere vs none | Exact dimensions |
|---|---|---:|---:|---:|
| Extractor v1 | all | 100 | 83% | 65% |
| LLM (Claude Opus 5.5) | all | 100 | **94%** | **87%** |
| Extractor v1 | random | 50 | 82% | 80% |
| LLM | random | 50 | 90% | 90% |
| Extractor v1 | lexicon | 50 | 84% | 50% |
| LLM | lexicon | 50 | 98% | 84% |

The LLM gets 22 sentences right that the extractor gets wrong, and the extractor gets none
right that the LLM gets wrong. The biggest gain is exact dimensions on the lexicon sample
(50% → 84%), where the extractor matches lexicon words that are used in a non-vibe sense.

## Where the LLM does better

### Vibe words missing from the lexicon

The extractor can only find dimensions whose exact lexicon terms appear. The LLM maps
paraphrases onto them:

| Sentence | Gold | LLM | Extractor |
|---|---|---|---|
| Very **cute** gelato place … | aesthetic | aesthetic | none |
| Really **fancy** coffee shop. | character | character: upscale | none |
| **Unique** cafes like this are the reason why Northern Liberties is such a **cool** neighborhood. | character | character: trendy | none |
| I was here with some **business partners** on a Thursday afternoon … | purpose | purpose: meeting | none |
| … headed to find a space to **spend the rest of the afternoon** studying at. | purpose; pace | purpose: studying; pace: linger | purpose |
| The front tables are **Parisian cafe styled** and the back has **leather chairs** and couches. | aesthetic; comfort | aesthetic; comfort | comfort |
| The atmosphere was **warm** and dimly lit … | comfort; light | light; comfort: cozy | light |
| … but was **packed** when I was there so I **took the coffee to go**. | noise_energy; pace; comfort | noise_energy: crowded; pace: takeout; comfort | comfort |
| It's a nice place to hang out **for a while**. | purpose; pace | purpose; pace: linger | purpose |
| I get coffee, a table, good music and **interesting people to watch** … | noise_energy; purpose | noise_energy; purpose: hang out | noise_energy |
| A nice, quiet spot to **stop by and grab** a bite to eat. | noise_energy; pace | noise_energy; pace: grab and go | noise_energy |

### Negation

- "The location at Spruce St Harbor Park **may not be as quiet**, but it is nice to order and
  hang by the river." Both taggers get the dimension (noise_energy). The LLM labels the
  word `quiet`, as the prompt's rule says ("It wasn't busy" → `noise_energy: busy`); the
  human labeler picked `lively`. The word choice doesn't affect either accuracy number.
- "… we **will not** eat there or do takeout from there again." Gold `none`. The extractor
  tags pace from `takeout`; the LLM correctly says `none`.

### Lexicon words used in a non-vibe sense

These are the extractor's false positives, which the LLM avoids:

- "… tiramisu which was very light, **airy**, creamy …" (food texture, not light)
- "… shoved into a tiny Chinese **takeout** container." (packaging, not pace)
- "Always cool inside and when it's super nice they crack the **windows** open." (temperature)
- "It seems like more of an **upscale** burger menu would go more with this hotel." (the menu)
- "… despite the dismissive attitude some **locals** have towards it." (opinion, not crowd)
- "… since I'm **meeting** somebody at CPK, I decided to try this one." (a different restaurant)
- "And even with all the **windows** open … you can roast up there when it's crowded." (heat)

### Sarcasm

None of the 100 test sentences is a clear case of sarcasm, so this test set can't show
whether the LLM handles it. The closest is a rhetorical complaint ("About $5 for each
breakfast sandwich that wasn't cooked right, **took forever**, and came with poor attitudes
and service?"), which the LLM labels `none` per its prompt rule on service speed (see below).
Testing sarcasm would need a handful of targeted sentences added to the test set.

## Where the LLM is still wrong (13 sentences)

- **Service speed as pace (5).** The prompt says service speed is `none` unless it shows
  whether people stay or leave ("The food took forever" → `none`), but the human labels treat
  it as pace: "have to wait a minute", "slow service", "took forever", and "service is quick"
  → `pace: in and out` (twice). This is a disagreement between the prompt and the labeling
  guidelines, not a reading error. Aligning the two would fix most of the LLM's misses.
- **Missed pace: linger (2):** "perfect place to sit down and get work done" and "laptop
  squatters".
- **Missed aesthetic (1):** "quiet and quaint" (gold `aesthetic: vintage`).
- **Other dimension mix-ups (4):** "diverse crowd" → character instead of comfort;
  "locals walking to and fro" → purpose instead of character; "way too hot" missed as
  comfort; "the build up, the tension, the wait" missed as character.
- **One false positive:** "I come here all the time when it's busy and I've never had service
  like what I received today." Gold `none`; the LLM (and extractor) say noise_energy.
