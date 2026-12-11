# Error analysis

System: plain BM25 over all of a cafe's reviews joined together (`runs/bm25.run`). It is the best run on `eval/qrels.txt` (mean P@5 0.86, nDCG@5 0.73), so its mistakes are the ones that matter most.

Queries picked: the three with the lowest nDCG@5 for this run.

| Query | Text | P@5 | P@5-strict | nDCG@5 |
|---|---|---|---|---|
| 8 | vintage cafe with interesting traditional drinks | 0.40 | 0.20 | 0.28 |
| 2 | cafes to be performative | 0.60 | 0.20 | 0.47 |
| 9 | artsy liberal boho cafes to get matcha and hang out | 0.80 | 0.20 | 0.61 |

For each cafe in the top 5, the score is split by query term, so we can see which words pushed it up. Terms are stemmed, so "vintage" is `vintag` and "performative" is `perform`. `df` is how many of the 630 cafes contain the term. The median cafe document has 4,378 tokens.

## Query 8: vintage cafe with interesting traditional drinks

| Rank | Cafe | Grade | Tokens | vintag | cafe | interest | tradit | drink | Total |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Shane Confectionery | 0 | 12,438 | 1.71 | 0.17 | 0.13 | 0.63 | 0.07 | 2.71 |
| 2 | The Franklin Fountain | 0 | 140,050 | 1.58 | 0.01 | 0.29 | 0.61 | 0.06 | 2.55 |
| 3 | The Random Tea Room & Curiosity Shop | 2 | 12,481 | 1.19 | 0.13 | 0.33 | 0.61 | 0.07 | 2.33 |
| 4 | Philly Chocolate | 1 | 2,146 | 1.18 | 0.17 | 0.23 | 0.60 | 0.07 | 2.25 |
| 5 | Hot Potato Cafe | 0 | 2,748 | 1.13 | 0.17 | 0.30 | 0.64 | 0.00 | 2.24 |

Document frequency: vintag 93, cafe 523, interest 435, tradit 286, drink 588.

The whole ranking is decided by "vintage". "Drinks" is in 588 of 630 cafes, so it adds almost nothing (0.07 at most). The words that say what the user wants to drink carry no weight, and the system ranks on decor alone.

- **Shane Confectionery (rank 1).** A candy and chocolate shop. "Vintage" appears 16 times, always about the shop: "The shop feels incredibly vintage", "It even had the vintage cash register". "Tradition" is about family visits: "Shane's has been a tradition in my family for countless generations". The cafe is a small counter "in the back". The text is true, but it describes a vintage store, not a vintage cafe with drinks.
- **The Franklin Fountain (rank 2).** An ice cream parlor with 2,062 reviews and the longest document in the collection (140,050 tokens, 32 times the median). "Vintage" appears 80 times and "traditional" 55 times, almost all about the decor and ice cream flavors: "Super cute vintage ice cream shop", "traditional staples such as vanilla and strawberry". "Cafe" appears once. BM25 normalizes for length, but term frequency saturates, so 80 mentions still beat a short document with a few. A very popular place piles up enough of every common word to rank.
- **Hot Potato Cafe (rank 5).** A baked potato restaurant, now closed. Every query word matched in an unrelated sense: "I also bought a vintage T-shirt", "had any interest in being interviewed by Gordan Ramsay", "The traditional potato had no butter on it". "Drink" never appears. All its matching sentences are from 2009 to 2011, and its last review is from July 2011.

## Query 2: cafes to be performative

| Rank | Cafe | Grade | Tokens | cafe | perform | Total |
|---|---|---|---|---|---|---|
| 1 | Crossroads Coffee House | 1 | 5,651 | 0.17 | 1.81 | 1.98 |
| 2 | Green Soul | 1 | 7,000 | 0.14 | 1.67 | 1.81 |
| 3 | MilkBoy | 0 | 26,690 | 0.13 | 1.68 | 1.81 |
| 4 | Starbucks (one of 30 branches) | 0 | 2,800 | 0.00 | 1.53 | 1.53 |
| 5 | RIM Cafe | 2 | 22,241 | 0.18 | 1.30 | 1.48 |

Document frequency: cafe 523, perform 79.

The query means a place to be seen: aesthetic, photogenic, a bit of a show. Stemming turns "performative" into `perform`, which also matches "performer", "performance" and "performs". So the query becomes "a cafe where someone performs", and "cafe" is too common to help.

- **MilkBoy (rank 3).** A bar and music venue. Every match is about bands: "local bands who perform here", "the room is just too narrow to provide a decent performance space". It is a strong match for live music and a poor match for the query.
- **Starbucks (rank 4).** Only 2 sentences match, both from 1-star reviews in 2016: "This Starbucks consistently under-performs in customer service" and "see just how bad this place is performing". The word is used about service quality, in a complaint. The document is short (2,800 tokens), so length normalization lifts those 2 hits, and "cafe" never appears at all.
- The relevant cafes got there partly by luck. RIM Cafe (grade 2) matched because its owner's chocolate making is "truly a performance". That is close to the real meaning, but it matched the same word for a different reason.

