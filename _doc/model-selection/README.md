# Model selection: method and evidence

How the reviewer models of the Review Consortium pool were chosen, and the data behind the choice.
Selection ran in two stages: a wide, cheap screening to remove models that plainly fail, then a
confirmation of the shortlist under fresh and harder conditions with criteria fixed in advance.

## Files

| Path | What it is |
|---|---|
| `stage1-report.md` | Stage 1: the 25 models tested, the numbers, how the list was cut down |
| `stage1-findings.md` | What the reviewers said they saw and why they voted; seven findings |
| `stage2-criteria.md` | Stage 2 design, pass marks and selection rule, committed before the run |
| `stage2-report.md` | Stage 2 result against those criteria, what can and cannot be concluded, options for the pool |
| `stage1-screening/` | Vote tables of every stage 1 run, and the measures computed from them |
| `stage2-confirmation/` | Vote table of the stage 2 run (`stage2-confirmation-01/`), `metrics.csv`, and `persona-by-clip-type.csv` |
| `analysis/metrics.py` | Computes every measure from a vote table; includes the keyword rules |
| `analysis/charts.py` | Draws the figures from the measures tables |
| `charts/` | Figures, as PNG and SVG |

## Stage 1 runs

| Folder in `stage1-screening/` | What was run | Trials |
|---|---|---|
| `benchmark-drone-01` | Round 1: 9 models (4 starting, 5 free), drone and fixed clips | 288 |
| `benchmark-wide-01` | Round 2: 22 models, drone, fixed and OLAF clips. The OLAF clip was sent at 272×480 | 1,056 |
| `benchmark-blink-fullres-01` | 10 models, OLAF clip at 480×848, two wordings of the question | 320 |
| `older-adults-01` | Ordinary tests on a board of 32, starting four models | 160 |
| `older-adults-02` | The same tests on the pool published after stage 1 | 192 |

Each folder has `votes.csv` (one row per trial, with the reviewer's description, vote and reason) and
`tests.csv`; benchmark folders also have `benchmark.csv`. `metrics-wide-round.csv` and
`metrics-blink-rerun.csv` are the output of `analysis/metrics.py` on those tables.

## Raw records

The full records of every run (the clips as sent, every request and reply, timelines, manifests) are
outside this repository, under `Olaf/consortium-runs/<run name>/`. The vote tables here are copies of
`dataset/votes.csv` from those folders. Reviewer names and portraits are not part of any dataset.

## To recompute a measures table

    python3 analysis/metrics.py stage1-screening/benchmark-wide-01 > stage1-screening/metrics-wide-round.csv

    python3 analysis/metrics.py stage2-confirmation/stage2-confirmation-01 > stage2-confirmation/metrics.csv
    uv run --with matplotlib python analysis/charts.py

## Status

Stage 2 did not produce a pool that satisfies the pre-set rule; see `stage2-report.md` for the options.
The pool currently published on the server (version `6bdd48c21b23`) is the stage 1 selection.

## Single-stage selection (2026-12-06)

A later, self-contained test that replaces the two-stage reading as the basis for choosing the pool:
22 models, five probes with an undisputed answer, and a board-level analysis. Everything is in
[`single-stage/`](single-stage/README.md).
