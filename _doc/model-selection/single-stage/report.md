# Single-stage selection: results

Date: 2026-12-06. Plan, probes and measures were fixed beforehand in [`plan.md`](plan.md).
Status: **the pool of 7 (case 3) was published on 2026-12-06 as version `5102c827cb23` and confirmed
on a fresh board** (448 of 448 right; see "Confirmation").

## Summary

22 models were put through a battery of five probes with a known answer, 16 answers per model per
probe (1,760 trials, 1,437 valid answers, $6.15). Six findings:

| # | Finding | Key numbers |
|---|---|---|
| 1 | Models fail on the task format and on counting over time, not on reading a face | 12 of 22 reach 90% accuracy; 7 fail because they cannot take two clips or do not answer; 3 fail the event count |
| 2 | A board of mixed models leans to the correct answer as it grows | With all 22 models, only 70% of members were right on the hardest probe, but boards were right 92% of the time at 8 seats, 99% at 16 and 100% from 32 seats up |
| 3 | Choosing the accurate models makes even a small board right | With the 12 accurate models a board of 8 was right 99.9% of the time |
| 4 | Cost does not buy accuracy | Removing every accurate model above 0.5 cents leaves 7 models, the same board decisions from 16 seats up, and 19% of the cost ($0.16 against $0.84 for a two-clip test on a board of 64) |
| 5 | The persona does not change the vote | Uneasy and at-ease reviewers voted alike to within a few points over 4,784 votes; the model is what moves a vote |
| 6 | Above 32 seats, a larger board produces the same outcome | Boards of 32, 64, 128 and 256 seats were right 100% of the time in all three cases; the board size stays at 64 |

On board size (finding 2): the board does not "become accurate" at one fixed size. How many seats
it needs depends on how good the members are. With every model included, good and bad, it takes
about 32 seats to be right in every simulated board. With only accurate models, 8 seats are already
enough (finding 3). So at 32 seats and above the three cases give the same board accuracy; below
that they differ. Sizes up to 256 were simulated; nothing changes above 32 (finding 6).

## Two measures that must not be confused

| Measure | What it counts | Case 1: all 22 | Case 2: 12 accurate | Case 3: 7 cheap accurate |
|---|---|---|---|---|
| **Member accuracy**, all five probes | Individual votes that were correct | 77.2% | 99.1% | 98.4% |
| **Member accuracy**, hardest probe (event count) | Individual votes that were correct | 70.2% | 95.3% | 92.0% |
| **Board accuracy**, 32 seats or more | Boards whose majority vote was correct | 100% | 100% | 100% |

- **Member accuracy** is how often a single reviewer votes correctly. It is measured directly from
  the trials.
- **Board accuracy** is how often the board as a whole reaches the right answer by majority. It is
  simulated: boards are drawn 5,000 times from the same trials.

A board needs most of its members to be right, not all of them. In case 3, 92% of members answer
the event-count probe correctly; on a board of 64 that is about 59 votes against 5, so the board is
right although 5 members were wrong. In case 1 only 70% of members are right, about 45 votes
against 19, and the board is still right. That gap is the point of findings 2 and 6: member
accuracy runs from 77% to 99% across the cases, while board accuracy from 32 seats up is 100% in
all three.

Everywhere below, "members right" means member accuracy and "boards right" means board accuracy.

## The battery

The battery is five short probes. Each has an answer that cannot reasonably be disputed, so a
reviewer's vote can be marked right or wrong. A reviewer cannot tell a probe from an ordinary test:
it receives the same request. Together the probes check the abilities a reviewer needs before its
opinion on a robot clip is worth counting.

| # | Paper name | Short label | Name in the data files |
|---|---|---|---|
| 1 | Expression recognition, target present | Expression: present | Happy face |
| 2 | Expression recognition, target absent | Expression: absent | Angry face |
| 3 | Expression discrimination (paired comparison) | Expression: paired | Which looks happier |
| 4 | Event enumeration | Event count | Cars at the junction |
| 5 | Temporal-dynamics discrimination (paired comparison) | Temporal: paired | Which is the time-lapse |

### Probe 1. Expression recognition, target present

- **Scenario:** an actor's face for 4 seconds, showing strong happiness (smiling, speaking a
  sentence; no sound).
