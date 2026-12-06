# Single-stage selection: results

Date: 2026-12-06. Plan, probes and measures were fixed beforehand in `plan.md`.
Status: **results in; the pool has not been changed.** The choice of pool is Kamal's.

## Summary

- 22 models were put through a battery of five probes with a known answer, 16 answers per model per
  probe (1,760 trials, 1,437 valid answers, $6.15).
- **12 models reach the 90% accuracy pass mark.** Nine of them were right on all 80 trials.
- **Cost does not buy accuracy.** The cheapest passing model costs 0.04 cents per trial and the most
  expensive 1.63 cents; both were right 80 times out of 80.
- **The board is right even when many members are not.** With all 22 models, only 68% to 91% of
  members were right on a probe, yet a board of 32 seats reached the right answer in at least 99.9% of
  5,000 simulated boards on every probe.
- Removing the 10 models below the pass mark, and then Muse wonder and Gemini 4 hydrogen on cost,
  changed no board decision.

## The battery

| Paper name | Short label | Working name in the data | Question | Correct |
|---|---|---|---|---|
| Expression recognition, target present | Expression: present | Happy face | Is this person showing happiness? | Yes |
| Expression recognition, target absent | Expression: absent | Angry face | Is this person showing happiness? | No |
| Expression discrimination (paired comparison) | Expression: paired | Which looks happier | In which clip does the person look happier? | A |
| Event enumeration | Event count | Cars at the junction | Did more than 3 cars pass in this clip? | Yes |
| Temporal-dynamics discrimination (paired comparison) | Temporal: paired | Which is the time-lapse | Which clip is a time-lapse? | A |

Measures: **probe accuracy** (right answers over all trials), **response rate** (trials with a valid
answer), **confabulation rate** (answers reporting a sound on the three silent probes),
**description fidelity** (the description names the key facts; keyword rule) and **cost per trial**.

A sixth probe ("Is snow falling in this clip?") was run and discarded; see `plan.md`. Its 352 trials
($1.78) are kept in `runs/single-stage-singles-01` and enter no measure.

## Step 1: all 22 models

![Battery grid](charts/battery-grid.png)

| Model | Response rate | Probe accuracy | Event count | Confabulated sound | Cents per trial |
|---|---|---|---|---|---|
| meta/muse-ember | 100% | 100% | 100% | 0% | 0.04 |
| qwen/qwen4-35b-a3b | 100% | 100% | 100% | 8% | 0.05 |
| google/gemini-3.8-flash | 100% | 100% | 100% | 0% | 0.17 |
| bytedance-seed/seed-2.0-lite | 100% | 100% | 100% | 0% | 0.19 |
| google/gemini-4-hydrogen | 100% | 100% | 100% | 2% | 0.53 |
| meta/muse-spark-1.3 | 100% | 100% | 100% | 27% | 0.65 |
| moonshotai/kimi-k3.1-pro | 100% | 100% | 100% | 2% | 1.37 |
| xiaomi/mimo-v2.6-pro | 100% | 100% | 100% | 0% | 1.50 |
| meta/muse-wonder | 100% | 100% | 100% | 4% | 1.63 |
| z-ai/glm-5.3-flash | 100% | 98% | 88% | 0% | 0.07 |
| google/gemini-3.5-flash-lite | 100% | 98% | 88% | 2% | 0.07 |
| qwen/qwen3.8-omni-flash | 100% | 94% | 69% | 0% | 0.10 |
| perceptron/perceptron-mk1.5 | 100% | 88% | 50% | 0% | 0.11 |
| minimax/minimax-m3 | 100% | 80% | 0% | 0% | 0.34 |
| nvidia/nemotron-3.5-super-vl | 100% | 78% | 0% | 0% | 0.14 |
| stepfun/step-3.7-flash | 60% | 60% | 100% | 0% | 0.08 |
| elorian/glimpse | 60% | 60% | 100% | 0% | 0.20 |
| nvidia/nemotron-3-nano-omni (free) | 56% | 52% | 62% | 0% | free |
| inclusionai/ling-3.0-flash-vl | 60% | 50% | 69% | 0% | 0.03 |
| nvidia/nemotron-3.5-super-vl (free) | 60% | 41% | 19% | 0% | free |
| rekaai/reka-edge | 0% | 0% | 0% | none | free |
| amazon/nova-2-lite-v1 | 0% | 0% | 0% | none | 0.44 |

