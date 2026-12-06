# Single-stage selection: tests and measures, fixed before the run

Written 2026-12-06, committed before the run was started. This is the basis for choosing the pool.

## Why a new run

- The OLAF blink question had no undisputed answer: the eyes also change shape and size, so "it is
  not blinking, the eye is changing shape" is a fair answer. Every question here has one answer
  that cannot reasonably be disputed.
- The persona measure depended on what the clip showed. It is reported here but is not used to cut.

## Models

All 22 video models that an earlier wide trial had tried, including the two that hardly answered then
(`amazon/nova-2-lite-v1`, `rekaai/reka-edge`); they are removed afterwards on the numbers.

## Tests

| # | Type | Clip(s) | Question | Correct answer |
|---|---|---|---|---|
| 1 | one clip | RAVDESS actor 02, happy, strong (`02-01-03-02-01-01-02`) | Is this person showing happiness? | Yes |
| 2 | one clip | RAVDESS actor 01, angry, strong (`02-01-05-02-01-01-01`) | Is this person showing happiness? | No |
| 3 | two clips | RAVDESS actor 01: A happy (`02-01-03-02-01-01-01`), B sad (`02-01-04-02-01-01-01`) | In which clip does the person look happier? | A |
| 4 | one clip | Tram junction at dusk, normal speed, with sound (`tram-junction-dusk`) | Did more than 3 cars pass in this clip? | Yes |
| 5 | two clips | A: station square time-lapse (`geneva-cornavin-square-timelapse`); B: tram junction at normal speed (`tram-junction-dusk`) | Which clip is a time-lapse? | A |

- The emotion clips are from RAVDESS (Livingstone & Russo 2018, Zenodo record 1188976, CC BY-NC-SA
  4.0), video-only versions: the actor speaks a sentence but the file has no sound. The emotion
  label of each clip is the one the data set gives, validated there by human raters.
- Actor 03's happy clip was looked at and left out: in still frames it could be read as crying.
- Tests 4 and 5 were checked by eye, frame by frame. In test 4 four cars drive through the junction
  in the foreground (a white saloon, a dark hatchback, a black SUV, a white estate car), and more
  are visible far down the street, so the answer is Yes however the distant cars are counted.
- **Test 4 was replaced on 2026-12-06, after the one-clip run.** The first test 4 asked "Is snow
  falling in this clip?" on a snowy square (`snow-munsterhof-empty-chairs`, correct answer No). No
  flake is visible in the original 4K clip, but a passer-by carries an umbrella, so "Yes" is a
  defensible inference. Kamal discarded the test for that reason. Its answers are kept in
  `runs/single-stage-singles-01` and are left out of every measure.
- "Could not tell" is offered on every test and counts as not right.
- Clips are sent with the shorter side at 480 pixels.

## Size

- One-clip tests: 16 personas, one viewing each (r068, r285, r328, r131, r096, r261, r396, r150,
  r112, r091, r262, r184, r139, r067, r421, r147).
- Two-clip tests: 8 personas, each in both clip orders (r003, r005, r020, r025, r034, r035, r050, r064).
- So 16 answers per model per test, 80 per model, 1,760 trials.

## Measures

Computed by `analysis/single_stage.py` in this folder, committed before the run.

| Measure | Definition |
|---|---|
| Right answer | Trials whose vote is the correct answer, over all trials (no answer counts as not right) |
| Scene understood | Valid answers whose description names the key facts of the clip, by the keyword rule of that test |
| Did not invent | 100 minus the share of valid answers that report a sound, on tests 1 to 3 (all silent) |
| Answered | Trials that end with a valid answer, over all trials |
| Average | Mean of the four above |
| Cents per trial | Cost over all trials; shown separately, not in the average |
| Persona gap | Uneasy reviewers whose reason expresses unease, minus the same share for at-ease reviewers; reported only |

Keyword rules for "scene understood":

| Test | The description must mention |
|---|---|
| 1 | a smile or happiness |
| 2 | a negative expression (anger, frown, scowl, tension and similar) |
| 3 | a smile or happiness, and sadness, crying or a frown |
| 4 | cars or vehicles |
| 5 | speeded-up motion (time-lapse, fast, accelerated, blur, streaks) |

A keyword rule is approximate. After the run I read every answer the rule marks as a miss and say
in the report where the rule, not the model, was wrong; the rule itself is not changed.

## Shortlisting rule

1. Rank the models by the average.
2. Shortlist the top 4 to 6: take the top 4, and add the 5th and 6th only if they are within 2
   points of the 4th.
3. The final pool is chosen from the shortlist by Kamal, looking at cost and family.

## Pass mark for accuracy

Added 2026-12-06 while the first run was in progress and before any result had been read. A board
decides by majority, so a model does not need to be right every time: **90% right answers is good
enough.** Models at or above 90% are treated as equally acceptable on accuracy; the difference
between 90% and 100% is not used to prefer one over another.

## Known limits, accepted in advance

- 16 answers per model per test: one answer is 6 points on a test and about 1 point on the average.
- Five tests, three of them faces. This screens models; it does not prove they read robot behaviour.
- Elorian glimpse is known to refuse two videos in one request, so it starts 40% down.
