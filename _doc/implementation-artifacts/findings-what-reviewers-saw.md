# Findings: what the reviewers said they saw, and why they voted

Date: 2026-12-05. Companion to `model-selection.md`.

## Summary

We read every answer the reviewers gave in the first day of live runs: 1,824 trials across 25 models,
of which 1,637 produced a valid answer. Each valid answer has three parts: a description of what the
reviewer saw and heard ("saw"), a vote, and a reason ("why"). Reading "saw" and "why" next to the
votes gave seven findings that the vote counts alone would not have shown.

1. **The description tells apart "did not see it" from "saw it and judged differently".** These look
   identical in a vote count.
2. **OLAF's blink lasts about an eighth of a second.** Some models never register it, and sending a
   sharper picture did not help. This points to how those models sample video, not to resolution.
3. **Wording changes the answer.** "Does this bot blink?" and "Do the robot's eyes close and reopen?"
   get different votes from the same model on the same clip.
4. **Some models invent sound** on clips that are completely silent. Many others never mention sound
   at all.
5. **Wrong answers come with invented detail.** Every wrong vote on the fixed-camera clip described
   camera movement that is not in the clip.
6. **Only about half the models play the persona.** The rest answer as a neutral observer whatever
   the persona card says.
7. **"Could not tell" is almost never used.** Models that miss the blink say a confident No.

The practical conclusions are at the end.

## What was read

| Run | Folder under `consortium-runs/` | Trials | Valid |
|---|---|---|---|
| Board of 32 older reviewers, 4 tests | `older-adults-01` | 160 | 160 |
| Model round 1: 9 models, 2 clips | `benchmark-drone-01` | 288 | 190 |
| Model round 2: 22 models, 3 clips | `benchmark-wide-01` | 1,056 | 967 |
| Blink rerun at full resolution: 10 models, 2 questions | `benchmark-blink-fullres-01` | 320 | 320 |

The clips:

- **Drone clip:** an aerial shot rising over a city, 19 s, no sound at all.
- **Fixed clip:** a lakeside time-lapse from a fixed camera, 17 s, no sound at all.
- **OLAF clip:** OLAF running through its emotions, 40 s, portrait, with quiet motor sound.

Every reviewer is asked the same way: describe first, then vote, then give a reason. Findings 4 and 6
are keyword counts over those texts, so they are approximate; where a number comes from a keyword
count this is said.

## Finding 1: the description separates not seeing from seeing differently

On the first OLAF run, 47 of 351 valid answers to "Does this bot blink?" were No. Sorted by what the
reviewer wrote:

| Model | No votes | Reported no closing at all | Saw the eyes close, judged it not a blink |
|---|---|---|---|
| MiniMax m3 | 15 | 15 | 0 |
| MiMo 2.6 pro | 12 | 8 | 4 |
| Perceptron mk1.5 | 8 | 7 | 1 |
| Nemotron 3.5 super (paid) | 5 | 5 | 0 |
| Ling 3.0 flash | 4 | 4 | 0 |
| Nemotron nano omni (free) | 2 | 2 | 0 |
| Gemini 3.5 flash lite | 1 | 1 | 0 |

Two examples of each kind:

- Did not see it (MiniMax): "The blue circles representing the eyes remain constantly lit throughout
  the video without any change in state, so the robot does not blink."
- Saw it, judged differently (MiMo): "The eyes changed shapes to look happy or surprised, but I
  watched very carefully and they never blinked close and open fast like a real person."

The first is a failure of perception. The second is a view about what counts as a blink, which is a
legitimate answer from a reviewer. A vote count treats both as "No". This is the main reason to keep
the describe-first step and to keep the texts in the dataset.

## Finding 2: the blink is very short, and resolution was not the problem

We checked the clip frame by frame. The eyes do close and reopen: for example at about 10.4 s and
again at about 19.3 s, the eye narrows to a thin line and is open again within three frames at 24
frames per second. That is roughly an eighth of a second. The same clip also contains longer
expression changes (half-closed lids, crescents, colour changes) that last a second or more.

The first OLAF runs were sent too small. A scaling bug shrank this portrait video to 272×480; it is
now sent at 480×848, about three times the pixels. We reran the six models that had hesitated, plus
the four selected ones, at the larger size:

| Model | "Blink?" Yes, small clip | "Blink?" Yes, full size | "Eyes close and reopen?" Yes, full size |
|---|---|---|---|
| Muse ember | 16/16 | 16/16 | 16/16 |
| Elorian glimpse | 16/16 | 16/16 | 16/16 |
| Qwen 3.8 omni flash | 16/16 | 16/16 | 16/16 |
| Gemini 4 hydrogen | 16/16 | 15/16 | 14/16 |
| Nemotron nano omni (free) | 14/16 | 15/16 | 16/16 |
| Ling 3.0 flash | 12/16 | 13/16 | 9/16 |
| Nemotron 3.5 super (paid) | 11/16 | 12/16 | 14/16 |
| MiMo 2.6 pro | 8/16 | 2/16 | 8/16 |
| Perceptron mk1.5 | 8/16 | 4/16 | 7/16 |
| MiniMax m3 | 1/16 | 0/16 | 0/16 |

The larger picture did not rescue any model. MiniMax went from 1 to 0, and with the plainest possible
question still answered No 16 times out of 16, writing that the eyes "stay illuminated and open
throughout". One Perceptron answer said "the video appears to be a still image with no movement".

The likely cause is that these models look at only a few frames of the video, for example one per
second, so a three-frame blink falls between the frames they see. We have not confirmed how each
model samples video; that is an inference from the answers.

This matters for the OLAF study directly. Blinks, micro-movements and saccades are fast. A model that
sees one frame per second cannot review them, however good it is at slow cues such as a drone shot.

Gemini 4 hydrogen is worth a note: it gave 3 No votes in 32 at full size, each time describing the
eyes as squinting but "never actually closed completely". It sees the event; it is strict about what
it calls closed.

## Finding 3: the wording changes the answer

The same ten models saw the same clip with two questions. For MiMo the difference is large:

- "Does this bot blink?": 2 Yes of 16.
- "Do the robot's eyes close and reopen at any point?": 8 Yes of 16.

So MiMo sees the closing in about half its answers, and even then usually does not call it a blink.
Its reasons say so: "it never performs a quick closing and opening motion that would be considered a
blink". Ling moved the other way (13 Yes for "blink", 9 for "close and reopen"), which shows the
effect is not a simple one.

"Blink" is a word with a judgement inside it. A question for a perception check should describe the
event ("close and reopen"); a question about impression ("does it seem alive?") can stay open.

## Finding 4: some models invent sound

The drone and fixed clips have no sound at all (measured at -91 dB, digital silence). Share of
answers on those clips that report hearing something, and share that say the clip was silent
(keyword counts):

| Model | Claimed a sound | Said it was silent | Answers |
|---|---|---|---|
| Muse spark 1.3 | 28% | 62% | 32 |
| Nemotron nano omni (free) | 10% | 0% | 63 |
| Qwen 4 35b | 9% | 19% | 32 |
| Qwen 3.8 omni flash | 6% | 30% | 96 |
| MiMo 2.6 pro | 3% | 1% | 96 |
| Kimi k3.1 pro | 3% | 31% | 32 |
| Muse wonder | 0% | 84% | 96 |
| Gemini 4 hydrogen | 0% | 75% | 96 |
| Muse ember | 0% | 69% | 32 |
| Elorian glimpse | 0% | 16% | 32 |
| GLM, Seed, Step, MiniMax, Perceptron, Nemotron 3.5 | 0% | 0 to 9% | 32 to 63 each |

Examples of invented sound: "The only sound was the gentle lapping of water and a soft breeze" (Qwen
3.8 omni) and "A low-pitched ping followed by a bright ding sound is heard" (Nemotron nano).

Two different problems show here. Some models make up plausible sound. Others never mention sound in
either direction, which suggests they do not process the audio track. On the OLAF clip, which does
have motor sound, 51 of 351 descriptions mentioned whirring and 33 mentioned clicks; almost all of
those came from the Gemini and Muse families.

For OLAF, motor and voice sounds are part of what makes it seem alive. Only Gemini 4 hydrogen, Muse
wonder and Muse ember showed both that they notice silence and that they hear real sound.

## Finding 5: wrong answers come with invented detail