What separates the models:

- **Two clips in one request.** Step 3.7 flash, Elorian glimpse, Ling and both free Nemotron models
  failed every two-clip trial, which caps them at 60%. Nova and Reka answered nothing.
- **Counting events over time.** The event-count probe is the only one where models that answer
  disagree: 247 Yes against 70 No. MiniMax and the paid Nemotron said No every time. Models that
  answered No typically listed three cars and missed one.
- **The three expression probes and the temporal probe separate nothing** among models that can take
  the request: every model that answered was right at least 81% of the time, most 100%.
- **"Could not tell" was used 3 times** in 1,437 answers.

## Step 2 and step 3: from members to the board

![Members to board](charts/members-to-board.png)

Three sets of models, the same trials (`board-analysis.csv`):

| Set | Members right, all probes | Members right, weakest probe | Boards of 8 right, weakest probe | Boards of 32 right, weakest probe | Mean cents per trial |
|---|---|---|---|---|---|
| All 22 models | 77.2% | 68.2% | 92.3% | 99.9% | 0.35 |
| 12 models at 90% or above | 99.1% | 95.3% | 100% | 100% | 0.53 |
| 10 models, Muse wonder and Gemini 4 hydrogen removed | 98.9% | 94.4% | 100% | 100% | 0.42 |

"Boards right" is the share of 5,000 random boards, seats drawn from that set's trials, whose
simple majority of valid votes is the correct answer. For boards the weakest probe is event count;
on the other four probes every simulated board of every size was right in all three sets.

Reading:

1. **A large board leans to the correct answer.** With every model included, good or bad, a board of
   32 or more was right at least 99.9% of the time on every probe, although on three probes only
   about 7 members in 10 were right.
2. **Choosing the models that understood the scene removes the remaining risk.** With the 12 passing
   models even a board of 8 was right every time.
3. **Muse wonder and Gemini 4 hydrogen add nothing to the board's decision.** Without them every
   simulated board is still right, and the mean cost per trial falls by 21%.

Which models to remove on cost was Kamal's choice, made after the results. Muse wonder is the most
expensive passing model (1.63 cents). Gemini 4 hydrogen (0.53) is not the next most expensive: MiMo
(1.50), Kimi (1.37) and Muse spark (0.65) cost more and are still in the set of 10.

The boundary of this finding: a larger board helps only when most members are individually right
more often than wrong. In the "all 22" set most wrong members gave no answer at all, which does not
outvote anyone. Members that share a wrong answer would outvote the rest however many seats are
added; the discarded snow probe showed that pattern (several models answered Yes for the same reason).

## Cost

![Accuracy against cost](charts/accuracy-cost.png)

Among the 12 passing models the price runs from 0.04 to 1.63 cents per trial, a factor of 40, with
no gain in accuracy. The four dearest passing models (Muse spark, Kimi, MiMo, Muse wonder) cost
0.65 to 1.63 cents; the other eight cost 0.04 to 0.53.

## Cost of a review by a board of 128

A mean cost per trial hides what a review costs. `board-cost.csv` gives the cost of one test put to
a board of 128 members, seats shared equally between the models of the set, at the prices measured
in this run (failed tries included). A one-clip test is 128 trials; a two-clip test is 256, because
each member sees both clip orders.

| Set of models | One-clip test | Two-clip test | Whole battery of five |
|---|---|---|---|
| All 22 | $0.41 | $1.01 | $3.24 |
| 12 at 90% or above | $0.57 | $1.67 | $5.06 |
| 10: Muse wonder and Gemini 4 hydrogen removed | $0.45 | $1.33 | $4.01 |
| 8 cheapest passing | $0.16 | $0.48 | $1.45 |
| 7: every model above 0.5 cents removed | $0.10 | $0.31 | $0.94 |
| 4 cheapest, one per family | $0.06 | $0.17 | $0.53 |

