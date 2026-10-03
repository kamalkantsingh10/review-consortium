---
title: 'Story 4.2 — Catch trials and exclusions'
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

**Problem:** Nothing detects an inattentive or non-perceiving Agent in a pilot or main Test. The Export's `excluded` column is always `false`, so an analyst has to invent exclusion rules after seeing the data.

**Approach:** Let a Test YAML mark target Clips or Clip pairs as Catch trials with expected answers. They are planned and rendered exactly like other Trials. At export, the pure `core.exclusions` flags every row of an Agent whose invalid-answer rate or catch-failure rate exceeds the `study.yaml` threshold. A new `catch` column marks catch Trials.

## Boundaries & Constraints

**Always:**
- **Test YAML `catch:`** (pilot and main only; default `[]`). Each entry is `{instrument, item, clips, expected}`, the same shape as a perception check.
  - `instrument` is one of the Test's Instruments; `item` is one of its Item ids, of type `likert` or `pairwise`.
  - `clips` are Clip IDs that are all among the Test's `clips`.
  - A **single-Clip** Instrument takes exactly 1 Clip. `expected` is one valid answer or a non-empty list of valid answers, all accepted.
  - A **pairwise** Instrument takes exactly 2 Clips. `expected` is the Clip ID that should be chosen.
  - The same `(instrument, item, clips set)` may appear only once.
  - Anything else, including `catch:` in a screening Test, is `config_invalid: catch.<i>...`, checked in `config.load.load_test` (`_check_catch`).
  - Catch Clips are ordinary targets, so practice/target disjointness and `clip_kind_overlap` apply unchanged.
- **Which Trials are catch Trials.** For a single-Clip entry, every Trial of that Instrument on that Clip, for every Agent and Repeat. For a pairwise entry, every Trial of that Instrument whose `pair_id` is that pair, in both positions. A Trial matched by several entries is one catch Trial, and it passes only if every matching entry passes.
- **Pass.** The Trial is `valid`, and each matching entry's Item answer is in `expected` (single-Clip), or the chosen Clip ID equals `expected` (pairwise, via the option-to-Clip mapping used by the Export `response`).
- **Indistinguishable (FR19, AD-2).** `catch:` is read only by `config.load` (validation) and `stages/export` (scoring). `core.plan.plan_test`, `core.render`, the Archive, `board.db` and every Rater never receive it. Adding, removing or editing `catch:` leaves the plan and the dry-run `requests sha256` byte-identical.
- **Threshold.** `thresholds.catch_fail_max` (0–1, default `0.2`, written into the template `study.yaml` beside `invalid_rate_max`).
- **Exclusion rule** (`core.exclusions.exclude`, pure). Per Agent, over all its Trials of the Test:
  - `invalid_rate = core.validate.invalid_rate(states)`, i.e. invalid / (valid + invalid), the one definition.
  - `catch_rate = catch_failed / catch_valid`, counting only catch Trials that ended `valid`. With no valid catch Trial it is undefined, and there is no catch exclusion.
  - The reason is `invalid_rate_above_max` when `invalid_rate > invalid_rate_max`, else `catch_fail` when `catch_rate > catch_fail_max`, else none. One reason per Agent.
  - Same rule for pilot and main Exports.
- **Export changes** (`stages/export.py`):
  - `EXPORT_SCHEMA_VERSION = 2`.
  - New column `catch` (`true`/`false`) right after `status`.
  - `excluded` (`true`/`false`) and `exclusion_reason` (the code, or empty) are filled on **every** row of an excluded Agent; rows are never dropped.
  - Export reads the registered `tests/<name>.yaml` through `load_test` (bytes must equal the registered SHA-256, else `test_exists`) after the Panel and Instrument checks and before the Blinding key is read.
  - The existing stderr `invalid_rate` / `invalid_rate_above_max` lines are unchanged.
- **Determinism.** Same state, same bytes.