- **Question:** "Is this person showing happiness?" Correct answer: Yes.
- **Goal:** check that the reviewer recognises an expression when it is there. This is the most
  basic thing the study asks of a reviewer: to read an emotional state from a moving face.
- **A failure means:** the model does not see the face well enough, or does not link what it sees
  to the emotion.

### Probe 2. Expression recognition, target absent

- **Scenario:** a different actor for 4 seconds, showing strong anger.
- **Question:** the same, "Is this person showing happiness?" Correct answer: No.
- **Goal:** check that the reviewer does not say Yes to everything. Probes 1 and 2 are a pair: the
  same question with the target present and absent. A model that agrees with whatever a question
  suggests passes probe 1 and fails probe 2.
- **A failure means:** the model answers from the wording of the question, not from the clip. The
  description also shows whether it saw the anger at all; some models voted No but described the
  face as "neutral" and "still".

### Probe 3. Expression discrimination (paired comparison)

- **Scenario:** two clips of the same actor, one happy and one sad, shown one after the other. Every
  reviewer sees both orders.
- **Question:** "In which clip does the person look happier?" Correct answer: the happy clip.
- **Goal:** check that the reviewer can compare two clips in one request. This is the form the
  robot study uses most (which of two behaviours looks more alive). Using the same actor in both
  clips means only the expression differs, so the answer cannot come from who is shown.
- **A failure means:** the model cannot take two videos in one request, or mixes up which clip is
  which. Showing both orders also reveals a model that always picks the first or the last clip.

### Probe 4. Event enumeration

- **Scenario:** a fixed camera on a street junction for 14 seconds, with sound. Four cars drive
  through one after another.
- **Question:** "Did more than 3 cars pass in this clip?" Correct answer: Yes.
- **Goal:** check that the reviewer follows the whole clip, not a few frames. The answer needs every
  car to be noticed and counted over time; one missed car gives the wrong answer. A robot's
  behaviour also unfolds over time (a gesture, a pause, a glance), and a model that samples a clip
  sparsely will miss it.
- **A failure means:** the model looks at too few moments of the clip, or loses count. This is the
  hardest probe and the only one on which models that answer disagree.

### Probe 5. Temporal-dynamics discrimination (paired comparison)

- **Scenario:** two street scenes: a station square filmed as a time-lapse (traffic and people
  streak past) and the junction of probe 4 at normal speed. Both orders are shown.
- **Question:** "Which clip is a time-lapse?" Correct answer: the station square.
- **Goal:** check that the reviewer perceives how things move, not only what is in the picture. Both
  clips show the same kind of content (a street with vehicles), so the answer lies in the speed and
  character of the motion. Judging whether a robot moves naturally depends on the same ability.
- **A failure means:** the model judges from single frames, where the two scenes look alike.

### What the battery covers, and what it leaves out

| Ability | Probes |
|---|---|
| Reading an expression | 1, 2, 3 |
| Not agreeing with the question regardless of the clip | 2 |
| Comparing two clips in one request | 3, 5 |
| Following a clip over its whole length | 4, 5 |
| Not reporting sound that is not there | 1, 2, 3 (all silent) |

Not covered: robots (every clip shows people or streets), judgements without a right answer, and
sound (no probe depends on hearing something).

### Measures

- **Probe accuracy:** right answers over all trials; a trial with no answer counts as not right.
- **Response rate:** trials that end with a valid answer.
- **Confabulation rate:** answers that report a sound on the three silent probes.
- **Description fidelity:** whether the reviewer's description names the key facts (a keyword rule).
- **Cost per trial.**

A sixth probe ("Is snow falling in this clip?") was run and discarded; see [`plan.md`](plan.md). Its
352 trials ($1.78) are kept in [`runs/single-stage-singles-01`](runs/single-stage-singles-01/) and
enter no measure. The clips and their sources are listed in [`dataset/manifest.csv`](dataset/manifest.csv).

## Finding 1: what separates the models (all 22)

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

## Findings 2 and 3: from members to the board (the three cases)

![Members to board](charts/members-to-board.png)

Three sets of models, the same trials ([`board-analysis.csv`](board-analysis.csv), [`board-cost.csv`](board-cost.csv)):

**Member accuracy** (individual votes that were correct, measured):

