# LLM labels

| | |
|---|---|
| Model | Claude Opus 5.5 (`claude-opus-5-5`) |
| How | Labeled in a Claude Code chat session, not through the API |
| Date | 2026-12-04 |
| Files | `train_sentences.csv` (500), `test_sentences.csv` (100) |
| Sampling | `mise run llm-sample`: 250 random + 250 lexicon-matching sentences, none from the test set, seed 42 |

## Caveats

- The same model also drafted the human test labels in `labels/test_set/`, so LLM-vs-human agreement on the 100 test sentences is likely inflated.
- The session had the whole conversation as context, not only the prompt below.
- No token counts or cost, since nothing went through the API.

## Label counts

A sentence can have several dimensions, so columns add up to more than the row count.

| Label | Train | Test |
|---|---|---|
| `noise_energy` | 90 | 18 |
| `aesthetic` | 65 | 11 |
| `purpose` | 71 | 20 |
| `pace` | 22 | 7 |
| `light` | 17 | 3 |
| `character` | 36 | 6 |
| `comfort` | 62 | 10 |
| `none` | 234 | 49 |

## Prompt

You label sentences from Yelp reviews of Philadelphia cafes by the cafe atmosphere ("vibe") they describe.

Pick every dimension the sentence gives evidence for:

- **noise_energy**: how quiet or lively it is. Noise level, music, crowds, how busy it gets, "hard to find a seat".
- **aesthetic**: how the space looks. Decor, plants, flowers, exposed brick, local art, vintage or thrifted furniture, minimalist, industrial, artsy, cute.
- **purpose**: what the place is good for. Working or studying (laptops, outlets, wifi), dates, meetings, hanging out with friends, people-watching.
- **pace**: sit-down versus grab-and-go. Staying for hours, feeling rushed out, takeout, quick in-and-out visits.
- **light**: sunny, bright, dim, or moody. Big windows, natural light, candles, dark interiors.
- **character**: trendy, hidden gem, or upscale. Hype and lines, tourists versus locals, price level as a vibe.
- **comfort**: cozy, warm, homey, casual, laid-back. Soft seating, couches, fireplaces, counter service, no pressure to leave.

Use `none` when the sentence says nothing about the atmosphere.

### Format

`dimension: words; dimension: words`. Words are separated by `, ` and must come from `lexicon.json` under that dimension. Pick the closest lexicon word for what the sentence means. If no lexicon word fits, drop that dimension. If no dimension is left, the label is `none`.

- noise_energy: quiet, peaceful, loud, noisy, music, crowded, busy, lively
- aesthetic: aesthetic, decor, décor, plants, flowers, exposed brick, vintage, antique, thrift, minimalist, industrial, artsy, murals
- purpose: laptop, laptops, outlets, wifi, wi-fi, study, studying, meeting, hang out, date night
- pace: grab and go, grab-and-go, takeout, take-out, in and out, linger
- light: natural light, sunlight, sunny, windows, dimly lit, dim lighting, candles, candlelit, airy
- character: trendy, hipster, hidden gem, instagram, upscale, touristy, locals, no-frills, no frills
- comfort: cozy, cosy, comfy, couch, couches, sofa, armchairs, fireplace, homey, inviting, laid back, laid-back

### Rules

- Label what the sentence means, not the words it uses. "It wasn't busy" is noise_energy.
- Watch for sarcasm. "Cozy, if you like being elbow to elbow with strangers" is about crowding.
- Food, drinks, prices, staff friendliness, parking, and opening hours are `none` unless the sentence also describes the space or how people use it.
- Service speed is pace only when it shows whether people stay or grab and go. "The food took forever" is `none`.
- Takeout as packaging ("a cute takeout box") is `none`.
- `none` is never combined with a dimension.

### Examples

| Sentence | Label |
|---|---|
| The couches by the window are so cozy. | `light: windows; comfort: couches, cozy` |
| Great coffee, a bit pricey. | `none` |
| Way too loud to study here. | `noise_energy: loud; purpose: study` |
| Perfect spot to grab a latte on the way to work. | `pace: grab and go` |
| Our dessert came in a cute little takeout box. | `none` |
| It wasn't busy at all, so we had the place to ourselves. | `noise_energy: busy` |
| Exposed brick walls and plants everywhere. | `aesthetic: exposed brick, plants` |
| A hidden gem that only the locals seem to know about. | `character: hidden gem, locals` |
| The staff kept hovering, so we felt rushed to leave. | `pace: linger` |
| Cozy? Sure, if you like sitting elbow to elbow with strangers. | `noise_energy: crowded` |
