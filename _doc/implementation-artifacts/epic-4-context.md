# Epic 4 Context: Defensible results and release

<!-- Compiled from planning artifacts and the code as built at 0c73043. Edit freely. -->

## Goal

Make every main-Test result defensible, then release the tool. `consortium protocol freeze` locks everything that shapes data, and a main Test opens only while the lock still matches. Catch trials with known answers exclude inattentive Agents at export, with flagged rows and never dropped ones. Every Export ships with a CONSORT-style Rater-flow report whose counts reconcile with the Export, and with a Reporting manifest that fills every tool-owned GUIDE-LLM item. Lena can install the tool from the README and run a bundled example Study end to end with the Fake rater in minutes.

## Stories

- Story 4.1: Protocol freeze and main-Test gate
- Story 4.2: Catch trials and exclusions
- Story 4.3: Rater-flow report
- Story 4.4: Reporting manifest
- Story 4.5: README, license and example Study

## Requirements & Constraints

- **Lock (FR13, AD-8).** `consortium protocol freeze` writes the screening snapshot `panel/screening.json`, then `protocol.lock`: a per-file SHA-256 map, the `consortium` package version, a combined hash and a lock version. It covers `protocol.md`, `study.yaml`, `prices.yaml`, the registered main and screening Test files, every Instrument file in use (built-ins included) and every file under `panel/`. The cost ceiling is not locked (AD-9). Re-freezing creates a new version, and every version is kept in `board.db` for the manifest.
- **Main gate.** `open`, `open --resume` and `open --dry-run` of a `main` Test re-hash and refuse on any difference (`lock_mismatch`, naming each changed file). The one exception is a dry run of a never-frozen main Test, which plans with the warning `protocol_not_frozen`, so the cost can be previewed before freezing. Each main Trial stores its lock version. The Epic 1 refusal `protocol_lock_unavailable` is retired. Pilot and screening Tests open at any time.
- **After a freeze.** Pilots, screening runs and `panel copy` stay allowed. A main Test is gated against the **frozen snapshot**, never against newer `board.db` results, so screening after a freeze changes nothing for main Tests until the next freeze. `personas generate` is already blocked by `panel_in_use` once any screening result exists, and any change under `panel/` breaks the lock anyway. No new "frozen" refusal is added.
- **Protocol template (FR26).** `consortium init` writes a `protocol.md` whose sections cover Panel, Screening thresholds, Instruments, Catch trials, Exclusions, Repeats and Cross-Model replication.
- **Catch trials (FR19).** A pilot or main Test may list `catch:` entries (Clip or Clip pair, Instrument, Item, expected answer). Catch Clips are ordinary targets: they are planned, randomized and rendered like any other Trial, so a request never shows whether it is a catch Trial (AD-2). Catch metadata lives only in the Test YAML. It never enters `board.db`, the Archive, a `TrialRequest` or a log.
- **Exclusions (AD-12).** These are computed only at export, by the pure `core.exclusions`. An Agent is excluded when its invalid-answer rate exceeds `thresholds.invalid_rate_max` (`invalid_rate_above_max`), or else when its catch-failure rate exceeds `thresholds.catch_fail_max` (`catch_fail`). Each Agent gets one reason. Rows are flagged (`excluded`, `exclusion_reason`), never dropped, and a new `catch` column marks catch Trials (Export schema version 2).
- **Rater-flow (FR20, FR4).** Export also writes `exports/<test>-rater-flow.csv` and `.md`, with the steps generated, fidelity-screened out, perception-screened out per Instrument, Trials refused or failed, Agents excluded and analyzed. Each step is broken down by Persona attribute and Model (Agent steps) or by Condition (Trial steps), including quota balance after exclusions. The sums are checked before anything is written, and steps 4–6 can be recomputed from the Export CSV alone.
- **Manifest (FR24, NFR9, SM-2).** Export also writes `exports/<test>-manifest.md`. It holds Models, pinned versions, reported builds and access dates; settings and seeds, with undocumented settings flagged; Sessions, Trials and attempts; exact prompt templates; every lock version and the one this Export ran under; the Panel source; the providers that received Clips; every ceiling change; and the re-issue check result. GUIDE-LLM author items are listed. No tool-owned field is left for manual entry.
- **Release (FR25, SM-5).** The repo ships a README (install, ffmpeg, API-key environment variables, data handling, pointer to `docs/INTERFACE.md`), a `LICENSE` (MIT placeholder for Kamal to confirm) and `examples/demo/`, which runs every stage with the Fake rater offline in well under 30 minutes. A test runs the README's example commands end to end.

## Technical Decisions

- **Layering (AD-1).** File hashing and lock I/O live in `config/lock.py`: config imports only stdlib, `core` and `config.load`. Pure lock maths, exclusions, Rater-flow and manifest rendering live in `core/`. `engine/` imports no `config.load`, so the lock check sits in `stages/open.py` and never in `engine`. `engine.load_test_context` simply stops refusing main Tests. No stage imports another stage. `stages/freeze.py` is new.
- **Single state owner (AD-3).** Lock versions live in `board.db` (`protocol_locks`), and `protocol.lock` is the current version's file. `freeze` holds the `board.lock` lease. `export` stays read-only and lease-free, and writes all its files together (temporary files, then rename).
- **Migrations.** Additive, numbered after the current 7, in story order. 8 `m8_protocol_lock` (4.1), 9 `m9_panel_copies` (4.4). 4.2, 4.3 and 4.5 add none.
- **Hashes.** SHA-256 lowercase hex over raw bytes, or over canonical JSON (`core.render.canonical_json`, `core.hashes.sha256_json`). The combined hash covers `{files, package_version}`, so a re-freeze of unchanged files is recognised and creates no new version.
- **Blinding (AD-2).** Only `stages/export` reads the Blinding key. Catch metadata, exclusions, the Rater-flow and the manifest never reach the rating path. Conditions appear only in the Export, the attrition sidecar and the Rater-flow (Trial steps).
- **Deterministic exports.** Exporting the same state twice gives identical bytes for all five files, so the manifest and Rater-flow carry no "generated at" timestamp.
- **Conventions.** Errors use `ConsortiumError(code, message, path?)` with snake_case codes, and reason codes are reused in the Rater-flow. Data goes to stdout and logs to stderr. Every command takes `--study PATH`. Each new command, file, table, column and code is documented in `docs/INTERFACE.md`. JSON Schemas are regenerated with `python -m consortium.config.schema docs/schema`.
- **Binding names.** Module, table, file, CLI and code names are fixed by `epic-4-code-map.md` in this folder. Use them exactly.

## Cross-Story Dependencies

- 4.1 owns migration 8, `config/lock.py`, `core/lock.py`, `stages/freeze.py`, the snapshot, `trials.lock_version` and the Export's `protocol_lock` column. 4.3 reads the gate record that 4.1's snapshot gating produces. 4.4 reads `protocol_locks` and `config.lock.verify_lock`.
- 4.2 owns `core/exclusions.py`, the Test `catch:` field, `thresholds.catch_fail_max` and the Export schema v2 (`catch` column, filled `excluded` and `exclusion_reason`). 4.3 counts its exclusions.
- 4.3 generalizes `stages/export._write` to text files. 4.4 adds the manifest through it.
- 4.5 depends on all four. Its example runs freeze, catch, Rater-flow and manifest, and folds in the deferred `tests/example.yaml` Practice fix.
- Builds on Epic 3: the gate in `stages/open.py`, `screening_exclusions` and `screening_stamps`, and `board.screening.complete_results`. It also builds on Epic 1–2: export, the Archive's `model_build` and `settings`, the ledger and `ceiling_changes`.
