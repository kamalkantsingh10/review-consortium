---
title: 'Story 4.1 — Protocol freeze and main-Test gate'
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

**Problem:** Main Tests can't run at all. Epic 1 refuses them with `protocol_lock_unavailable` because nothing proves the setup was fixed before data was collected.

**Approach:** Add `consortium protocol freeze`. It writes a screening snapshot to `panel/screening.json`, then `protocol.lock`: a per-file SHA-256 map with the package version, a combined hash and a version number. Every version is also kept in `board.db`. `open` of a main Test re-hashes and runs only on an exact match, gates Agents against the frozen snapshot, and stamps each Trial with its lock version. The `protocol_lock_unavailable` refusal is retired. `init` gets the full Protocol template.

## Boundaries & Constraints

**Always:**
- **What is locked** (`config.lock.lock_paths`). Paths are relative to the Study. Each value is the SHA-256 of the raw bytes.
  - `protocol.md`, `study.yaml`, `prices.yaml`. Freeze refuses with `lock_file_missing` if `protocol.md` or `prices.yaml` is absent.
  - The file of every registered `kind: main` and `kind: screening` Test (`tests/<name>.yaml`). Screening-run rows `s<n>` and pilot Tests are left out.
  - Every Instrument in use: the names in `study.yaml` `instruments` plus `config.load.load_fidelity_instruments` (BFI-10, plus NARS when there are NARS bands). User files are keyed `instruments/<name>.yaml`; built-ins are keyed `<built-in>/instruments/<name>.yaml`, hashed over the packaged bytes (`config.load.instrument_source`).
  - Every regular file under `panel/`, recursively, in sorted order, skipping names that start with `.` (stale temporaries). This includes `panel/screening.json`.
  - The `consortium` package version (`importlib.metadata`), as `package_version`.
  - The cost ceiling is never locked: it lives in `board.db` (AD-9).
- **`protocol.lock`** is JSON, 2-space indent, sorted keys, trailing newline:
  `{"schema_version": 1, "lock_version": n, "frozen_at": "<UTC Z>", "package_version": "...", "combined_hash": "...", "files": {path: sha256}}`.
  `combined_hash = core.lock.combined_hash(files, package_version)`, so `frozen_at` is excluded.
- **Snapshot.** `panel/screening.json` is canonical JSON `{"schema_version": 1, "runs": [...], "results": [...]}`. It holds every **complete** screening run, superseded ones included, with every `screening_runs` column. It holds every result of those runs, exactly as `board.screening.complete_results` returns them, in that order. Open and abandoned runs are left out. The snapshot is the one `panel/` file that a freeze may replace.
- **Freeze, in order.** The first error wins, and nothing is written on refusal.
  1. `load_study`. The Panel exists (`panel_missing`).
  2. Take the `board.lock` lease (`study_busy`). `connect` migrates `board.db` to version 8.
  3. Refuse with `sessions_running` while any main Test has a `planned` or `sent` Trial (`board.locks.running_main_tests`), naming the Test. A re-freeze must never change the protocol under a running main Test.
  4. Build the snapshot bytes. Compute `files` with those bytes standing in for `panel/screening.json`, then compute the combined hash.
  5. If the combined hash equals the latest `protocol_locks` row and `protocol.lock` holds that version unchanged, print `protocol.lock unchanged: v<n> (<hash[:12]>)` and write nothing.
  6. Otherwise:
     - write the snapshot (temporary file, then rename);
     - write `protocol.lock` to a temporary file;
     - in one `board.db` transaction, insert the `protocol_locks` row (`version` = latest + 1; `lock_json` = the file text), rename the lock into place, then commit;
     - if the rename fails, roll back; if the commit fails, restore nothing, because a later `open` sees `lock_invalid` and a re-freeze repairs it.
  7. stdout: `protocol.lock v<n>: <k> files, combined <hash[:12]>` and `screening snapshot: panel/screening.json (<r> runs, <m> results)`. When there are no results, stderr gets `no_screening_results` and the freeze still succeeds.
