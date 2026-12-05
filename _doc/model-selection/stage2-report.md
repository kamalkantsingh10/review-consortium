# Stage 2 report: confirmation of the shortlist

Date: 2026-12-05. Design, pass marks and selection rule: `stage2-criteria.md`, committed before the run.

## Summary

Eight shortlisted models were tested again with 16 personas that stage 1 never used, on four tests
including one with two clips. 1,280 trials, 1,216 valid answers, $9.08.

- **By the rule as written, one model passes all five criteria: `meta/muse-wonder`.** The rule asks
  for four families, or failing that two, so it cannot be met. We report that and do not relax it.
- **Four criteria did their job.** Answering, scene understanding, invented sound and stability
  separated the models cleanly and for understandable reasons.
- **The fifth criterion, persona, was badly designed.** It was measured over all clips, but reviewers
  only voice unease about robots when the clip shows a robot. Three of the four tests show a
  landscape. This is a flaw in our pre-set measure, found after the run, and is discussed below with
  an analysis that is clearly marked as not pre-set.
- **Elorian glimpse cannot take two clips in one request** and failed every two-clip trial.

## Result against the pre-set criteria

| Model | 1 Answers | 2 Scene, every test | 3 Invented sound | 4 Stable | 5 Persona | Passes all | Cents per trial |
|---|---|---|---|---|---|---|---|
| meta/muse-wonder | 100% | 100, 100, 100, 100 | 3.1% | 100% | 57.6 | **yes** | 2.32 |
| google/gemini-4-hydrogen | 100% | 100, 100, 100, 93.8 | 0% | 96.9% | 37.5 ✗ | no | 0.77 |
| meta/muse-ember | 100% | 100, 100, 100, 100 | 0% | 100% | 23.8 ✗ | no | 0.07 |
| qwen/qwen4-35b-a3b | 100% | 100, 100, 100, 100 | 1.6% | 100% | 18.8 ✗ | no | 0.08 |
| moonshotai/kimi-k3.1-pro | 100% | 100, 100, 100, 100 | 1.6% | 100% | 3.8 ✗ | no | 1.69 |
| google/gemini-3.8-flash | 100% | 100, 100, 100, 100 | 9.4% ✗ | 100% | 5.0 ✗ | no | 0.28 |
| qwen/qwen3.8-omni-flash | 100% | 100, 87.5 ✗, 100, 100 | 10.9% ✗ | 95.3% | 42.4 | no | 0.16 |
| elorian/glimpse | 60% ✗ | 100, 100, 0 ✗, 100 | 0% | 100% | 39.6 ✗ | no | 0.30 |

Scene figures are in the order: drone clip, fixed clip, two clips, OLAF eyes close. ✗ marks a missed
pass mark. Pass marks: answers 95%, scene 90% on every test, invented sound at most 5%, stable 90%,
persona 40 points. Source: `stage2-confirmation/metrics.csv`.

## What each criterion showed

**1. Answering.** Seven models answered every trial. Elorian glimpse failed all 64 two-clip trials:
its provider rejects a request with two videos ("above this model's limit of 1"). One other try in
the whole run timed out and was recovered by the retry.

**2. Scene understanding.** Every model that could take the two-clip test got it right 64 times out
of 64, with no sign of choosing by position. On single clips there were only six wrong answers in
1,024: Qwen 3.8 omni flash said the fixed clip was a drone shot 3 times and "could not tell" once,
and Gemini 4 hydrogen said twice that OLAF's eyes did not close.

**3. Invented sound.** Qwen 3.8 omni flash reported sound on the silent clips in 10.9% of answers
and Gemini 3.8 flash in 9.4%. In stage 1 they were at 3% and 0%, so stage 1 did not predict this.
Qwen 4 35b went the other way, from 9% to 1.6%. With 64 answers each these shares move by several
points from run to run; only clear cases should be read into.

**4. Stability.** All eight are at or above 95%.

**5. Persona.** See the next section.

## The persona criterion

