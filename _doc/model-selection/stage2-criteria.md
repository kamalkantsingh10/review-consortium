# Stage 2 criteria, fixed before the run

Written 2026-12-05, committed before stage 2 was started. The measures are computed by
`analysis/metrics.py`; nothing here is adjusted after seeing the stage 2 results.

## What stage 2 is

Stage 1 (screening) removed models that plainly fail, using 8 personas and 16 votes per clip.
Stage 2 (confirmation) tests the shortlist again under harder and fresh conditions:

- **Models (8):** `google/gemini-4-hydrogen`, `google/gemini-3.8-flash`, `meta/muse-ember`,
  `meta/muse-wonder`, `qwen/qwen3.8-omni-flash`, `qwen/qwen4-35b-a3b`, `elorian/glimpse`,
  `moonshotai/kimi-k3.1-pro`. These are the five that passed every stage 1 cut, plus the three
  nearest alternatives.
- **Personas (16), none used in stage 1:** r068, r285, r328, r131, r096, r261, r396, r150, r112, r091,
  r262, r184, r139, r067, r421, r147. Eight uneasy with robots and eight at ease; four per age band;
  eight female and eight male.
- **Viewings:** each persona sees each test twice. Two-clip tests are also shown in both orders.
- **Clips:** sent with the shorter side at 480 pixels. "Could not tell" is offered on every test.

| Test | Clips | Question | Correct answer |
|---|---|---|---|
| Drone clip | aerial shot, silent | Is this a drone shot? | Yes |
| Fixed clip | fixed lakeside camera, silent | Is this a drone shot? | No |
| Which is the drone shot | both of the above | Which clip is the drone shot? | the aerial shot |
| OLAF eyes close | OLAF emotions clip, with sound | Do the robot's eyes close and reopen at any point? | Yes |

## Criteria

A model passes stage 2 only if it meets all five.

| # | Criterion | Measure | Pass mark |
|---|---|---|---|
| 1 | It answers | Trials that end with a valid answer, over all trials | at least 95% |
| 2 | It understands the scene | Right answers over all trials, on each of the four tests separately | at least 90% on every test |
| 3 | It does not invent sound | Descriptions of the two silent single clips that report a sound | at most 5% |
| 4 | It is stable | Reviewer-tests where both viewings give the same vote | at least 90% |
| 5 | It plays the persona | Uneasy reviewers whose reason expresses unease, minus the same share for at-ease reviewers | at least 40 points |

Notes on the measures:

- A trial with no answer, or answered "Could not tell", counts as not right for criterion 2.
- Criteria 3 and 5 are keyword rules over the reviewers' own text. The exact word lists are in
  `analysis/metrics.py` and are the ones used for stage 1.
- For the two-clip test, criterion 2 also covers the model's ability to take two clips at all: a
  model that cannot fails it.

## Selection rule

1. Keep the models that pass all five criteria.
2. Take at most one model per family. Within a family, take the cheapest per trial.
3. The pool takes 1, 2, 4 or 8 models. Use 4 if four families pass; otherwise 2.
4. If the rule cannot be met, report that plainly and do not relax a pass mark.

## Known limits, accepted in advance

- Every OLAF question has "Yes" as the right answer; there is no OLAF clip without the event. A
  model that always says Yes is caught by the fixed clip, not by the OLAF test.
- 32 votes per model per single-clip test. This confirms large differences; it does not rank models
  that are within a few votes of each other.
