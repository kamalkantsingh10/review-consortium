---
title: 'Story 4.5 — README, license and example Study'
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

**Problem:** The README is empty, there is no license, and there is no example. A stranger like Lena can't install the tool or see a full Study run. The init template's `tests/example.yaml` can't even be pushed (deferred from 1.5).

**Approach:** Ship a README, an MIT `LICENSE` (placeholder until Kamal confirms) and `examples/demo/`, a small Fake-rater Study driven by one script, `run.sh`. The script runs every stage offline: init, Clips, Personas, both screenings, push, freeze, open and export. The README embeds the script verbatim, and a test both runs it and checks the README copy still matches it.

## Boundaries & Constraints

**Always:**
- **Clips are generated, never committed.** `run.sh` makes 6 tiny clips (3 s, 320x240, with a sine tone) with ffmpeg `lavfi` sources (`testsrc`, `testsrc2`, `smptebars`, `rgbtestsrc`, `color=c=black`, `mandelbrot`) into a `mktemp -d` folder, which is deleted on exit. ffmpeg is already a hard requirement for `push clip`, so this adds no dependency and no binary file to the repo. The source files get neutral names (`clip1.mp4` …) and live outside the Study, so no file name can leak a Condition.
- **`examples/demo/study.yaml`.** The template with these changes, each commented:
  - two Fake Models: `m1` with `fidelity: faithful` and `m2` with `fidelity: unfaithful`, so step 2 of the Rater-flow shows real exclusions; `m1` also has `invalid_rate: 0.05` and `refusal_rate: 0.02`, so steps 4–5 show Trials and Agents;
  - `personas`: `fraction: 1/4`, `nars_bands: []`, giving 8 Personas and 16 Agents;
  - `session`: `practice_clips: 0`, `repeats: 2`;
  - `thresholds.perception_min: 0.0`, commented "demo only: the Fake rater can't see Clips; a real Study keeps 0.8";
  - `thresholds.catch_fail_max: 0.5`.
- **`examples/demo/protocol.md`.** The 4.1 template filled in briefly for the demo, every section answered in one or two lines.
- **`examples/demo/run.sh TARGET`** (bash, `set -euo pipefail`; `TARGET` must be absent or empty, as for `init`). Using only documented commands, it runs, in order:
  1. `consortium init "$TARGET"`, then copy the demo `study.yaml` and `protocol.md` over the template's;
  2. generate the clips, then `push clip` each one, capturing its ID with `$(...)`: 2 screening Clips, 3 targets with `--condition motion=still|slow|fast`, and 1 catch Clip (black frame, no Condition);
  3. `personas generate`;
  4. write `tests/screen.yaml` (`kind: screening`, `godspeed`, one pair check on the 2 screening Clips) with a heredoc, `push test`, `screen personas --yes`, `screen models screen --yes`;
  5. write `tests/main.yaml` (`kind: main`, `godspeed`, the 4 targets, `catch: [{instrument: godspeed, item: animacy_1, clips: [<catch>], expected: [1, 2]}]`), `push test`;
  6. `protocol freeze`;
  7. `open main --yes`;
  8. `export main`, then list `exports/`.

  Every command passes `--study "$TARGET"`. The script needs no network and no API key.
- **Expected demo outcome, documented in the README.** All `m2` Agents fail fidelity (step 2). The Fake rater answers at random, so a fair share of `m1` Agents fail the catch Trial and are excluded (step 5): "exactly what Catch trials are for; a perceiving Model should pass it". At least one Agent is analyzed.
- **README.md sections:**
  - what the tool is (one paragraph);
  - requirements: Python ≥ 3.12, uv, ffmpeg ≥ 6 with ffprobe;
  - install: `git clone …`, `cd review-consortium`, `uv tool install .`, `consortium --help`;
  - **Run the example**: `bash examples/demo/run.sh ~/consortium-demo`, the script verbatim between `<!-- example:start -->` and `<!-- example:end -->` in a `bash` fence, then what each export file is;
  - your own Study: `consortium init` and the command order (personas generate → push clip → push test → screen personas → screen models → protocol freeze → open → status → export);
  - real Models and keys: `GEMINI_API_KEY`, `DASHSCOPE_API_KEY` (or `settings.api_key_env`); keys only from the environment, never in Study files or the Archive; `--ceiling` required for paid Models;
  - **data handling (NFR9)**: Clips are uploaded to the providers `open` names; the manifest records them; consent and ethics for Clip content are the Study's; the Fake rater sends nothing;
  - pointer to `docs/INTERFACE.md`;
  - development: `uv sync`, `uv run pytest -q`, `uv run ruff check src tests`, `uv run lint-imports`;
  - license.
