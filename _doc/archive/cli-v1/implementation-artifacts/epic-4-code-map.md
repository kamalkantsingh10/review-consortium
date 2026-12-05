# Epic 4 Code Map: shared names for the Epic 4 specs

Epic 4 builds on Epics 1–3 as committed (`0c73043`, 1045 tests). The repo, `docs/INTERFACE.md` and the Epic 1–3 code maps describe what exists. Every Epic 4 spec uses the names below exactly. Changes are additive, and nothing existing is renamed. The one exception is the retired code `protocol_lock_unavailable`, which 4.1 removes.

## Existing surface to reuse (do not duplicate)

- **Main refusal today.** `engine/run.load_test_context` raises `protocol_lock_unavailable` for `kind: main` (registration check, and again after `load_test`) and for any `openable = 0` row. `push test` registers main Tests `openable = 0` and logs `not_openable` (`stages/push.py`). Tests assert it in `tests/test_open.py`, `tests/test_dispatch.py` and `tests/test_resume.py`.
- **Gate (3.3).** `stages/open.gate_test(study, ctx, test_cfg, personas)` reads `board.screening.complete_run_ids` and `complete_results` through `read_only`. `_insert` calls `board.screening.insert_gated_plan` or `board.trials.insert_plan`. The `Prepared` hooks are `insert`, `reload`, `resume_check`, `screening` and `before_confirm`. The gate record is `screening_exclusions` (one reason per Agent, with Instrument for perception reasons) plus `screening_stamps` (`runs` = deciding run IDs), read with `board.screening.test_exclusions` and `test_stamps`.
- **Hashes.** `core.hashes.sha256_json`, `settings_view`, `settings_hash`, `instrument_hash` and `fidelity_hash`. `core.render.canonical_json`.
- **Config.** `config.load.load_study`, `load_prices`, `load_test`, `load_instruments`, `load_fidelity_instruments`, `load_personas`, `card_wording_sha256`, `PERSONAS_DIR`, `STUDY_FILE`, `PRICES_FILE`, `USER_INSTRUMENTS_DIR`, and the private `_builtin_file` and `_user_file` (made public by 4.1 as `instrument_source`). `config/panel_files.write_file`, `fsync_dir`, `sweep_stale` and `move_into_place`.
- **Board.** `board.db.read_only`, `connect`, `transaction` and `MIGRATIONS` (currently 7: `m1_clips` … `m7_screening_gate`). `board.lease.acquire_lease` (`study_busy`). `board.tests.get_test` and `tests_of_kind`. `board.trials.insert_plan` and `invalid_rates`. `board.queries.export_trials` and `read_transaction`. `board.ledger` holds `ledger` and `ceiling_changes`.
- **Archive.** `archive.jsonl.read_requests` and `read_responses`. Response records carry `model_build` and `settings` (`{name: {value, documented}}`, real adapters only).
- **Export (1.12, 2.1).** `stages/export.export_test` writes `exports/<test>.csv` and `exports/<test>-attrition.csv` with `_write` (temporary files, fsync, rename all). Columns `HEAD_COLUMNS` and `TAIL_COLUMNS` already include `excluded` (always `false`), `exclusion_reason` and `protocol_lock` (always empty). `EXPORT_SCHEMA_VERSION = 1`. `core.validate.invalid_rate` gives invalid / (valid + invalid), the one definition. `core.personas.attribute_values` and `attribute_names` give the `persona_*` columns.
- **Re-issue (1.8).** `stages/open.check_reissue(study, test) -> int` (lines checked) over `engine.run.load_test_context`, `load_resumable_trials` and `check_reissue_lines`. It is not exposed on the CLI (deferred-work item).
- **Perception checks (3.2).** `config.models.PerceptionCheck` (`instrument`, `item`, `clips`, `expected`) and `config.load._check_checks`. The catch shape mirrors them.
- **Fake rater.** Answers pilot and main Trials at random from the attempt seed (`random` perception). Its outcomes depend on Study seed and natural keys, not on Clip bytes or IDs for single-Clip Instruments.
- **Templates.** `templates/study/{study.yaml, prices.yaml, protocol.md (placeholder), tests/example.yaml}`, copied by `stages/init.init_study`. README.md is empty. There is no LICENSE and no `examples/`.

## New names (story in brackets)

