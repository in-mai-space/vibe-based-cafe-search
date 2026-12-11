# Error analysis

We used the three queries where every system scored lowest in `eval/results_a.txt`:

| Query | Text | Best P@5 |
|---|---|---:|
| 2 | cafes to be performative | 1.0 (Extractor v1/v2), but 0.6 for BM25 and share |
| 8 | vintage cafe with interesting traditional drinks | 0.4 |
| 9 | artsy liberal boho cafes to get matcha and hang out | 0.8 (BM25), 0.4 for the rest |

We looked at every cafe labeled 0 that made a system's top 5: 27 slots, 19 different cafes. For
each one we found which query terms carried its BM25 score (by scoring each stemmed term on
its own against the indexed text), read the sentences that matched, and compared them with the
judge's evidence.

## Causes

| Cause | Slots | Where it happens |
|---|---:|---|
| Ambiguous terms: the word appears, but with a different meaning | 12 | Q2 BM25, Q8 BM25 / v1 / v2 |
| Filler query words and cafe names (`cafe`, `get`, `out`) | 4 | Q2 and Q9 share |
| The query word describes food, not the place | 7 | Q9 v1 / v2 / share |
| A generic term dominates the share score | 3 | Q8 share |
| Partial match on a multi-part query | 1 | Q9 BM25 |

We didn't find sarcasm or old reviews behind any of these failures. Every 0 we traced was
matched on text that means what it says. The text just meant something other than what the
query was after.

### 1. Ambiguous terms (12 slots)

The query word appears in the reviews, but it describes something else:

- **Q2 `perform`.** "Performative" appears in **no** review sentence. The stem `perform`
  matches 127 sentences, all about live shows or job performance. MilkBoy is a bar and music
  venue: "If you go in the evenings, they typically have a band performing upstairs." Starbucks
  matched on complaints: "This Starbucks consistently under-performs in customer service."
- **Q8 `traditional`.** It matches traditional food rather than traditional drinks:
  "Undoubtedly the best traditional dim sum place in Ctown Philly" (Nom Wah), "Their
  traditional cannoli are delicious" (La Bella Dolce Italia) and "made on premises using a
  traditional oven" (Georgian Bread Cuisine).
- **Q8 `vintage` / `interesting`.** "Vintage" describes candy and decor at shops that aren't
  cafes: "classic vintage candy" (The Franklin Fountain) and "vintage (like 1900s) options
  abound" (Shane Confectionery, a candy shop). At Hot Potato Cafe it's "I also bought a vintage
  T-shirt." "Interesting" scores on any menu or experience: "pretty interesting menu" and "an
  interesting experience" (N2 Sweet Cafe, which uses liquid nitrogen).

Popularity makes this worse. The Franklin Fountain has 2,100 reviews, so even a small share of
off-topic "vintage" mentions (79 sentences) is enough for it to rank 2nd for BM25 and 3rd for
Extractor v1. Nom Wah (426 reviews) gets in through 43 "traditional dim sum" sentences.

The extractors keep only atmosphere sentences, but sentences like "the vintage 1900s style
room" really are about atmosphere, so they stay. Extractor v2 also doesn't help: its added vibe
words don't separate "traditional dim sum" from "traditional drinks".

### 2. Filler query words and cafe names (4 slots)

The share run counts a sentence as matching if it contains **any** query term, and
`cafe`, `get` and `out` aren't in the stopword list. Reviewers keep repeating a cafe's name, so
cafes called "… Cafe" get a large share from the word `cafe` alone. All 5 of the share run's top
results for Q2 and all 5 for Q9 have "Cafe" in the name, compared with 194 of the 630 cafes
overall.

- Lombard Cafe (Q2, Q9) and Green Line Cafe (Q2) matched only on `cafe`: "Such a great little
  cafe in a big city!", "I'm really glad to see that Green Line Cafe has branched out…". Both
  are small grab-and-go counters, and the judges wrote "without really anywhere to sit" and
  "a tiny hole-in-the-wall place".
- For Q9, Lombard Cafe and Cafe Clave have no `matcha`, `artsy`, `boho` or `liberal` sentences.
  They matched on "But often they are **out** of basics" and "But then I **get** to work". The
  judge's note on Cafe Clave says why it doesn't fit: "more of a working atmosphere than a
  'soft conversation' place".

### 3. The query word describes food, not the place (7 slots)

For Q9, `matcha` was the term that mattered most. Dessert shops use it as a flavor, and they
mention it far more than cafes that serve matcha drinks:

- A La Mousse: 614 sentences mention matcha ("The matcha mousse cake with matcha ice cream
  was excellent"). The judge's note: "Good selections of desserts".
- T cafe: "The matcha earl grey mousse was fantastic" ("best dessert place").
- T-Swirl Crêpe: "I ended up going with the matcha azuki bean" ("I need a crêpe at least once
  a week").

Extractor v1 and v2 rank these first through third for Q9. The extractors drop sentences that
aren't about atmosphere, but `artsy`, `boho` and `liberal` are rare (12 sentences say "boho";
"bohemian" appears 31 times but doesn't stem to `boho`). `matcha` is left as the only term
with weight, so it decides the ranking.

### 4. A generic term dominates the share score (3 slots)

For Q8, boba shops have the highest share of matching sentences, because almost every review
mentions their **drinks**: Ding Tea (49 of 245 sentences, all `drink`), Mr Wish (128 of 131
matches are `drink`) and BAMBU (243 of 255). Share has no IDF, so a common word counts as much
as a rare one like `vintage`. The share fix solves popularity bias but brings back this
problem.

### 5. Partial match on a multi-part query (1 slot)

For Q9, Soy Cafe (BM25) really does sound artsy and liberal, and that's where most of its score
came from. The judge marked it 0 because it is "noisy and next to their garbage", which fails
the "hang out" part. BM25 adds up the terms, so strong matches on half the query can make up
for missing the other half.

## What this means

- **Vocabulary mismatch is the main problem for vibe queries.** "Performative" never
  appears, and "boho" and "bohemian" don't stem to the same word. Query expansion or an
  embedding model would help more than retuning BM25.
- **Word meaning matters more than how often a word appears.** Even after filtering, the
  extractors keep "traditional dim sum" and "vintage candy". Yelp's categories can't catch
  these places: all 19 failing cafes are tagged "Coffee & Tea" or "Cafes", including the candy
  shop, the ice cream parlor and the dim sum restaurant. Telling a cafe from a dessert shop
  would take a classifier trained on the review text.
- **The share fix needs a stopword list and term weights.** Matching on any term lets
  `cafe`, `get`, `out` and `drink` decide the ranking. Weighting matches by IDF, or requiring
  a match on the rarest term, would remove 7 of its 8 failing slots on these queries (all but
  T cafe, which really does mention matcha).
