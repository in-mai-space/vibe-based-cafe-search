# Second labeler agreement

A second labeler labeled 30 of the 100 test sentences (`labels/test_set/second_labeler.csv`) from the
sentence text and the labeling guide only, without seeing the test set labels. Scored with the same
two measures as `src/cafe/accuracy.py`. Reproduce with `mise run agreement`.

| Measure | Agreement |
|---|---:|
| Atmosphere vs none | 90% (27/30) |
| Exact dimensions | 77% (23/30) |

## Disagreements (7)

| Sentence | Test set | Second labeler |
|---|---|---|
| "... the upstairs was somewhat dimly lit, ... the room was a little warm, but I was comfortable at the counter by the window." | light; comfort | light; purpose; comfort |
| "The front tables are Parisian cafe styled and the back has leather chairs and couches." | aesthetic; comfort | aesthetic |
| "you guys can take these seats they are ready to sit down for dinner". | none | pace |
| "The decor is bright and airy, so it's the perfect place to sit down and get work done." | aesthetic; light; purpose; pace | light; purpose; pace |
| "Always cool inside and when it's super nice they crack the windows open." | none | comfort |
| "And even with all the windows open, on a hot summer night you can roast up there when it's crowded." | noise_energy | comfort |
| "When we first heard about "Naked Chocolate," my boyfriend and I made the obvious jokes about its name ..." | none | character |

## Where the labeling guide needs to be clearer

- **Temperature (2).** "Always cool inside" and "you can roast up there" are `none` or noise in the test set but
  comfort for the second labeler. The guide should say whether temperature counts as comfort.
- **Seating (2).** Leather chairs and couches are comfort in the test set; the second labeler read them as part
  of the look (aesthetic). "Comfortable at the counter" got purpose from the second labeler. The guide should
  say that seating is comfort, and that it is purpose only when the sentence says what the seat is for.
- **Stories and quotes (2).** A quoted remark from staff ("take these seats") and a joke about the cafe's name
  got pace and character from the second labeler. The guide should say that anecdotes, quotes and names are
  `none` unless they describe the place.
- **Missed dimension (1).** "The decor is bright and airy" has an explicit aesthetic word ("decor") that the
  second labeler skipped. This looks like a slip, not a guide problem.

Most disagreements are about where one dimension ends and another begins, not about whether a sentence
describes the atmosphere at all. That matches the higher atmosphere agreement (90%) than exact agreement (77%).
