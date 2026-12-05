# Epic 4 spec consistency log

## 2026-10-03: first pass (specs 4.1–4.5, code map, context)

Checked against the code at `0c73043`:
- `protocol_lock_unavailable` is raised in `engine/run.load_test_context`: twice for `kind: main` and once for `openable = 0`. `push test` registers main as `openable = 0`. Asserted in `tests/test_open.py`, `tests/test_dispatch.py` and `tests/test_resume.py`.
- Migrations stand at 7 (`m7_screening_gate`).
- `export` writes `<test>.csv` and `<test>-attrition.csv` with `excluded` always `false` and `exclusion_reason` and `protocol_lock` always empty, at schema 1.
- README.md is empty. There is no LICENSE, no `examples/` folder and no Fake example Study. `protocol.md` is a placeholder.

Fixes made across the specs and the code map:
- **Lock check placement.** The guidance put the gate "in open". `engine` may not import `config.load` (the forbidden contract), and the new `config.lock` imports it, so the check lives in `stages/open.check_lock`, called before `engine.load_test_context`. `engine` only stops refusing. All docs now say this.
- **`verify_lock` signature.** The code map had `verify_lock(study, cfg, lock, test_paths)`. With a `cfg` argument, an edited `study.yaml` would fail `load_study` (`config_invalid`) before any `lock_mismatch`. Now it is `verify_lock(study, lock, test_paths)`: it re-hashes the locked paths without config and loads `study.yaml` only once they all match. 4.1 and 4.4 use it this way.
- **Check order on open.** `check_lock` runs before `load_test_context`, so an edited main Test file gives `lock_mismatch` (the AC) rather than `test_exists`. Stated in 4.1's Always section and Matrix.
- **Panel provenance.** 4.4 must name a copied Panel's source (FR-7). 3.4 records `source_study` only on imported *results*, so a copy without results left no trace. Added migration 9 `m9_panel_copies`, owned by 4.4, with `board.screening.record_panel_copy` and `latest_panel_copy` added to the code map. 4.4 compares `panel_hash` with the current `panel/personas/`, so a later regeneration reads as "generated".
- **Migrations in story order.** 8 `m8_protocol_lock` (4.1: `protocol_locks`, `trials.lock_version`, main rows set openable) and 9 `m9_panel_copies` (4.4). 4.2, 4.3 and 4.5 add none. The code map, context and specs agree.
- **File ownership.** `stages/export.py` is touched in story order:
  - 4.1 fills `protocol_lock`;
  - 4.2 sets schema 2, adds `catch`, fills the exclusion columns and reads the Test YAML;
  - 4.3 generalizes `_write` and adds the Rater-flow files;
  - 4.4 adds the manifest and the re-issue facts.

  `stages/open.py`: 4.1 adds the lock and snapshot gating, 4.4 adds `verify_test`. `engine/run.py`: 4.1 removes the refusal, 4.4 adds `verify_reissue`. `templates/study/*`: 4.1 `protocol.md`, 4.2 `study.yaml` and `tests/example.yaml` (`catch` comment), 4.5 `tests/example.yaml` (Practice fix). No two stories own the same change.
- **Rater-flow source for steps 1–3.** The guidance and AD-12 say "from the snapshot". 4.3 reads the gate record written at open (`screening_exclusions` and `screening_stamps`). For a main Test, that record was decided from the snapshot (4.1), so the two are the same evidence and can't drift. 4.3's Design Notes say so.
- **Codes.** One list in the code map. New: `lock_missing`, `lock_invalid`, `lock_mismatch`, `lock_file_missing`, `rater_flow_mismatch`, warning `protocol_not_frozen`. Reused: `sessions_running` (freeze), `test_exists` (export), `config_invalid` (`catch:`), `no_screening_results` (freeze). Retired: `protocol_lock_unavailable` and the `not_openable` note. Exclusion reasons: `invalid_rate_above_max` (reusing the existing warning name) and `catch_fail`. Step 6 Trial categories: `excluded_agent`, `invalid`, `catch`.
- **Export column `protocol_lock`.** It holds the integer lock version, the same in 4.1, 4.3 (source line), 4.4 and 4.5's test (`protocol_lock = 1`).
- **Context.** Added the dry-run exception (`protocol_not_frozen`), so the context matches 4.1.
- **Deferred work.** Folded in: the 1.8 "expose re-issue as `consortium verify`" item (4.4) and the 1.5 `tests/example.yaml` Practice item (4.5; 4.5 removes it from `deferred-work.md`). Left alone: the 1.4 orphan reconciliation and the 1.8 dead-handle recovery. The 1.3 `personas generate --force` item is already covered by 3.1/3.4's `panel_in_use` and can be closed by Kamal.