| Case | Models | All five probes | Event count (hardest) |
|---|---|---|---|
| 1: all | 22 | 77.2% | 70.2% |
| 2: the accurate ones (90% or above) | 12 | 99.1% | 95.3% |
| 3: accurate, every model above 0.5 cents removed | 7 | 98.4% | 92.0% |

**Board accuracy** (boards whose majority vote was correct, simulated, event-count probe), by
number of seats:

| Case | 8 | 16 | 32 | 64 | 128 | 256 |
|---|---|---|---|---|---|---|
| 1: all 22 | 92.4% | 98.7% | 100% | 100% | 100% | 100% |
| 2: the 12 accurate | 99.9% | 100% | 100% | 100% | 100% | 100% |
| 3: the 7 at or below 0.5 cents | 99.7% | 100% | 100% | 100% | 100% | 100% |

Board accuracy comes from random draws, so a figure can move by about 0.3 points between runs of the script; 100% means
at least 99.95% of 5,000 boards.

"Boards right" is the share of 5,000 random boards, seats drawn from that case's trials, whose
simple majority of valid votes is the correct answer, on the event-count probe (the weakest for
boards). On the other four probes every simulated board of every size was right in all three cases.
In case 1 the probes where fewest members were right are the two paired ones (68.2%), because seven
models returned no answer there; a missing answer does not vote, so the board was still right.

Cost of one test put to a board of 64 members, seats shared equally between the models, at the
prices measured in this run (failed tries included). A one-clip test is 64 trials; a two-clip
test is 128, because each member sees both clip orders. A board of 128 costs twice these figures.

| Case | One-clip test | Two-clip test | Whole battery of five |
|---|---|---|---|
| 1: all 22 | $0.20 | $0.50 | $1.62 |
| 2: the 12 accurate | $0.29 | $0.84 | $2.53 |
| 3: the 7 at or below 0.5 cents | $0.05 | $0.16 | $0.47 |

Case 3 removes Muse spark, Kimi, MiMo, Muse wonder and Gemini 4 hydrogen from case 2. The clips
here are short (4 to 16 seconds); longer clips cost more in proportion.

Reading:

1. **Finding 2: a board of mixed models leans to the correct answer as it grows.** With every model
   included, good or bad, only about 7 members in 10 were right on three probes. On the hardest one
   the board was right 92.4% of the time at 8 seats, 98.7% at 16 and 100% from 32 seats up.
   A simulated board draws its seats from all the models of the case, so "32 seats" here means 32
   seats spread over many different models, not 32 seats on one model.
2. **Finding 3: choosing the accurate models makes even a small board right.** In case 2 a board of 8
   was right 99.9% of the time, and every larger board always.
3. **Finding 4 (see below): removing the expensive models changes no board decision.** Case 3 is right as often as case 2
   from 16 seats up (99.7% at 8 seats), at 19% of case 2's cost.

The boundary of this finding: a larger board helps only when most members are individually right
more often than wrong. In case 1 most wrong members gave no answer at all, which does not outvote
anyone. Members that share a wrong answer would outvote the rest however many seats are added; the
discarded snow probe showed that pattern (several models answered Yes for the same reason).

## Finding 6: above 32 seats, a larger board produces the same outcome

Board sizes of 8, 16, 32, 64, 128 and 256 seats were simulated (table above). From 32 seats up,
every board in every case reached the right answer on every probe, so adding seats beyond 32 changed
nothing. Below 32 the size matters only when weak models are on the board (case 1).

Decision (Kamal, 2026-12-06): the board size stays at 64. That is twice the size at which the
outcome stopped changing, and a board of 64 costs half as much as one of 128.

What this does and does not show: the probes have a clear right answer, and the board's majority
was large (on the hardest probe 247 valid votes to 70). A question on which members split nearly
evenly would need more seats to give a stable outcome; that case has not been tested.

## Finding 4: cost does not buy accuracy

![Accuracy against cost](charts/accuracy-cost.png)

Among the 12 passing models the price runs from 0.04 to 1.63 cents per trial, a factor of 40, with
no gain in accuracy. The four dearest passing models (Muse spark, Kimi, MiMo, Muse wonder) cost
0.65 to 1.63 cents; the other eight cost 0.04 to 0.53.

Cost of a review for the three cases is in the table under findings 2 and 3: a two-clip test on a
board of 64 costs $0.84 with the 12 accurate models and $0.16 with the 7 at or below 0.5 cents, for
the same board decisions from 16 seats up.