The seven are Muse ember, Qwen 4 35b, GLM 5.3 flash, Gemini 3.5 flash lite, Qwen 3.8 omni flash,
Gemini 3.8 flash and Seed 2.0 lite. In the set of 10, MiMo alone is 36% of the cost. The clips here
are short (4 to 16 seconds); longer clips cost more in proportion.

## Description fidelity: the keyword rule was partly wrong

As the plan requires, I read the answers the rule marked as misses (244 of 1,437).

- **Expression: paired, 190 misses, almost all the rule's fault.** The rule required a word for
  sadness. 184 of these descriptions call the second clip "serious" or "neutral" and vote correctly.
  That is a fair description of this actor's sad clip, so these are not misses.
- **Expression: absent, 54 misses, mostly real.** MiniMax (16 of 16), Nemotron nano (12) and the
  Nemotron 3.5 endpoints (10) describe the angry clip as a man with a "neutral" face that "remains
  completely still". They vote No, which is right, but they did not see the anger.
- **Event count (6) and Temporal: paired (3):** minor; the descriptions name the cars individually
  without the word "car", or describe the scenes without saying which is speeded up.

So description fidelity as computed in `metrics.csv` understates most models and should not be used
to rank them. The "average" column in `metrics.csv` includes it and is therefore not used below.
The shortlisting rule in `plan.md` ranked by that average; by it the shortlist would be GLM 5.3
flash, Gemini 3.8 flash, MiMo, Seed 2.0 lite, Qwen 3.8 omni flash and Gemini 3.5 flash lite. I do
not recommend following it, because the ranking rests on the faulty rule.

## What this supports for the pool

Taking the accuracy pass mark and then cost, the eight cheapest passing models are:

| Model | Family | Probe accuracy | Confabulated sound | Cents per trial |
|---|---|---|---|---|
| meta/muse-ember | Meta | 100% | 0% | 0.04 |
| qwen/qwen4-35b-a3b | Alibaba | 100% | 8% | 0.05 |
| z-ai/glm-5.3-flash | Zhipu | 98% | 0% | 0.07 |
| google/gemini-3.5-flash-lite | Google | 98% | 2% | 0.07 |
| qwen/qwen3.8-omni-flash | Alibaba | 94% | 0% | 0.10 |
| google/gemini-3.8-flash | Google | 100% | 0% | 0.17 |
| bytedance-seed/seed-2.0-lite | ByteDance | 100% | 0% | 0.19 |
| google/gemini-4-hydrogen | Google | 100% | 2% | 0.53 |

A pool takes 1, 2, 4 or 8 models. Options counted on the same trials (event-count probe, the
weakest for boards):

| Pool | Members right, all probes | Boards of 8 right | Boards of 16 or more right | Mean cents per trial |
|---|---|---|---|---|
| These eight | 98.6% | 99.9% | 100% | 0.151 |
| Seven, without Gemini 4 hydrogen (not a valid pool size) | 98.4% | 99.8% | 100% | 0.097 |
| Four cheapest, one per family: Muse ember, Qwen 4 35b, GLM 5.3 flash, Gemini 3.5 flash lite | 98.8% | 100% | 100% | 0.056 |

## Limits

- **Selection and evaluation use the same answers.** The board results for the 12 and the 10 are
  computed on the trials that selected them. A fresh run of the chosen pool on personas it has not
  seen is still needed.
- **16 answers per model per probe.** One answer is 6 points on a probe. 88% and 100% on a probe
  differ by two answers.
- **The battery is easy except for one probe.** Four of five probes are at ceiling. It removes models
  that cannot do the task; it does not rank the ones that can.
- **Faces and streets, not robots.** Nothing here shows a model reads robot behaviour.
- **Persona is not tested.** Earlier runs (`../stage1-report.md`, `../stage2-report.md`) found that
  Gemini 3.8 flash, GLM, Seed and Kimi answer as a neutral observer whatever the persona says. That
  was left out of this selection on purpose; it matters if the study depends on reviewers differing.
- **Confabulated sound is a keyword count** over three short silent face clips.
- **Board simulation draws seats with replacement** from 16 answers per model per probe, so it shows
  what the majority does given these answer rates, not new behaviour.
