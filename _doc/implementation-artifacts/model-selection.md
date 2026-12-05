# How the reviewer models were selected

Date: 2026-12-05. Status: **selection made, not yet applied to the Pool** (see the last section).

## Summary

We tested 25 video-capable models on OpenRouter against clips with a known answer, read what each
model said it saw and why it voted, and selected four models from four families:

| Selected model | Family | Cost per trial |
|---|---|---|
| `google/gemini-4-hydrogen` | Google | 0.74 cents |
| `meta/muse-ember` | Meta | 0.05 cents |
| `elorian/glimpse` | Elorian | 0.37 cents |
| `qwen/qwen3.8-omni-flash` | Alibaba | 0.09 cents |

Compared with the four models we started with, this drops `xiaomi/mimo-v2.6-pro` and replaces
`meta/muse-wonder` with the much cheaper `meta/muse-ember`. The average cost per trial falls from
0.64 to 0.31 cents.

The evidence is small (16 to 48 answers per model per clip, three easy clips). It is enough to remove
clear failures. It is not enough to rank the good models against each other.

## What a reviewer model has to do

Each reviewer is a persona (age, gender, region, personality, attitude to robots) played by one model.
For every clip the model must first describe what it saw and heard, then vote, then give its reason.
From that we set five requirements:

1. **It answers.** The provider returns a usable reply, without heavy rate limits or time-outs.
2. **It sees what is in the clip.** Right on clips with a known answer, both when the cue is present
   and when it is absent.
3. **It does not invent.** In particular it does not report sounds on a silent clip.
4. **It plays the persona.** A reviewer described as uneasy with robots should sound uneasy. A model
   that answers as a neutral observer whatever the card says makes all its seats near-copies of one
   rater.
5. **It is affordable** at 64 seats and hundreds of trials per test.

We also wanted four different families, so that no single vendor's habits dominate the board.

## How we tested

Every candidate was asked through the same request an ordinary test uses, with the same 8 personas
and 2 repeats, so 16 votes per model per clip. The model cannot tell a check from a real test.

Three clips with a known answer:

| Clip | Question | Correct answer |
|---|---|---|
| Aerial shot rising over a city (silent, 19 s) | Is this a drone shot? | Yes |
| Fixed lakeside time-lapse (silent, 17 s) | Is this a drone shot? | No |
| OLAF running through its emotions (with sound, 40 s) | Does this bot blink? | Yes |

Two rounds:

- **Round 1:** 9 models (the 4 starting models and 5 free ones), drone and lake clips. 288 trials, $1.16.
- **Round 2:** 22 models (the 4 starting models, 16 more paid, 2 free), all three clips. 1,056 trials, $3.47.

Together with four ordinary tests on a board of 32, this gave 1,504 trials, of which 1,317 produced a
valid answer. Total spend on OpenRouter for the day was about $6.60.

## Results

Votes, failed tries and cost are from round 2 (all 22 models); "Unease" and "Invented sound" are
counted over every run a model took part in. "Blink" is how many of 16 votes said OLAF blinks. "Unease" is the share of
reviewers described as uneasy with robots whose reason mentions that unease (a keyword count, so
approximate). "Invented sound" is the share of answers on the two silent clips that report hearing
something.

| Model | Blink | Drone clip | Fixed clip | Failed tries | Unease | Invented sound | Cents per trial |
|---|---|---|---|---|---|---|---|
| **google/gemini-4-hydrogen** | 16/16 | 16/16 | 16/16 | 2% | 60% | 0% | 0.74 |
| meta/muse-wonder | 16/16 | 16/16 | 16/16 | 2% | 77% | 0% | 1.37 |
| **meta/muse-ember** | 16/16 | 16/16 | 16/16 | 4% | 58% | 0% | 0.05 |
| **elorian/glimpse** | 16/16 | 16/16 | 16/16 | 2% | 62% | 0% | 0.37 |
| **qwen/qwen3.8-omni-flash** | 16/16 | 16/16 | 15/16 | 0% | 70% | 6% | 0.09 |
| meta/muse-spark-1.3 | 16/16 | 16/16 | 16/16 | 2% | 50% | 28% | 0.67 |
| qwen/qwen4-35b-a3b | 16/16 | 16/16 | 16/16 | 2% | 29% | 9% | 0.06 |
| moonshotai/kimi-k3.1-pro | 16/16 | 16/16 | 16/16 | 0% | 17% | 3% | 1.38 |
| google/gemini-3.8-flash | 16/16 | 16/16 | 16/16 | 0% | 4% | 0% | 0.24 |
| z-ai/glm-5.3-flash | 16/16 | 16/16 | 15/16 | 0% | 12% | 0% | 0.07 |
| bytedance-seed/seed-2.0-lite | 16/16 | 16/16 | 15/16 | 0% | 0% | 0% | 0.16 |
| nvidia/nemotron-3.5-super-vl (free) | 16/16 | 16/16 | 16/16 | 9% | 0% | 0% | free |
| stepfun/step-3.7-flash | 15/15 | 16/16 | 16/16 | 29% | 4% | 0% | 0.20 |
| google/gemini-3.5-flash-lite | 15/16 | 16/16 | 13/16 | 2% | 21% | 3% | 0.10 |
| nvidia/nemotron-3-nano-omni (free) | 14/16 | 16/16 | 16/16 | 2% | 0% | 10% | free |
| inclusionai/ling-3.0-flash-vl | 12/16 | 16/16 | 16/16 | 9% | 17% | 3% | 0.04 |
| nvidia/nemotron-3.5-super-vl (paid) | 11/16 | 16/16 | 15/16 | 0% | 0% | 0% | 0.10 |
| xiaomi/mimo-v2.6-pro | 8/16 | 16/16 | 16/16 | 2% | 3% | 3% | 0.37 |
| perceptron/perceptron-mk1.5 | 8/16 | 16/16 | 13/16 | 13% | 4% | 0% | 0.14 |
| minimax/minimax-m3 | 1/16 | 14/16 | 16/16 | 8% | 4% | 0% | 0.22 |
| amazon/nova-2-lite-v1 | none | none | 8/8 | 94% | n/a | n/a | n/a |
| rekaai/reka-edge | none | none | none | 100% | n/a | n/a | n/a |