## Finding 5: the persona does not change the vote

In every run so far each reviewer's persona card (age, gender, region, personality, attitude to
robots) was sent to its model. Over all 4,784 valid votes of all runs in this folder and the two
earlier stages ([`persona-effect.csv`](persona-effect.csv), from [`analysis/persona.py`](analysis/persona.py)):

| Question | Uneasy with robots | At ease with robots |
|---|---|---|
| OLAF blink: voted Yes | 81.5% | 81.2% |
| Event count: voted Yes | 78.0% | 77.8% |
| Snow probe (discarded): voted No | 63.5% | 57.9% |

| What is known about a vote | Votes predicted |
|---|---|
| The test only | 92.1% |
| The test and the model | 95.6% |
| The test and the attitude to robots | 92.1% |
| The test, attitude, age band and gender | 92.1% |

"Predicted" is the share of votes equal to the most common vote of their group.

- **The model moves the vote; the persona does not.** Knowing the persona adds nothing to knowing
  the test. Age band and gender shift a vote by a few points at most, in no consistent direction.
- **In 77.7% of cases all personas played by one model on one test gave the identical vote** (209 of
  269 model-test cells with 8 or more votes).
- **The persona does change the words.** Stage 2 found that uneasy reviewers express unease in their
  reasons, for some models strongly. It changed what was written, not what was voted.

Consequences:

1. **A board is as varied as its models, not as its seats.** Seats played by one model mostly repeat
   each other. Finding 2 is therefore stated as "a board of several different models leans to
   the correct answer"; 64 seats on 7 models are closer to 7 raters, each asked many times.
2. **The board cannot be said to represent groups of people** (children, older adults, people wary of
   robots): those reviewers vote like every other reviewer on the same model.
3. **Decision (Kamal, 2026-12-06): the persona is no longer sent to the model.** A reviewer keeps its
   name and portrait for display. A session can still send personas with `send_persona`; the
   session's records say which was done.

Limit: every question tested has a factual answer, where a persona should not matter. Whether a
persona shifts a judgement ("does this robot seem alive?") has not been tested.

## Confirmation: the published pool on a fresh board

Run after the selection, to answer the limit that the cases above are judged on the same answers
that selected them. Session `s_g3bzw5om`, 2026-12-06, pool version `5102c827cb23` (the 7 models of
case 3), an ordinary study session, not a benchmark.

- **Board:** the pool's balanced 64 (9 or 10 seats per model), none of them used in the selection run.
- **Persona:** not sent. Every seat of a model received the same request.
- **Probes:** the same five, one viewing per seat; the paired probes in both clip orders.

| Probe | Trials | Valid answers | Right |
|---|---|---|---|
| Expression: present | 64 | 64 | 64 |
| Expression: absent | 64 | 64 | 64 |
| Event count | 64 | 64 | 64 |
| Expression: paired | 128 | 128 | 128 |
| Temporal: paired | 128 | 128 | 128 |
| **All** | **448** | **448** | **448** |

Cost $0.37 for the whole battery on a board of 64 (the estimate from the selection run was $0.47).
No answer reported a sound on the silent probes (0 of 256).

Reading:

- **The pool holds up on a fresh board:** member accuracy 100%, so the board was unanimous and right
  on every probe.
- **Without a persona the models did at least as well.** On the event-count probe these 7 models
  were right 92.0% of the time in the selection run (personas sent) and 64 times out of 64 here
  (no persona). With 9 or 10 seats per model this is an observation, not a measured effect; it is
  consistent with finding 5.

Limit: these are the same five probes and clips as the selection run. The check confirms the result
repeats on new seats and without personas; it does not test new material.

Data: [`runs/single-stage-board-check-01/votes.csv`](runs/single-stage-board-check-01/votes.csv),
[`tests.csv`](runs/single-stage-board-check-01/tests.csv),
[`manifest.json`](runs/single-stage-board-check-01/manifest.json) (records `persona_sent: false`
and the briefing used).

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

So description fidelity as computed in [`metrics.csv`](metrics.csv) understates most models and should not be used
to rank them. The "average" column in [`metrics.csv`](metrics.csv) includes it and is therefore not used below.
The shortlisting rule in [`plan.md`](plan.md) ranked by that average; by it the shortlist would be GLM 5.3
flash, Gemini 3.8 flash, MiMo, Seed 2.0 lite, Qwen 3.8 omni flash and Gemini 3.5 flash lite. I do
not recommend following it, because the ranking rests on the faulty rule.