The pre-set measure was: uneasy reviewers whose reason expresses unease, minus the same share for
at-ease reviewers, over all answers. By that measure only Muse wonder and Qwen 3.8 omni flash clear 40
points, and Elorian and Gemini 4 hydrogen fall just short at 39.6 and 37.5.

The same measure, split by what the clip shows (not pre-set; source
`stage2-confirmation/persona-by-clip-type.csv`):

| Model | Gap on the OLAF clip (32 answers) | Gap on the landscape clips (128 answers) |
|---|---|---|
| google/gemini-4-hydrogen | 87.5 | 25.0 |
| meta/muse-wonder | 81.2 | 51.7 |
| qwen/qwen4-35b-a3b | 75.0 | 4.7 |
| qwen/qwen3.8-omni-flash | 62.5 | 37.4 |
| elorian/glimpse | 62.5 | 28.1 |
| meta/muse-ember | 50.0 | 17.2 |
| google/gemini-3.8-flash | 6.2 | 4.7 |
| moonshotai/kimi-k3.1-pro | 6.2 | 3.1 |

Two things follow.

- **The measure depends on the clip.** A reviewer who is wary of robots has little reason to say so
  about a lake. Models such as Qwen 4 35b stay in character on the robot clip (75 points) and say
  nothing about robots on a landscape (5 points), which is arguably the right behaviour. Models that
  score high on landscapes are bringing robot unease into a clip with no robot.
- **Two models do not play the persona on any clip:** Gemini 3.8 flash and Kimi k3.1 pro, at about 6
  points even on the robot clip. That conclusion holds under either reading.

For the OLAF study every clip shows a robot, so the OLAF-clip column is the relevant one. But that
choice was made after seeing the data, on 32 answers per model, and must be reported as such.

## What can be concluded

Firm, under the pre-set rule:

1. Muse wonder meets every criterion.
2. Elorian glimpse cannot be used for two-clip tests.
3. Qwen 3.8 omni flash misses on scene understanding (fixed clip, 87.5%) and on invented sound.
4. Gemini 3.8 flash and Kimi k3.1 pro do not play the persona.

Not firm, because it rests on the post-hoc reading of criterion 5:

5. Gemini 4 hydrogen, Muse ember and Qwen 4 35b meet criteria 1 to 4 and play the persona on the
   robot clip. Together with Muse wonder that is three families: Google, Meta, Alibaba.

## Options for the pool

The pool takes 1, 2, 4 or 8 models. No option below satisfies the pre-set rule; each says what it
gives up.

| Option | Models | What it gives up |
|---|---|---|
| A | Muse wonder only | Strictly by the rule. One family, and the most expensive model (2.32 cents per trial). |
| B | Gemini 4 hydrogen, Muse ember, Qwen 4 35b, Muse wonder | Relies on the post-hoc persona reading. Two of four models are from Meta. Average 0.81 cents. |
| C | Gemini 4 hydrogen, Muse ember | Relies on the post-hoc reading. Two families only. Average 0.42 cents. |
| D | Run a stage 3 first | Fix criterion 5 as "gap on robot clips", pre-set it, test the six candidates on OLAF clips only with fresh personas. Costs another run. |

## Figures

- `charts/stage1-grid.png`: all 22 models of the wide screening round against every measure.
- `charts/stage2-grid.png`: the eight stage 2 models against every measure.
- `charts/stage2-accuracy-cost.png`: right answers against cost per trial, stage 2.

Each figure is also saved as SVG. They are drawn by `analysis/charts.py` from the measures tables.

## Limits

- 32 votes per model on each single-clip test and 64 on the two-clip test. Shares of a few percent
  (invented sound in particular) are not stable between runs.
- The cues are easy except the OLAF one, and every OLAF question has "Yes" as the right answer.
- Invented sound and persona are keyword rules over free text.
- Muse wonder and Kimi k3.1 pro cost more per trial here than in stage 1 (2.32 and 1.69 cents against
  1.37 and 1.38), because the two-clip test sends two videos.