- **Main-Test gate, `open` / `open --dry-run` / `open --resume`.** `stages/open.check_lock` runs right after the registration is read and before `load_test_context`, so a changed Test file reports `lock_mismatch`, not `test_exists`:
  - no `protocol.lock` → `lock_missing` ("run consortium protocol freeze"). Exception: for a dry run, print `protocol: not frozen` and the stderr warning `protocol_not_frozen`, then gate against `board.db` the way a pilot is gated;
  - unreadable or wrong schema, a combined hash that does not recompute, or no `protocol_locks` row with that version and hash → `lock_invalid`;
  - re-hash the locked paths first, which needs no config. Then re-collect the current set (registered main and screening Tests, Instruments in use, `panel/`) and compare paths. Any changed, added or removed path, or a different package version → `lock_mismatch`, which names every path (sorted) as `changed: a, b; added: c; removed: d` and the lock version;
  - summary line `protocol: lock v<n>`.
- **Gate source.** For a main Test, `gate_test` reads its run IDs and results from `config.lock.read_snapshot`. Pilots still read `board.db`, unchanged from 3.3. So screening run after a freeze affects main Tests only after the next freeze.
- **Stamping.** A main Run's `insert_plan` / `insert_gated_plan` stores `trials.lock_version = n`. Pilot and screening Trials store NULL. The Export's `protocol_lock` column carries it (the integer, empty when NULL).
- **Resume.** Besides the checks above, every Trial of the Test must carry the current lock version. Otherwise `lock_mismatch: Test <t> was opened under lock v<a>; the current lock is v<b>`. Freeze step 3 normally prevents this case.
- **Under the lease.** `reload()` re-runs `check_lock`. A lock refusal raised there is raised as itself (`lock_mismatch`), not converted to `test_changed`.
- **Retire `protocol_lock_unavailable`.** Remove both raises and the `openable = 0` refusal in `engine/run.load_test_context`; screening keeps `screening_test_not_openable`. `push test` registers main Tests `openable = 1` without the `not_openable` note. Migration 8 sets existing main rows to `openable = 1`.
- **After a freeze.** Pilot and screening Tests, `screen` and `panel copy` are unaffected, with no new refusal. `personas generate` stays blocked by the existing `panel_in_use` once screening results exist. Any `panel/` change shows up as `lock_mismatch`.
- **Protocol template (FR26).** `templates/study/protocol.md` gets these sections, each with one or two guiding sentences and no content: Research question; Hypotheses; Conditions and Clips; Panel (frame, size, seed); Screening thresholds (fidelity, perception, and why); Instruments; Catch trials; Exclusions (invalid-answer rate, catch failure); Repeats and Prompt variants; Cross-Model replication; Analysis plan; Deviations. It is not a lock input until it is frozen.

**Never:** locking the ceiling, `board.db`, `clips/`, `archive/`, `exports/`, `blinding_key.csv` or pilot Test files; a lock check in `engine`; deleting or overwriting a `protocol_locks` row; refusing `screen`, `personas generate` or `panel copy` because of a lock.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| First freeze | screened Study, main Test pushed | `panel/screening.json`, `protocol.lock` v1, `protocol_locks` row 1 | N/A |
| Freeze again, nothing changed | v1 current | nothing written | `protocol.lock unchanged: v1` |
| Re-freeze after edit | `study.yaml` edited, no main Test running | v2 written; v1 row kept | N/A |
| No screening | Panel only | empty snapshot, v1 | `no_screening_results` warning |
| Main running | main Test paused at the ceiling | nothing written | `sessions_running` |
| Open main, valid lock | v1 matches | Run; every Trial `lock_version = 1`; Export `protocol_lock = 1` | N/A |
| No lock | never frozen | nothing planned | `lock_missing` (dry run: `protocol_not_frozen` warning, plans) |
| File edited | `prices.yaml` edited after freeze | nothing planned | `lock_mismatch` naming `prices.yaml` |
| Main Test edited | `tests/main.yaml` bytes changed | nothing planned | `lock_mismatch` (before `test_exists`) |
| New main Test after freeze | `tests/main2.yaml` pushed | `open main` refuses until re-freeze | `lock_mismatch` (`added: tests/main2.yaml`) |
| New pilot after freeze | pilot pushed and run | main still opens | N/A |
| Screening after freeze | new perception run in `board.db` | main gate unchanged (snapshot) | N/A |
| Hand-edited lock | `protocol.lock` hash altered | nothing planned | `lock_invalid` |
| Package upgraded | version differs | nothing planned | `lock_mismatch` (package version) |
| Resume across versions | Trials v1, lock now v2 | nothing sent | `lock_mismatch` |

</frozen-after-approval>