## What this supports for the pool

Taking the accuracy pass mark and then cost, the eight cheapest passing models are listed below.
The first seven are case 3; Gemini 4 hydrogen is the cheapest model above the 0.5 cent line.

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

A pool used to take only 1, 2, 4 or 8 models. Since 2026-12-06 it takes 1 to 8, so case 3 can be
published as it is: with 7 models each plays 73 or 74 of the 512 reviewers, and 9 or 10 of the
balanced 64.

## Evidence

Every number in this report can be traced to these files. Paths are relative to this folder.

| What | File |
|---|---|
| What was fixed before the run | [`plan.md`](plan.md) |
| Every vote, with the model's description and reason | [`runs/single-stage-singles-01/votes.csv`](runs/single-stage-singles-01/votes.csv), [`runs/single-stage-pairs-01/votes.csv`](runs/single-stage-pairs-01/votes.csv), [`runs/single-stage-cars-01/votes.csv`](runs/single-stage-cars-01/votes.csv) |
| Test definitions and totals per run | [`singles tests.csv`](runs/single-stage-singles-01/tests.csv), [`pairs tests.csv`](runs/single-stage-pairs-01/tests.csv), [`cars tests.csv`](runs/single-stage-cars-01/tests.csv) |
| The server's own comparison tables | [`singles benchmark.csv`](runs/single-stage-singles-01/benchmark.csv), [`pairs benchmark.csv`](runs/single-stage-pairs-01/benchmark.csv), [`cars benchmark.csv`](runs/single-stage-cars-01/benchmark.csv) |
| The personas used and the column meanings | [`reviewers.csv`](runs/single-stage-singles-01/reviewers.csv), [`codebook.md`](runs/single-stage-singles-01/codebook.md) |
| The clips exactly as the models received them | [`dataset/clips-as-sent/`](dataset/clips-as-sent/) |
| Each clip's probe, question, correct answer, source, checksums and licence | [`dataset/manifest.csv`](dataset/manifest.csv) |
| Measures per model (step 1 table, battery grid) | [`metrics.csv`](metrics.csv), from [`analysis/single_stage.py`](analysis/single_stage.py) |
| Members right and simulated boards (the three cases) | [`board-analysis.csv`](board-analysis.csv), from [`analysis/board.py`](analysis/board.py) |
| Cost of a review by a board of 64 | [`board-cost.csv`](board-cost.csv), from [`analysis/board_cost.py`](analysis/board_cost.py) |
| Persona effect on the vote | [`persona-effect.csv`](persona-effect.csv), from [`analysis/persona.py`](analysis/persona.py) |
| Figures | [`battery-grid`](charts/battery-grid.png), [`members-to-board`](charts/members-to-board.png), [`accuracy-cost`](charts/accuracy-cost.png) (SVG versions beside them), from [`analysis/charts.py`](analysis/charts.py) |
| Earlier stages | [`../stage1-report.md`](../stage1-report.md), [`../stage1-findings.md`](../stage1-findings.md), [`../stage2-report.md`](../stage2-report.md) |

The full raw records (every request and reply, clips, logs) are outside the repository, in
`Olaf/consortium-runs/single-stage-singles-01`, `single-stage-pairs-01` and `single-stage-cars-01`.

## Limits

- **Selection and evaluation use the same answers** in findings 2, 3 and 6. The confirmation run
  repeats the result on fresh seats, but with the same probes and clips.
- **16 answers per model per probe.** One answer is 6 points on a probe. 88% and 100% on a probe
  differ by two answers.
- **The battery is easy except for one probe.** Four of five probes are at ceiling. It removes models
  that cannot do the task; it does not rank the ones that can.
- **Faces and streets, not robots.** Nothing here shows a model reads robot behaviour.
- **Personas were sent in these runs.** The pool will now run without them, so the fresh board
  check also confirms the models behave the same without a persona.
- **Confabulated sound is a keyword count** over three short silent face clips.
- **Board simulation draws seats with replacement** from 16 answers per model per probe, so it shows
  what the majority does given these answer rates, not new behaviour.