Small decisions settled here (no input needed):
- A re-freeze of unchanged files creates no new version (`protocol.lock unchanged: v<n>`). The combined hash leaves out `frozen_at`.
- Freeze refuses with `sessions_running` while a main Test has non-terminal Trials, so a resume can never straddle two lock versions.
- A dry run of a never-frozen main Test is allowed, with a warning, so the cost can be previewed before freezing. A Run or resume always needs a matching lock.
- Screening, `personas generate` and `panel copy` get no "frozen" refusal. Main Tests gate on the frozen snapshot, so screening after a freeze only matters after a re-freeze. `panel_in_use` and the lock hash already cover Panel changes.
- Export schema goes to 2 for the new `catch` column. INTERFACE's "filled without changing the version" line is removed.
- Catch exclusion precedence is `invalid_rate_above_max` over `catch_fail`. The catch rate counts valid catch Trials only. The comparison is strictly greater than the threshold.
- The manifest's re-issue check never fails an export; it reports `failed: …`.
- Example Clips are generated with ffmpeg `lavfi`, not committed: no binaries, and ffmpeg is already required. The demo sets `perception_min: 0.0` (commented), because Fake perception answers depend on canonical Clip bytes, which differ across ffmpeg versions.

## Decisions for Kamal

1. **License.** (a) MIT, (b) Apache-2.0 (adds an explicit patent grant), (c) BSD-3. **Recommend (a) MIT.** It is the shortest and matches comparable tools (EDSL, Althing). The specs ship MIT as a placeholder, and switching touches only `LICENSE`, `pyproject.toml` and the README.
2. **GUIDE-LLM author items (PRD Q2).** (a) Ship 4.4 with the provisional `AUTHOR_ITEMS` list in its Design Notes, then confirm it against the published 12-item checklist before release; (b) pull the checklist first and block 4.4. **Recommend (a).** The list is one constant in `core/manifest.py`, and the tool-owned items don't depend on it.
3. **Which Test files the lock covers.** (a) Registered main and screening Test files only; (b) every `tests/*.yaml`, as AD-8 literally says. **Recommend (a).** Under (b), pushing a new pilot after a freeze blocks every main Test until a re-freeze, and pilots don't shape main data. A new main Test still needs a re-freeze under (a).
4. **Screening after a freeze.** (a) Allowed; main Tests gate on the frozen snapshot, so new screening counts only after a re-freeze; (b) `screen` refuses once frozen, until an explicit unfreeze. **Recommend (a).** No new command or state, and the snapshot is what the lock already hashes.
5. **Catch-trial rules and default.** (a) `catch_fail_max` default 0.2, rate over valid catch Trials only, invalid-rate exclusion takes precedence, and a pairwise catch entry marks only the Trials of that pair; (b) the same with "fail any catch Trial excludes" (max 0.0); (c) a minimum number of catch Trials per Agent before the rule applies. **Recommend (a).** It is a `study.yaml` value that the protocol pre-registers, so the default is only a starting point. Under (b), a single Fake-rater or model slip excludes the Agent.

## Kamal's decisions (2026-10-03, binding)

1. License: **MIT**.
2. GUIDE-LLM author items: **ship the provisional list** (one constant); confirm against the published checklist before release.
3. Lock covers **registered main and screening Test files only** (pilots can be pushed after a freeze).
4. Screening after a freeze is **allowed**; main Tests stay gated on the frozen snapshot until a re-freeze.
5. Catch rule **(a)**: `catch_fail_max` default 0.2, failure rate over valid catch Trials only, invalid-rate reason takes precedence, a pairwise entry marks only that pair's Trials.