## Code Map

- `src/consortium/engine/run.py` -- `load_test_context` (lines ~497–530): remove the `protocol_lock_unavailable` and `not openable` raises. It still never imports `config.lock`.
- `src/consortium/stages/open.py` -- `_prepare`, `gate_test`, `_insert`, `reload`, `_resume_check`, `READER`. Add `check_lock`. The main gate reads the snapshot.
- `src/consortium/stages/push.py` -- register main `openable = 1`, and drop the `not_openable` log.
- `src/consortium/board/db.py` -- `m8_protocol_lock`. `src/consortium/board/locks.py` -- new. `src/consortium/board/trials.py` `insert_plan`, `src/consortium/board/screening.py` `insert_gated_plan` -- `lock_version`.
- `src/consortium/board/screening.py` -- `list_runs`, `complete_results` (the snapshot source).
- `src/consortium/config/load.py` -- `instrument_source`. `src/consortium/config/lock.py` -- new. `src/consortium/core/lock.py` -- new.
- `src/consortium/stages/freeze.py` -- new. `src/consortium/cli.py` -- the `protocol` sub-app with `freeze`.
- `src/consortium/stages/export.py` -- fill `protocol_lock` from `trials.lock_version` (`board.queries.export_trials` returns it).
- `src/consortium/templates/study/protocol.md` -- the template.

## Tasks & Acceptance

**Execution:**
- [ ] `core/lock.py` -- `combined_hash`, `diff` and `LockDiff.describe` (pure).
- [ ] `config/load.py`, `config/lock.py` -- `instrument_source`; path collection, read and write of the lock and snapshot, `verify_lock`, `package_version`.
- [ ] `board/db.py`, `board/locks.py`, `board/trials.py`, `board/screening.py`, `board/queries.py` -- migration 8, the helpers, the `lock_version` argument and column.
- [ ] `stages/freeze.py`, `cli.py` -- the freeze steps and output above.
- [ ] `stages/open.py`, `engine/run.py`, `stages/push.py` -- the lock gate, snapshot gating, stamping and resume check; retire the old refusal.
- [ ] `stages/export.py` -- `protocol_lock` column.
- [ ] `templates/study/protocol.md` -- the FR26 sections.
- [ ] `docs/INTERFACE.md` -- the `protocol freeze` command; `protocol.lock` and `panel/screening.json` in the Study folder layout; `protocol_locks` and `trials.lock_version` in `board.db`; the main gate in `open` and `--resume`; the `protocol_lock` column. Error codes: add `lock_missing`, `lock_invalid`, `lock_mismatch`, `lock_file_missing`, `freeze` as a raiser of `sessions_running`, and warning `protocol_not_frozen`; remove `protocol_lock_unavailable` and `not_openable`.
- [ ] `tests/test_freeze.py`, `tests/test_open_lock.py` -- one test per Matrix row with the Fake rater. Update the `protocol_lock_unavailable` assertions in `tests/test_open.py`, `tests/test_dispatch.py` and `tests/test_resume.py` to the new behaviour, either opened under a lock or `lock_missing`.

**Acceptance Criteria:**
- Given a frozen Study, when any single locked file is changed by one byte, then `open main` refuses with `lock_mismatch` naming exactly that path; restoring the byte makes it open again.
- Given a re-freeze, then `protocol_locks` holds every version, and `protocol.lock` equals the latest row's `lock_json`.
- Given a main Run, then every Trial row has `lock_version` set, and pilot Trials have NULL.
- Given a freeze and then a new screening run, when `open main --dry-run` runs, then its eligibility lines equal those before the new run.
- Given `consortium init`, then `protocol.md` contains the headings Panel, Screening thresholds, Instruments, Catch trials, Exclusions, Repeats and Cross-Model replication.

## Design Notes

The Test-file rule refines AD-8's `tests/*.yaml`. Only main and screening Test files are locked, so pushing a pilot after a freeze never blocks a main Test; a new main Test does, which is the point of pre-registration. Gating main Tests on the snapshot closes a gap: without it, screening after a freeze would silently change who rates a "locked" main Test.

## Verification

**Commands:**
- `uv run pytest -q tests/test_freeze.py tests/test_open_lock.py tests/test_open.py tests/test_resume.py` -- expected: all pass
- `uv run pytest -q && uv run ruff check src tests && uv run lint-imports` -- expected: clean