## Query 9: artsy liberal boho cafes to get matcha and hang out

| Rank | Cafe | Grade | Tokens | artsi | liber | boho | cafe | get | matcha | hang | out | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Elixr Coffee Roasters | 1 | 47,853 | 1.19 | 0.43 | 1.03 | 0.17 | 0.00 | 1.24 | 0.42 | 0.00 | 4.48 |
| 2 | Franny Lou's Porch | 2 | 3,690 | 1.31 | 0.00 | 2.27 | 0.18 | 0.00 | 0.00 | 0.34 | 0.00 | 4.10 |
| 3 | Soy Cafe | 0 | 19,858 | 1.63 | 0.81 | 0.00 | 0.18 | 0.00 | 0.75 | 0.37 | 0.00 | 3.74 |
| 4 | Plenty Café (1710 E Passyunk Ave) | 1 | 13,518 | 0.80 | 1.01 | 1.39 | 0.18 | 0.00 | 0.00 | 0.32 | 0.00 | 3.70 |
| 5 | Happily Ever After | 1 | 19,788 | 1.42 | 0.81 | 0.00 | 0.18 | 0.00 | 0.39 | 0.41 | 0.00 | 3.21 |

Document frequency: artsi 59, liber 32, boho 10, cafe 523, get 629, matcha 152, hang 390, out 630.

"Get" and "out" are in nearly every cafe, so they score 0. "Hang out" is split into two words, and only "hang" counts, which also matches "fruit flies hanging around my table". The rare words (boho, liberal, artsy) decide the ranking, and "liberal" is the least reliable of them:

- Plenty Café: "It is used sparingly yet liberally at the same time" (about seasoning).
- Happily Ever After: "Thank God the drive-by liberal media hasn't shut down this freedom-loving haunt yet." (The reviewer is praising the place for not being liberal.)
- Elixr: "I don't care if you are liberal, so long as you don't throw it in my face" (a complaint).

BM25 counts the word the same way whether the review agrees, disagrees, or uses another meaning.

- **Soy Cafe (rank 3, the only grade 0).** Its matching text looks on topic: "Pretty and contrasting, artsy flair", "the green tea is true matcha", "a more private room to hang out in", "The art on the walls changes now and again, by local artists". Its "liberal" hit is about the wifi password, "a liberal sentiment I have always come to enjoy". The system matched it for the right reasons, so this is a case where the reviews and the judge disagree, not a matching error. One possible cause is age: most of its matching sentences are from 2008 to 2017, so they may describe a place that has since changed.

## Causes, grouped

| Cause | What happens | Cases |
|---|---|---|
| Ambiguous terms and stemming | A query word matches a different sense of the word, or the stemmer merges words with different meanings | Q2 "performative" to "perform" (MilkBoy, Starbucks); Q8 "interest", "traditional", "vintage T-shirt" (Hot Potato Cafe); Q9 "liberally", "fruit flies hanging" |
| Stance and sarcasm | The word appears in a negative or opposing review and still counts as a match | Q2 Starbucks "under-performs"; Q9 "drive-by liberal media", "I don't care if you are liberal" |
| Common words carry the meaning | The word that says what the user wants is in almost every cafe, so its score is near 0 and the rare word wins alone | Q8 "drinks" (588 of 630 cafes); Q9 "get", "out", "cafe"; Q2 "cafe" |
| Right word, wrong subject | The word describes the place, but not the kind of place asked for | Q8 Shane Confectionery (vintage candy store), Franklin Fountain (vintage ice cream parlor) |
| Popularity and length | Cafes with thousands of reviews collect enough mentions of any word to rank | Q8 Franklin Fountain (2,062 reviews, 140,050 tokens) |
| Old and closed places | Matches come from reviews that are a decade old, for places that have closed | Q8 Hot Potato Cafe (closed, reviews end 2011) |
| Query words as a bag | Phrases are split, so "hang out" and "traditional drinks" lose their meaning | Q9 "hang out"; Q8 "traditional drinks" |
| Judge vs text | The indexed text supports the match but the judge said no | Q9 Soy Cafe |

## What this suggests

- Most errors come from matching single words with no sense of meaning or stance. A model that reads whole sentences would catch "under-performs" and "liberally".
- The popularity fix (`bm25-share`) targets the Franklin Fountain kind of error, but it cannot be judged yet: only 2 of its 50 results are in `eval/qrels.txt`.
- Filtering closed cafes, or weighting recent reviews more, would remove cases like Hot Potato Cafe.