The fixed clip was filmed from a fixed position at water level. There were 16 wrong Yes votes ("this
is a drone shot") in the wide round. All 16 describe camera movement that does not exist:

- "the camera gliding low and steady over the rippling water"
- "a smooth forward-moving aerial view of a lake"
- "The camera moved smoothly over the water towards the boat"

Correct answers describe what is there, often with detail that is easy to verify: "The camera does
not move at all and sits right next to a wooden post".

The same pattern holds on the blink clip: models that miss the blink state that the eyes "remain
constantly lit". A model does not say "I am not sure"; it describes a clip that fits its vote. So a
description that contradicts the clip is a reliable sign of a bad answer, and it can be checked by a
person, or by a second model, without knowing the vote.

## Finding 6: only some models play the persona

Half the reviewers are described on their card as uneasy with robots, half as at ease. Share of each
group whose reason mentions unease (words such as uneasy, wary, unsettling; a keyword count):

| Model | Uneasy reviewers who say so | At-ease reviewers who say so |
|---|---|---|
| Muse wonder | 77% | 3% |
| Qwen 3.8 omni flash | 70% | 3% |
| Elorian glimpse | 62% | 0% |
| Gemini 4 hydrogen | 60% | 10% |
| Muse ember | 58% | 0% |
| Muse spark 1.3 | 50% | 0% |
| Qwen 4 35b | 29% | 0% |
| Gemini 3.5 flash lite | 21% | 0% |
| Kimi, Ling, GLM | 12 to 17% | 0% |
| Gemini 3.8 flash, MiniMax, Perceptron, Step, MiMo | 3 to 4% | 0 to 4% |
| Seed, Nemotron (all three) | 0% | 0% |

Across all models: 29% of uneasy reviewers mention unease, against 2% of at-ease reviewers.

A typical in-persona reason (Qwen 3.8 omni, uneasy reviewer, on the drone clip): "It's a fresh and
beautiful angle, even if robotic flying devices like this still make me a little uneasy up close."
A typical neutral one (Seed): "The steady elevated vantage point over the open water matches the
perspective typical of footage captured by a hovering or slowly moving drone."

Three further observations:

- **The persona did not bend the factual votes.** On the blink clip, No votes came from 26 uneasy and
  21 at-ease reviewers, and from all four age groups in proportion. That is the right behaviour for a
  perception question.
- **Children sound like children.** Reviewers aged 8 to 12 use shorter words (4.1 letters on average
  against 4.6 to 4.7 for adults) and childlike reasons: "like a little robot bird". One invented a
  relative: "My big brother told me that cameras that fly up in the air like birds are called
  drones". The children's card wording is still a draft that has not been approved.
- **Few reviewers recite their card.** Phrases such as "As someone who has never worked with robots"
  appear in 15% of Elorian's reasons, 7% of Qwen 3.8 omni's, and 0 to 4% elsewhere.

For a factual question a neutral model is harmless. For the questions the paper is about, such as
which robot seems more alive, a model that ignores the persona turns its 128 reviewers into copies
of one rater, and the demographic breakdowns would mean nothing.

## Finding 7: "Could not tell" is almost never used

In the full-size rerun every reviewer could also answer "Could not tell". It was chosen 3 times in
320 (twice by Ling, once by the paid Nemotron). MiniMax, which missed the blink in all 32 answers,
never used it.

So the third answer does not catch models that miss a cue: they are confident. It is still worth
having, because it gives an honest way out for a reviewer who is genuinely unsure, and one Ling
answer used it exactly that way: "I could not see clearly if they were closing and opening or just
changing expressions". But it is not a substitute for known-answer checks.

## What this means

**For choosing models.** The four selected in `model-selection.md` held up at full size: Muse ember,
Elorian glimpse and Qwen 3.8 omni flash were 32 of 32, and Gemini 4 hydrogen 29 of 32. MiMo, MiniMax
and Perceptron should not review OLAF clips at all.

**For calibration.** A model must pass checks on the kind of cue the study uses. Passing a slow cue
(a drone shot) says nothing about a fast one (a blink). Calibration needs:

1. A fast-cue pair from OLAF: the same shot with a blink and without one.
2. An expression-only clip: eyes that change shape but never close, to catch models that say Yes to
   everything.
3. A silent clip, to catch invented sound.

**For writing questions.** Perception checks should describe the event, not name it. Impression
questions can stay open, and there the persona is supposed to matter.

**For the dataset.** Keep "saw" and "why" for every trial. They are what let us separate perception
from interpretation, and what exposed invented sound and invented camera movement.

**For the video itself.** Frame rate may matter more than resolution. Worth testing: sending a blink
clip slowed to half speed, or a short clip cut around the event, and seeing whether the models that
missed it then see it.

## Limits

- Each model has 16 to 48 answers per clip, from the same 8 personas. That is enough to see large
  differences (0 of 16 against 16 of 16), not small ones.
- One OLAF clip, and no matching clip without a blink, so we cannot yet measure false Yes answers on
  blinks.
- The persona and sound figures are keyword counts over free text. They will miss paraphrases and
  occasionally count a word used in another sense.
- The explanation in finding 2 (sparse frame sampling) is inferred from the answers, not confirmed
  from the providers' documentation.
- Total spend on OpenRouter for all four runs was about $7.80.
