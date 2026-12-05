---
title: 'Story 4.4 — Reporting manifest'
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

**Problem:** A methods section needs Model versions, builds, access dates, settings, seeds, prompts, the lock, the Panel's origin, data flows and costs. Today these are scattered across `study.yaml`, `board.db` and the Archive, so the author would reconstruct them from memory.

**Approach:** `export` also writes `exports/<test>-manifest.md`, rendered by the pure `core.manifest.render_manifest` from facts the stage gathers from `board.db`, the Archive, the config and the lock. Every tool-owned item is filled. The GUIDE-LLM items only the author can supply are listed at the end. The manifest also reports a re-issue check, which `consortium verify TEST` exposes on its own (deferred item from 1.8).

## Boundaries & Constraints

**Always:**
- **Sections, in order; each is always present, with `none` when empty:**
  1. **Header.** Test name and kind, `consortium` version, Export schema version, `PROMPT_FORMAT`.
  2. **Protocol lock.**
     - The lock version this Export ran under (the Trials' `lock_version`; `not locked (pilot)` when NULL).
     - A table of every `protocol_locks` row: version, `frozen_at`, combined hash, package version.
     - `files now: match lock v<n>`, or the `lock_mismatch` text from `config.lock.verify_lock` (`no lock` when absent).
  3. **Models** (the Test's Models with Trials). One row per Model: id, provider, pinned `model`, reported builds (distinct `model_build` of the Test's archived responses, with counts), first and last access (min and max `sent_at` of the Test's attempts, UTC date).
  4. **Settings and seeds.**
     - Per Model, the settings sent, as the distinct archived response `settings`. A setting with `documented: false` is marked `undocumented by provider` (AD-14).
     - A Model with no archived settings (the Fake rater) shows `settings_view` from `study.yaml`, marked `from study.yaml`.
     - Also `max_output_tokens`, `study.yaml` `seed`, the derivation rule (AD-10), and "per-row seeds: Export column `seed`".
  5. **Sessions, Trials and attempts.** Repeats per Session, Sessions, Trials by terminal state, attempts dispatched, retries (attempts − Trials started), Prompt variants used.
  6. **Prompts.**
     - The fixed composition order and strings of `core.prompt` (Persona card, instructions, Practice, targets, prompt variant, Items, response schema) with `PROMPT_FORMAT`.
     - Per Instrument: name, version, citation, instructions, each Prompt variant text, and the Items as canonical JSON.
     - The card-wording SHA-256.
     - "Every request verbatim: `archive/requests.jsonl`, <n> lines for this Test."
  7. **Panel.** Either `copied from <source_study> (source hash <h>) on <date>`, when the latest `panel_copies` row's `panel_hash` equals the current hash of `panel/personas/`, or `generated` with `meta.json`'s seed, `frame_sha256`, `generator_version` and design. Then the Persona count.
  8. **Screening.**
     - Thresholds (`persona_fidelity_min`, `perception_min`, `invalid_rate_max`, `catch_fail_max`).
     - The deciding run IDs (`screening_stamps.runs`).
     - Every screening run (ID, kind, status, `superseded_by`, imported `source_study`), so threshold shopping stays visible.
  9. **Exclusions.** Counts per reason, and a pointer to `<test>-rater-flow.md`.
  10. **Data handling (NFR9).** Providers that received this Test's Clips: the distinct providers of Models with a dispatched attempt, `fake` excluded, giving `none (Fake rater only)` when that leaves nothing. The same list for the whole Study. A sentence that consent and ethics for the Clip content are the Study's responsibility.
  11. **Cost.** Committed spend of the Test's Trials and of the Study (ledger). Every `ceiling_changes` row: time, previous, new, Test, command.
  12. **Re-issue check.** `engine.run.verify_reissue`. Success: `<n> archived requests re-render byte-identically`. A `ConsortiumError` gives `failed: <code>: <message>`. A failure never blocks the export.
  13. **Author items (GUIDE-LLM).** `core.manifest.AUTHOR_ITEMS`, each as an unchecked `- [ ]` line, marked provisional until Kamal confirms the checklist (Decision 2).
- **SM-2.** No tool-owned field shows a placeholder or "fill in". A unit test renders the manifest of a Fake-rater main Test and asserts that no section except 13 contains `TODO`, `fill in` or an empty table cell where the tool owns the value.
- **Panel provenance (migration 9 `m9_panel_copies`).** `panel copy` (3.4) inserts one `panel_copies(copied_at, source_study, source_hash, panel_hash, personas)` row in its existing import transaction (`board.screening.record_panel_copy`). This works with or without imported results. `panel_hash` = `sha256_json({file: sha256})` over the copied `panel/personas/` files.
- **`consortium verify TEST [--study PATH]`.** `stages/open.verify_test` takes the lease and runs `engine.run.verify_reissue`. stdout: `verified <n> archived requests of <test>`. Errors: `reissue_mismatch`, `test_not_open`, `study_busy`, `unknown_test`. `stages/open.check_reissue` keeps its signature and delegates.
- **Export stays read-only, lease-free and deterministic.** The manifest carries no generation timestamp. All five files are written together (4.3's `_write`).

**Never:** API keys, `api_key_env` values, Conditions or Blinding-key content in the manifest; a manual field for a tool-owned item; a new lease in `export`; failing an export because the re-issue check failed.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Fake main Test | locked v2, Fake m1 | lock v2 plus the version table; settings `from study.yaml`; providers `none (Fake rater only)`; re-issue `<n>` lines | N/A |
| Gemini Model | archived `settings` with `seed: documented false` | `seed … undocumented by provider` | N/A |
| Pilot | no lock | `not locked (pilot)`; table lists existing versions or `none` | N/A |
| Re-frozen | v1, v2; Trials under v1 | ran under v1; files now `lock_mismatch …` or `match lock v2` | N/A |
| Copied Panel | `panel copy` with no results | `copied from ../source (source hash …)` | N/A |
| Regenerated after copy | `personas generate --force` after a result-less copy | `generated` (hash differs) | N/A |
| Ceiling raised twice | 2 `ceiling_changes` rows | both listed | N/A |
| Re-issue drift | pilot `study.yaml` temperature edited after the Run | export succeeds; `failed: reissue_mismatch: …` | N/A |
| `verify` | finished Test | `verified 128 archived requests of main` | N/A |
| `verify` while dispatching | another dispatcher holds the lease | nothing checked | `study_busy` |

</frozen-after-approval>

## Code Map

- `src/consortium/stages/export.py` -- gather the facts, write the manifest through `_write`.
- `src/consortium/stages/open.py` -- `check_reissue` (delegate), `verify_test`. `src/consortium/engine/run.py` -- `verify_reissue`, built from `load_test_context`, `load_resumable_trials` and `check_reissue_lines`; export passes its own `ConfigReader`.
- `src/consortium/board/queries.py` -- `manifest_facts`. `src/consortium/board/locks.py` -- `list_locks` (4.1). `src/consortium/board/screening.py` -- `list_runs`, `test_stamps`, `record_panel_copy`, `latest_panel_copy`.
- `src/consortium/board/db.py` -- `m9_panel_copies`. `src/consortium/stages/panel_copy.py` -- insert the row.
- `src/consortium/archive/jsonl.py` -- `read_responses`, `read_requests`. `src/consortium/core/prompt.py` -- the fixed strings. `src/consortium/core/hashes.py` -- `settings_view`, `sha256_json`.
- `src/consortium/config/lock.py` -- `verify_lock`, `read_lock` (4.1). `src/consortium/core/manifest.py` -- new.
- `src/consortium/cli.py` -- `verify`.

## Tasks & Acceptance

**Execution:**
- [ ] `core/manifest.py` -- `ManifestFacts`, `AUTHOR_ITEMS`, `render_manifest` (pure Markdown, simple tables).
- [ ] `board/db.py`, `board/screening.py`, `stages/panel_copy.py` -- migration 9 and the copy record.
- [ ] `board/queries.py` -- `manifest_facts(conn, test)` in one read transaction.
- [ ] `engine/run.py`, `stages/open.py`, `cli.py` -- `verify_reissue`, `verify_test`, `consortium verify`.
- [ ] `stages/export.py` -- the facts (board, Archive, config, lock, re-issue) and the manifest file.
- [ ] `docs/INTERFACE.md` -- the `verify` command; `exports/<test>-manifest.md` (sections, deterministic, re-issue non-fatal); `panel_copies` in `board.db`; `panel copy` writes it.
- [ ] `tests/test_manifest.py` -- one test per Matrix row (Fake rater; recorded Gemini settings injected into the Archive fixture for the undocumented case) and the SM-2 test. `tests/test_panel_copy.py` -- the new row.

**Acceptance Criteria:**
- Given an Export of a Fake-rater main Test, then every section 1–12 is filled from the tool, and section 13 lists the author items.
- Given the same state exported twice, then the manifest bytes are identical.
- Given a Panel copied from another Study, then the manifest names the source Study and hash.
- Given `consortium verify TEST` on a finished Test, then it prints the same count as the manifest's re-issue section.

## Design Notes

Provisional `AUTHOR_ITEMS`, to be confirmed against the published GUIDE-LLM checklist (PRD Q2, addendum A4):
- why LLM raters were used and what claims they support;
- human validation or a human benchmark, and the agreement measure;
- the rationale for the Persona frame and the Panel size;
- the pre-registration record (where `protocol.md` and the lock hash were registered);
- the analysis plan: unit of analysis, Repeats, exclusions (NFR-10);
- data and code availability (repository, DOI, Archive sharing);
- limitations: model bias, stereotyping, construct validity;
- ethics and consent for the Clip content and the provider data terms.

## Verification

**Commands:**
- `uv run pytest -q tests/test_manifest.py tests/test_panel_copy.py tests/test_resume.py` -- expected: all pass
- `uv run pytest -q && uv run ruff check src tests && uv run lint-imports` -- expected: clean