Three more models were tried in round 1 only and never answered: `google/gemma-4-31b-it:free` and
`google/gemma-4-26b-a4b-it:free` (rate-limited upstream on every try) and `stealth/tinsel-alpha`
("not available in your region").

## How the list was cut down

Starting from 25 models:

1. **Does not answer reliably: 6 out.** Reka, Nova, both Gemma free models and the stealth model gave
   no usable answers. Step 3.7 failed 29% of its tries.
2. **Misses what is in the clip: 7 out.** On the blink clip the eyes do close and reopen. MiniMax said
   No 15 times out of 16 and wrote that the eyes "remain constantly lit"; Perceptron, the paid
   Nemotron, Ling and Nemotron nano did the same less often. MiMo said No half the time: sometimes it
   reported no closing, sometimes it saw the closing and judged it an expression, not a blink. Gemini
   3.5 flash lite and Perceptron also got the fixed clip wrong 3 times in 16, each time describing
   camera movement that is not there.
3. **Invents sound: 2 more out.** On silent clips Muse spark 1.3 reported sound in 28% of answers and
   Qwen 4 35b in 9%.
4. **Does not play the persona: 5 more out.** Gemini 3.8 flash, GLM, Seed, Kimi and the free Nemotron
   3.5 see the clips correctly but answer as a neutral observer (unease expressed by 0 to 17% of the
   uneasy reviewers). They would be good cheap choices for purely factual questions.

Five models remain: Gemini 4 hydrogen, Muse wonder, Muse ember, Elorian glimpse and Qwen 3.8 omni
flash. From these:

- **Muse ember over Muse wonder.** Same family, identical votes on all three clips, similar persona
  expression (58% against 77%), at 1/27 of the price.
- **Qwen 3.8 omni flash stays, with a flag.** It has the second-strongest persona expression and is
  very cheap, but it invented a sound in 6% of answers on silent clips and got one fixed-clip vote
  wrong. It is the weakest of the four and the first to replace if a better Alibaba-family model
  appears.

## On free models

Of 5 free video models, 3 never answered. The two Nemotron models answered and were right on the easy
cues, but they lose tries to the free-tier rate limit (2 to 21% across the two rounds, at only 8 personas),
they do not play the persona, and one invents sound. We did not select a free model. They remain
useful as a zero-cost smoke test.

## Limits of this evidence

- **Small numbers.** 16 votes per model per clip. The free Nemotron 3.5 scored 16/16 on the blink clip
  while its own paid endpoint scored 11/16, which shows how much noise there is.
- **Easy cues.** A drone shot against a fixed camera is obvious. The cue the OLAF study depends on, a
  blink, was tested with one clip only, and with no matching clip without a blink.
- **The blink clip was sent too small.** A scaling bug shrank this portrait video to 272×480. It is
  fixed (the shorter side is now 480), but the blink numbers above come from the small version.
  A rerun at full size (see `findings-what-reviewers-saw.md`) did not change the picture: Muse ember,
  Elorian glimpse and Qwen 3.8 omni flash were 32 of 32, Gemini 4 hydrogen 29 of 32, and MiMo,
  MiniMax and Perceptron still missed the blink.
- **Persona and sound measures are keyword counts** over the written reasons and descriptions.
- **"Does this bot blink?" is open to interpretation.** A model can see the eyes close and still say
  it is not a blink.

## What is selected, and what is still to do

Selected for the Pool of 512, 128 reviewers each:

1. `google/gemini-4-hydrogen` (upstream Google AI Studio)
2. `meta/muse-ember`
3. `elorian/glimpse`
4. `qwen/qwen3.8-omni-flash` (upstream Alibaba)

Settings for all: temperature 0.7, up to 3000 output tokens, reasoning effort low.

Not yet done:

- **Apply it.** The running Pool still has the four starting models. Publishing the new Pool is one
  `build_pool` call and gives a new Pool version.
- **Confirm on a real blink calibration:** OLAF clips with and without a blink, at full resolution,
  with a question that asks whether the eyes close and reopen.
- **Add a silent-clip check** to calibration, and a "could not tell" answer for known-answer checks.

Data behind this document: `consortium-runs/benchmark-drone-01`, `consortium-runs/benchmark-wide-01`
and `consortium-runs/older-adults-01` (each has `dataset/votes.csv`; the benchmarks also have
`benchmark.csv`).
