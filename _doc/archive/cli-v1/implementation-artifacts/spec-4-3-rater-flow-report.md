---
title: 'Story 4.3 — Rater-flow report'
type: 'feature'
created: '2026-10-03'
status: 'ready-for-dev'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_doc/implementation-artifacts/epic-4-context.md'
  - '{project-root}/_doc/implementation-artifacts/epic-4-code-map.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** A reviewer can't see who was dropped between "Personas generated" and "analyzed", or why. Screening exclusions sit in `board.db` and export exclusions sit in the CSV, with no single reconciled account.

**Approach:** `export` also writes `exports/<test>-rater-flow.csv` (long format, every count) and `exports/<test>-rater-flow.md` (one short table plus quota balance). Both are computed by the pure `core.rater_flow` from the same in-memory rows as the Export. Their sums are checked before anything is written.

## Boundaries & Constraints

**Always:**
- **Steps** (`core.rater_flow.STEPS`):
  `1_generated`, `2_fidelity_screened_out`, `3_perception_screened_out`, `4_trials_refused_or_failed`, `5_agents_excluded`, `6_analyzed`.
- **Sources.**
  - Steps 1–3 come from the Panel (`load_personas`) and the gate record written when the Test was opened: `board.screening.test_exclusions` and `test_stamps`.
  - For a main Test that record was decided from the frozen snapshot (4.1). For a gated pilot it came from `board.db` results. For an ungated pilot there is none, so steps 2–3 are 0.
  - The report states its screening source: `snapshot of lock v<n> (runs s1+s3)`, `board.db (runs s1+s3)` or `none (ungated pilot)`. Run IDs come from `screening_stamps.runs` and the version from `trials.lock_version`.
  - Steps 4–6 come from the Export rows and 4.2's `core.exclusions` result, the very objects the CSV is written from.
- **Units and counts.**
  - **Agents in** = the union of Agents with Trials and Agents in `screening_exclusions`.
  - Step 1: `persona` total = Panel size P, and `agent` total = Agents in A.
  - Steps 2–3 remove Agents by their single recorded reason. 3.3's precedence (perception over fidelity) decides, and each Agent is counted once.
  - Step 4 counts Trials: `in` = all Trials T, removed `refused` and `failed`.
  - Step 5 counts Agents: `in` = Agents with Trials R, removed `invalid_rate_above_max` and `catch_fail`.
  - Step 6 counts `agent` analyzed = R − step 5. It also counts `trial`: `in` = valid + invalid Trials, removed by one category each in the order `excluded_agent`, `invalid`, `catch`, and `analyzed` = the rest. That leaves the valid, non-catch Trials of non-excluded Agents.
- **CSV** `exports/<test>-rater-flow.csv`: columns `schema_version,step,unit,reason,dimension,attribute,value,count` (`RATER_FLOW_COLUMNS`), schema version `1`.
  - `unit` is `persona`, `agent` or `trial`.
  - `reason` is a reason code, `in` (entering the step), `all` (removed in total) or `analyzed`.
  - `dimension` is `total` (attribute and value empty), `model` (`model_id`), `persona` (attribute = the Export's `persona_<field>` column), `instrument` (step 3 only) or `condition` (Trial rows only; attribute = the Export's Condition column, value = the level, empty where the CSV cell is empty).
  - Every Agent-unit reason row is broken down by `model` and `persona`; every Trial-unit row also by `condition`.
  - Row order: step, unit, reason, then dimension order, then values as first seen. Zero counts are written for every reason a step defines, so the CSV shape doesn't depend on the data.
- **Checks** (`RaterFlow.check()`). Any failure raises `rater_flow_mismatch`, and no export file is written:
  - A = P × (number of Models among the Agents in);
  - A − step 2 `all` − step 3 `all` = R;
  - step 4: T − `all` = valid + invalid Trials;
  - step 5 `in` − `all` = step 6 `agent` `analyzed`;
  - step 6 `trial`: `in` − removed = `analyzed`;
  - for every step, reason and unit, the sum of each dimension's values equals the `total` row;
  - every removal row carries a reason code from the code map.
- **Markdown** `exports/<test>-rater-flow.md`: a title, the screening source line, one table (`Step | Agents | Trials | Reasons`) with the six steps, then "Quota balance after exclusions" (one table: `Attribute | Value | Generated | Analyzed`, in Agents), then "Analyzed Trials by Condition" (one table per Condition column, omitted when there is none). No other prose.
- **Writing.** `_write` is generalized to `(path, bytes)` items. The tidy CSV, attrition, Rater-flow CSV and Markdown are written together, after every check. Same state, same bytes.