- **License.** `LICENSE` holds the MIT text, `Copyright (c) 2026 Kamal Singh`. `pyproject.toml` gets `license = "MIT"` and `license-files = ["LICENSE"]` (PEP 639); `uv build` must succeed. The README states the license choice is pending Kamal's confirmation, and an Apache-2.0 switch touches only these files.
- **Deferred fix (1.5).** `templates/study/tests/example.yaml` gets `session: {practice_clips: 0}` with the comment "remove this once you add Practice examples", so a fresh Study's example Test can be pushed once it lists a Clip. INTERFACE's `init` section notes it.
- **Speed (SM-5).** The script finishes in under 2 minutes on a laptop, far under 30.

**Never:** committed video files; network or keys in the example; the example writing inside the repo (it writes only to `TARGET` and its temporary folder); README commands that differ from `run.sh`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Happy path | clean temp `TARGET`, ffmpeg on `PATH` | exit 0; `exports/main.csv`, `main-attrition.csv`, `main-rater-flow.csv`, `main-rater-flow.md`, `main-manifest.md` | N/A |
| Rater-flow | demo outcome | step 2 = 8 (`fidelity_fail`, m2); step 5 ≥ 0; step 6 ≥ 1 Agent; all checks hold | N/A |
| Manifest | demo outcome | lock v1; providers `none (Fake rater only)`; re-issue count > 0 | N/A |
| `TARGET` not empty | existing folder | script stops at `init` | `study_exists`, non-zero exit |
| No ffmpeg | ffmpeg missing | the test is skipped; the script fails at the first clip | non-zero exit |
| README drift | README block ≠ `run.sh` | the test fails | N/A |
| Template example | fresh `init`, one Clip added to `tests/example.yaml` | `push test` succeeds | N/A |

</frozen-after-approval>

## Code Map

- `README.md` (empty today), `LICENSE` (new), `pyproject.toml` (`license`, `license-files`).
- `examples/demo/study.yaml`, `examples/demo/protocol.md`, `examples/demo/run.sh` -- new.
- `src/consortium/templates/study/tests/example.yaml` -- the Practice fix. `src/consortium/templates/study/{study.yaml, protocol.md}` -- read them for the demo copies (4.1 and 4.2 update them).
- `tests/test_push_clip.py` -- the ffmpeg `lavfi` pattern and the `needs_ffmpeg` skip to reuse.
- `docs/INTERFACE.md` -- the `init` section (example Test note).

## Tasks & Acceptance

**Execution:**
- [ ] `examples/demo/study.yaml`, `protocol.md`, `run.sh` -- as above.
- [ ] `README.md`, `LICENSE`, `pyproject.toml`.
- [ ] `src/consortium/templates/study/tests/example.yaml`, `docs/INTERFACE.md` -- the deferred fix. Then remove the item from `deferred-work.md`.
- [ ] `tests/test_example.py`:
  - (a) Runs `bash examples/demo/run.sh <tmp>/demo` with the test venv's `bin` first on `PATH` (so `consortium` is this checkout's), skipped without ffmpeg/ffprobe. It asserts exit 0, the five export files, the step 2 count, `RaterFlow` sums re-checked from the CSVs, `protocol_lock = 1` on every Export row, and a wall time under 120 s.
  - (b) The README block between the markers equals `run.sh` byte for byte.
  - (c) The template example Test pushes after adding one Clip.
- [ ] Manual, once before release (record in the story's completion notes): `uv build`, then `uv tool install .` into a clean environment, then the README example.

**Acceptance Criteria:**
- Given a clean machine with Python ≥ 3.12, uv and ffmpeg, when Lena follows the README, then the example produces the CSV, Rater-flow report and manifest with no network access, in minutes.
- Given the repo, then it holds `LICENSE` and a README covering install, ffmpeg, API-key variables, data handling and `docs/INTERFACE.md`.
- Given any README edit that changes the example, then `tests/test_example.py` fails until `run.sh` matches.

## Design Notes

Clips are generated with ffmpeg instead of committed as files. ffmpeg is already required, the repo stays free of binaries, and the Fake rater's answers depend on seeds and natural keys, not on Clip bytes, so different ffmpeg versions give the same demo outcome. The one exception is perception, which the demo neutralises with `perception_min: 0.0`. The canonical Clip IDs are random, which is why the Test YAMLs are written by the script after `push clip`.

## Verification

**Commands:**
- `uv run pytest -q tests/test_example.py` -- expected: pass (or skip without ffmpeg)
- `uv run pytest -q && uv run ruff check src tests && uv run lint-imports` -- expected: clean
- `uv build` -- expected: wheel and sdist built, with LICENSE included
