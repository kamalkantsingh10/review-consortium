# Codebook

Pool version 5102c827cb23. Session s_g3bzw5om (study).

## Unit of analysis

The Persona card was NOT sent to the Model. A Reviewer's name, portrait and Persona attributes (profile, nars, age_band, gender, cultural_region, robot_experience, card) are for display only and did not reach the Model: every Reviewer of a Model received the same request.

A Reviewer is one Persona played by one Model. Reviewers that share a Model are NOT independent
participants: they share that Model's habits. Treat Reviewer, Model and Clip as crossed factors, and
report results split by Model. This tool computes tallies only; it does no statistics.

## votes.csv: one row per Trial (one request to one Reviewer)

| Column | Meaning |
|---|---|
| session_id, project, purpose | The Session. purpose is `study`, `poll` or `benchmark`; a poll is not research evidence. |
| pool_version | The version of the Reviewer Pool that answered. |
| test_id, test_name, kind, question | The Test. kind is `single` (one Clip) or `pair` (two Clips). |
| trial | `<reviewer>/<order>/<repeat>`. |
| reviewer | Reviewer ID. |
| model_id, model, family | The Model that plays this Reviewer. |
| profile | Big Five profile, H or L for Openness, Conscientiousness, Extraversion, Agreeableness, Neuroticism. |
| nars | Attitude to robots: `low` = at ease, `high` = uneasy. |
| age_band, gender, cultural_region, robot_experience | Persona attributes. |
| order | `a` for one Clip; `ab` or `ba` for the order a pair was shown in. |
| repeat | Repeat number, from 1. |
| clip_a, clip_b | Anonymized Clip IDs. A is the first Clip the caller sent. |
| status | `valid`, or why there is no Vote: `invalid`, `refused`, `failed` (after 3 tries). |
| choice | The Vote. For a pair: `A` or `B`, the Clip chosen, whatever side it was shown on. |
| position | For a pair: 1 if the chosen Clip was shown first, 2 if second. |
| correct_answer, correct | For a Calibration test: the known answer, and 1 or 0. Reviewers never saw it. |
| attempts | Tries used (1 to 3, plus any lost to a server stop). |
| seconds | Time the Model took, summed over tries. |
| cost_usd | What the provider charged, summed over tries. |
| cost_estimated | 1 if any try's cost was estimated because the provider reported none. |
| served_by | The provider and model that actually answered. |
| started, ended | UTC times. |
| calibration | For each cue the Test names: whether this Reviewer's Model passed calibration when the Test started. |
| description | What the Reviewer said it saw and heard. |
| comment | The Reviewer's stated reason. A Model's stated reason is illustration, not evidence of why it chose. |

## tests.csv: one row per Test. reviewers.csv: one row per Reviewer on the Board, with its Persona card.