**Never:** reading the Blinding key outside `stages/export`'s single `read_key` call; Conditions in steps 1–3 (Agents have none); re-running the eligibility gate at export; a separate count path that bypasses the Export rows.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Gated main | 16 Personas × 2 Models; m2 Agents fidelity-fail; 2 catch exclusions | step 1 A=32, step 2 16 (`fidelity_fail`, model m2), step 5 2, step 6 14 Agents | N/A |
| Perception per Instrument | m2 fails `pairwise_alive` | step 3 rows with `dimension=instrument`, `value=pairwise_alive` | N/A |
| Ungated pilot | no screening runs | steps 2–3 zero; source `none (ungated pilot)` | N/A |
| Refused and failed | 3 refused, 1 failed Trial | step 4 `refused` 3, `failed` 1, `all` 4 | N/A |
| Conditions | single-Clip and pairwise Trials | Trial rows by `motion`, `motion_a`, `motion_b` | N/A |
| No Condition | Clips pushed without one | no `condition` rows; no Condition table in the Markdown | N/A |
| Sums broken | a crafted inconsistent input to `core.rater_flow` | nothing written | `rater_flow_mismatch` |

</frozen-after-approval>

## Code Map

- `src/consortium/stages/export.py` -- `_read_board` (also read `test_exclusions` and `test_stamps` in the same read transaction), `_condition_columns`, `_condition_value`, `_write`, `export_test`; plus `rater_flow_paths`.
- `src/consortium/board/screening.py` -- `test_exclusions`, `test_stamps` (3.3).
- `src/consortium/core/personas.py` -- `attribute_values`, `attribute_names`.
- `src/consortium/core/exclusions.py` -- 4.2's `Exclusions`. `src/consortium/core/rater_flow.py` -- new.

## Tasks & Acceptance

**Execution:**
- [ ] `core/rater_flow.py` -- `STEPS`, `RATER_FLOW_COLUMNS`, `rater_flow(...)`, `RaterFlow.check()`, `to_markdown(...)`. Pure; inputs are plain rows (Agent, Persona, Model, state, catch, Condition cells), the gate record, the Panel and the exclusions.
- [ ] `stages/export.py` -- gather the inputs, generalize `_write`, write both files.
- [ ] `docs/INTERFACE.md` -- an `exports/<test>-rater-flow.csv` / `.md` section (columns, steps, reasons, the checks), the Study folder layout, and the error code `rater_flow_mismatch`.
- [ ] `tests/test_rater_flow.py` -- the pure checks, one per Matrix row. An end-to-end test with the Fake rater on a gated main Test that recomputes steps 4–6 from the tidy CSV alone (Agents and Trials per step and reason, by Model, Persona attribute and Condition) and asserts equality with the Rater-flow CSV.

**Acceptance Criteria:**
- Given any Export, then every Rater-flow check holds and every removal has a reason code.
- Given the tidy CSV alone, then every step 4–6 count of the Rater-flow CSV can be reproduced from it.
- Given an Export, then the `persona` rows of steps 1 and 6 give the quota balance after exclusions per attribute.

## Design Notes

Steps 2–3 read the decision the gate actually recorded instead of re-deriving it from the snapshot. For a main Test that decision was made from the snapshot under the lock, so it is the same evidence AD-12 asks for, and it can't drift.

Example Markdown:

```text
# Rater flow: main (main)

Screening source: snapshot of lock v2 (runs s1+s2)

| Step | Agents | Trials | Reasons |
|---|---|---|---|
| 1. Personas generated | 16 Personas, 32 Agents | | |
| 2. Fidelity-screened out | 16 | | fidelity_fail 16 |
| 3. Perception-screened out | 0 | | |
| 4. Trials refused or failed | | 4 of 128 | refused 3, failed 1 |
| 5. Agents excluded | 2 | | catch_fail 2, invalid_rate_above_max 0 |
| 6. Analyzed | 14 | 92 | |
```

## Verification

**Commands:**
- `uv run pytest -q tests/test_rater_flow.py tests/test_export.py` -- expected: all pass
- `uv run pytest -q && uv run ruff check src tests && uv run lint-imports` -- expected: clean
