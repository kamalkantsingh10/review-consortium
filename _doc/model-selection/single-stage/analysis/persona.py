"""Does the persona change the vote? Over every valid vote of the selection run and of the six earlier runs
in earlier-runs/ (the confirmation run sent no persona and is left out).

    python3 analysis/persona.py > persona-effect.csv        (run from _doc/model-selection/single-stage)

In all these runs the persona card was sent to the model with every request.
"""
import collections
import csv
import glob
import sys

rows = []
for f in sorted(glob.glob("earlier-runs/*/votes.csv") + glob.glob("runs/single-stage-singles-01/votes.csv")
                + glob.glob("runs/single-stage-pairs-01/votes.csv") + glob.glob("runs/single-stage-cars-01/votes.csv")):
    rows += [r for r in csv.DictReader(open(f)) if r["status"] == "valid"]
w = csv.writer(sys.stdout)
w.writerow(["measure", "group", "value_pct", "n"])


def predicted(key) -> float:
    """Share of votes equal to the most common vote of their group: how well the grouping predicts a vote."""
    g = collections.defaultdict(list)
    for r in rows:
        g[key(r)].append(r["choice"])
    return 100 * sum(collections.Counter(v).most_common(1)[0][1] for v in g.values()) / len(rows)


test = lambda r: (r["session_id"], r["test_id"])  # noqa: E731
for name, key in (("test only", test), ("test and model", lambda r: (*test(r), r["model"])),
                  ("test and attitude to robots", lambda r: (*test(r), r["nars"])),
                  ("test, attitude, age band and gender", lambda r: (*test(r), r["nars"], r["age_band"], r["gender"]))):
    w.writerow(["votes predicted by", name, f"{predicted(key):.1f}", len(rows)])
cells = collections.defaultdict(list)
for r in rows:
    cells[(*test(r), r["model"])].append(r["choice"])
big = [v for v in cells.values() if len(v) >= 8]
w.writerow(["model-test cells where every persona gave the same vote", "cells of 8 or more votes",
            f"{100 * sum(len(set(v)) == 1 for v in big) / len(big):.1f}", len(big)])
for t, answer in (("OLAF blink", "Yes"), ("Cars at the junction", "Yes"), ("Snowy square", "No")):
    for attr in ("nars", "age_band", "gender"):
        g = collections.defaultdict(list)
        for r in rows:
            if r["test_name"] == t:
                g[r[attr]].append(r["choice"] == answer)
        for k, v in sorted(g.items()):
            w.writerow([f"{t}: voted {answer}", f"{attr} = {k}", f"{100 * sum(v) / len(v):.1f}", len(v)])
