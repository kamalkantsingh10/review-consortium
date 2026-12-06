# Single-stage model selection (2026-12-06)

One self-contained test: 22 models, a battery of five probes with a known answer, and the
board-level reading of the result. Read `report.md`; `plan.md` is what was fixed before the run.

| Path | What it is |
|---|---|
| `plan.md` | Probes, measures, pass mark and rule, committed before the answers were read |
| `report.md` | Results, board analysis, limits |
| `metrics.csv` | One row per model: every measure |
| `board-analysis.csv` | Members right and simulated board decisions for three sets of models |
| `board-cost.csv` | Cost of one test for a board of 64, per set of models |
| `persona-effect.csv` | Whether persona attributes change the vote, over every run |
| `charts/` | `battery-grid`, `members-to-board`, `accuracy-cost` (PNG and SVG) |
| `dataset/manifest.csv` | Every clip: probe, question, correct answer, source file, checksums, licence |
| `dataset/clips-as-sent/` | The 8 clips exactly as the models received them (854×480) |
| `runs/*/votes.csv` | Every trial: model, persona, vote, description, reason, cost |
| `runs/*/tests.csv`, `benchmark.csv`, `reviewers.csv`, `codebook.md` | Test definitions, the server's own table, the personas, column meanings |
| `earlier-runs/` | Vote tables of six earlier runs (2026-12-05), kept only because finding 5 counts their votes |
| `analysis/` | `single_stage.py` (measures), `board.py` (board analysis), `board_cost.py` (cost of a review), `persona.py` (persona effect), `charts.py` (figures) |

Runs (full records, with every request and reply, are in `Olaf/consortium-runs/<name>`):

| Run | Session | Probes | Trials | Cost |
|---|---|---|---|---|
| `single-stage-singles-01` | `s_ntozs73i` | Expression: present, Expression: absent, and the discarded snow probe | 1,056 | $3.62 |
| `single-stage-pairs-01` | `s_rt5okytc` | Expression: paired, Temporal: paired | 704 | $2.77 |
| `single-stage-cars-01` | `s_2zoq3lsf` | Event count | 352 | $1.54 |
| `single-stage-board-check-01` | `s_g3bzw5om` | All five, published pool of 7, board of 64, no persona | 448 | $0.37 |

Total $8.30: $7.93 for the selection run (of which $6.15 on the five probes that count) and $0.37 for
the confirmation.

To recompute, from this folder:

    cd analysis && python3 single_stage.py ../runs/* > ../metrics.csv && python3 board.py ../runs/* > ../board-analysis.csv && cd ..
    uv run --no-project --with matplotlib python analysis/charts.py

The emotion clips are from RAVDESS (Livingstone & Russo 2018, Zenodo record 1188976), licensed
CC BY-NC-SA 4.0: non-commercial use, with attribution, shared under the same licence.