| Module / name | Owns | Story |
|---|---|---|
| `board` migration 8 `m8_protocol_lock` | `protocol_locks(version INTEGER PRIMARY KEY, combined_hash, frozen_at, package_version, lock_json)` and `ALTER TABLE trials ADD COLUMN lock_version INTEGER` (NULL for pilot and screening Trials). It also sets `UPDATE tests SET openable = 1 WHERE kind = 'main'`. | 4.1 |
| `board/locks.py` | `latest_lock(conn)`, `get_lock(conn, version)`, `list_locks(conn)`, `record_lock(conn, version, combined_hash, frozen_at, package_version, lock_json)`, `test_lock_versions(conn, test) -> set[int \| None]`, `running_main_tests(conn) -> list[str]` (main Tests with a `planned` or `sent` Trial). Tables absent → empty or None. | 4.1 |
| `core/lock.py` (pure) | `LOCK_SCHEMA_VERSION = 1`. `combined_hash(files, package_version)` = `sha256_json({"files": files, "package_version": v})`. `diff(locked, current) -> LockDiff(changed, added, removed)` (sorted paths). `LockDiff.describe()` gives the `lock_mismatch` message text. | 4.1 |
| `config/lock.py` | `LOCK_FILE = "protocol.lock"`, `SNAPSHOT_FILE = "panel/screening.json"`, `BUILTIN_PREFIX = "<built-in>/"`. `package_version()` (from `importlib.metadata`). `lock_paths(study, cfg, test_paths) -> {path: sha256}`, where `test_paths` are the registered main and screening Test files, given by the stage. `read_lock(study) -> dict \| None` (`lock_invalid`). `write_lock(study, lock)` (atomic). `snapshot_bytes(runs, results) -> bytes`, `write_snapshot(study, data)`, `read_snapshot(study) -> (run_ids, results)`. `verify_lock(study, lock, test_paths) -> LockDiff`: re-hashes the locked paths first (no config needed), and only when they all match loads `study.yaml` itself to re-collect the current path set. | 4.1 |
| `config.load.instrument_source(study, name) -> (rel, bytes)` | The file an Instrument loads from: `instruments/<name>.yaml` or `<built-in>/instruments/<name>.yaml`. | 4.1 |
| `stages/freeze.py` | `freeze(study_dir) -> FreezeSummary(version, files, combined_hash, runs, results, unchanged)`. | 4.1 |
| CLI | `consortium protocol freeze [--study PATH]` | 4.1 |
| `stages/open.py` | `check_lock(study, test_row) -> int` (the valid lock version) for main Tests, before `load_test_context`. A main gate reads `config.lock.read_snapshot`. `_insert` passes `lock_version`. Resume requires every Trial's `lock_version` to equal the current version. | 4.1 |
| `board.trials.insert_plan(..., lock_version=None)`, `board.screening.insert_gated_plan(..., lock_version=None)` | Store `trials.lock_version`. | 4.1 |
| `templates/study/protocol.md` | The full Protocol template (FR26). | 4.1 |
| `config.models.CatchTrial`, `TestConfig.catch` | `{instrument, item, clips (1–2), expected: AnswerValue \| list[AnswerValue]}`, pilot and main only, validated by `config.load.load_test` (`_check_catch`). | 4.2 |
| `config.models.Thresholds.catch_fail_max` | Default `0.2`, written into the template `study.yaml`. | 4.2 |
| `core/exclusions.py` (pure) | `catch_trials(trials, catch, instruments) -> dict[trial_id, CatchTrial list]`, `catch_passed(trial, entries) -> bool`, `exclude(trials, catch_map, *, invalid_rate_max, catch_fail_max) -> Exclusions(reasons: {agent_id: code}, quality: {agent_id: AgentQuality})`. `AgentQuality(valid, invalid, refused, failed, invalid_rate, catch_valid, catch_failed, catch_rate)`. Codes `REASONS = ("invalid_rate_above_max", "catch_fail")`. | 4.2 |
| `stages/export.py` | `EXPORT_SCHEMA_VERSION = 2`. New column `catch` (after `status`). Fills `excluded`, `exclusion_reason` and `protocol_lock`. Loads the registered Test YAML (`test_exists` when it was edited). | 4.2 (4.1 fills `protocol_lock`) |
| `core/rater_flow.py` (pure) | `STEPS` (6 step keys), `RATER_FLOW_COLUMNS`, `rater_flow(...) -> RaterFlow(rows, totals)`, `RaterFlow.check()` (raises `rater_flow_mismatch`), `to_markdown(flow, test, source) -> str`. | 4.3 |
| `stages/export.py` | `rater_flow_paths(study, test)`. `_write` accepts text and bytes files. Writes `exports/<test>-rater-flow.csv` and `exports/<test>-rater-flow.md`. | 4.3 |
| `board` migration 9 `m9_panel_copies` | `panel_copies(copied_at, source_study, source_hash, panel_hash, personas INTEGER)`. One row per successful `panel copy`, written in its import transaction. | 4.4 |
| `board.screening.record_panel_copy(conn, ...)`, `latest_panel_copy(conn)` | Write (in `panel copy`'s import transaction) and read `panel_copies`. | 4.4 |
| `board/queries.manifest_facts(conn, test)` | Attempts per Model (count, first and last `sent_at`), Trials by state, Sessions and repeats, ledger spend of the Test, every `ceiling_changes` row, `protocol_locks` rows, the latest `panel_copies` row (`latest_panel_copy`), and every `screening_runs` row with status and `superseded_by`. | 4.4 |
| `core/manifest.py` (pure) | `ManifestFacts` (dataclass), `AUTHOR_ITEMS` (GUIDE-LLM items the author supplies), `render_manifest(facts) -> str`. | 4.4 |
| `engine/run.verify_reissue(study, test, reader) -> int` | Moved body of `stages/open.check_reissue`, which now delegates to it. Export calls it too. | 4.4 |
| `stages/open.verify_test(study, test) -> int` + CLI `consortium verify TEST [--study PATH]` | Re-issue check under the lease. Prints `verified <n> archived requests of <test>`. | 4.4 |
| `stages/export.py` | Writes `exports/<test>-manifest.md`. | 4.4 |
| `README.md`, `LICENSE`, `pyproject.toml` `license` | Release docs. MIT placeholder. | 4.5 |
| `examples/demo/{study.yaml, protocol.md, run.sh}` | The bundled example Study, driven by `run.sh TARGET_DIR`. It generates its Clips with ffmpeg; no binary files are committed. | 4.5 |
| `tests/test_example.py` | Runs `examples/demo/run.sh` end to end, and checks that the README's example block equals `run.sh`. | 4.5 |

## Codes

- **New errors.** `lock_missing` (no `protocol.lock`), `lock_invalid` (unparseable, wrong schema, combined hash does not recompute, or no matching `protocol_locks` row), `lock_mismatch` (files, package version or Trial lock version differ; names each path), `lock_file_missing` (freeze: `protocol.md` or `prices.yaml` absent), `rater_flow_mismatch` (internal guard: sums do not reconcile; nothing written).
- **Reused errors.** `sessions_running` (freeze while a main Test has `planned` or `sent` Trials, naming the Test), `study_busy`, `panel_missing`, `config_invalid` (bad `catch:`), `test_exists` (export: registered Test file edited), `reissue_mismatch`, `test_not_open`.
- **Retired.** `protocol_lock_unavailable` (4.1). The `not_openable` stderr note of `push test` is retired too.
- **Warnings (stderr).** `no_screening_results` (freeze writes an empty snapshot), `protocol_not_frozen` (dry run of a main Test with no lock).
- **Exclusion reasons (Export, Rater-flow step 5).** `invalid_rate_above_max`, `catch_fail`. Screening reasons (steps 2–3) are unchanged from 3.3. Trial outcomes (step 4) are `refused` and `failed`.

## Rules

- **The lock check lives in `stages/open.py`, never in `engine`.** `engine` must not import `config.lock`, because it imports `config.load`, which the forbidden contract covers.
- **Main Tests gate on the snapshot.** For `kind: main`, `gate_test` takes its run IDs and results from `config.lock.read_snapshot`, never from `board.db`. Pilots keep the 3.3 behaviour.
- **Catch metadata stays in the Test YAML.** `plan_test`, `core.render`, the Archive, `board.db` and the Fake rater never see it. Adding or removing `catch:` leaves the dry-run `requests sha256` unchanged.
- **Exclusions only at export** (`core.exclusions`). Rows are flagged, never dropped.
- **Export stays read-only, lease-free and deterministic.** All five files are written together after every check.
- **One invalid-rate definition** (`core.validate.invalid_rate`), shared by the stderr warning, the exclusion and the Rater-flow.
- **Migrations in story order:** 8 (4.1), then 9 (4.4).