**Never:** catch information in `board.db`, the Archive, a request, a log line or `status`; dropping rows; computing exclusions anywhere but at export; a second invalid-rate formula; a Fake rater change.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Blind requests | the same Test with and without `catch:` | identical dry-run digest and Trial rows | N/A |
| Catch passed | Agent answers `animacy_1 = 1`, expected `[1, 2]` | `catch=true`, not excluded | N/A |
| Catch failed | 2 of 2 valid catch Trials failed, max 0.2 | every row of the Agent `excluded=true`, `catch_fail` | N/A |
| At threshold | rate equals the max | not excluded | N/A |
| Invalid-rate | invalid 2 of 10 > 0.05 | `invalid_rate_above_max`, even if the catch also failed | N/A |
| Catch not answered | every catch Trial refused or invalid | no catch exclusion (rate undefined) | N/A |
| Pairwise catch | pair (a, b), expected a, both positions | both Trials scored via the chosen Clip | N/A |
| Bad entry | Clip not in `clips`, 2 Clips on a Likert Instrument, `free_text` Item, `expected` out of range, duplicate | push refused | `config_invalid: catch.<i>...` |
| Screening Test | `catch:` in `kind: screening` | push refused | `config_invalid: catch` |
| Edited Test file | registered file changed before export | nothing written | `test_exists` |

</frozen-after-approval>

## Code Map

- `src/consortium/config/models.py` -- `PerceptionCheck` (mirror it), `TestConfig` (add `catch`, and a validator rejecting it outside pilot and main), `Thresholds` (add `catch_fail_max`).
- `src/consortium/config/load.py` -- `load_test`, `_check_checks` (pattern for `_check_catch`).
- `src/consortium/core/validate.py` -- `invalid_rate`. `src/consortium/core/exclusions.py` -- new.
- `src/consortium/stages/export.py` -- `TAIL_COLUMNS`, `_rows`, `_response` (option → Clip), `export_test`.
- `src/consortium/templates/study/study.yaml`, `docs/schema/*.schema.json` (regenerate).

## Tasks & Acceptance

**Execution:**
- [ ] `config/models.py`, `config/load.py` -- `CatchTrial`, `TestConfig.catch`, `Thresholds.catch_fail_max`, `_check_catch`.
- [ ] `core/exclusions.py` -- `catch_trials`, `catch_passed`, `exclude`, `AgentQuality`, `REASONS`; pure, with plain mappings in.
- [ ] `stages/export.py` -- schema 2, the `catch` column, the filled exclusion columns, and the Test YAML read.
- [ ] `templates/study/study.yaml` -- `catch_fail_max: 0.2` with a comment. `templates/study/tests/example.yaml` -- a commented `catch:` example. Then regenerate `docs/schema`.
- [ ] `docs/INTERFACE.md` -- the `catch` field in `tests/<name>.yaml`; `catch_fail_max` in `study.yaml`; Export schema version 2 with the `catch`, `excluded` and `exclusion_reason` meanings and the exclusion rule; `test_exists` added for export. Remove the line "a later epic fills its columns without changing the version".
- [ ] `tests/test_exclusions.py` (pure) and `tests/test_export_catch.py` -- one test per Matrix row. Offline: the Fake rater answers at random, so the test recomputes the expected flags with `core.exclusions` from the stored answers and asserts the Export equals them; pick a seed so at least one Agent is excluded and one is not. `fake.invalid_rate` drives the invalid-rate case.

**Acceptance Criteria:**
- Given an Export, then for every Agent, `excluded` and `exclusion_reason` can be recomputed from that Export alone: its `status`, `catch`, `response` columns and the Test YAML.
- Given any Export row, then the row count equals that of the same Test exported without exclusions (nothing dropped).
- Given a dry run with and without `catch:`, then `requests sha256` is equal.

## Design Notes

Invalid-rate wins the precedence: an Agent that can't answer in format can't be judged on attention. Only valid catch Trials count toward the catch rate, so one failure never counts twice. A pairwise catch entry marks only the Trials of that pair; the catch Clips' other pairs stay ordinary data. INTERFACE should advise using dedicated catch Clips with single-Clip Instruments.

## Verification

**Commands:**
- `uv run pytest -q tests/test_exclusions.py tests/test_export_catch.py tests/test_export.py tests/test_push_test.py` -- expected: all pass
- `uv run pytest -q && uv run ruff check src tests && uv run lint-imports` -- expected: clean
