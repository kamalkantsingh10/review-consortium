"""Board-level reading of the single-stage run: does the majority reach the right answer?

    python3 analysis/board.py runs/* > board-analysis.csv

Four cases: all 22; the accurate ones (at least 90% right answers); the cheapest 8 of those; and the
accurate ones with every model above 0.5 cents per trial removed. For each set and probe: the share of members that were right, and how often a random
board of 8, 16, 32 or 64 seats (seats drawn from that set's trials, 5,000 boards per size) reaches
the right answer by simple majority of its valid votes. A tie or no valid vote counts as not right.
"""
import collections
import csv
import random
import sys

from single_stage import DISCARDED, SCENE

PASS = 90.0
SIZES = (8, 16, 32, 64)
DRAWS = 5000


def main(folders: list[str]) -> None:
    rnd = random.Random(20261206)
    rows = [r for f in folders for r in csv.DictReader(open(f.rstrip("/") + "/votes.csv")) if r["test_name"] not in DISCARDED]
    by_model = collections.defaultdict(list)
    for r in rows:
        by_model[r["model"]].append(r)
    right = lambda r: r["status"] == "valid" and r["choice"] == r["correct_answer"]  # noqa: E731
    acc = {m: 100 * sum(map(right, v)) / len(v) for m, v in by_model.items()}
    cost = {m: 100 * sum(float(r["cost_usd"] or 0) for r in v) / len(v) for m, v in by_model.items()}
    good = [m for m in acc if acc[m] >= PASS]
    good.sort(key=cost.get)
    sets = {"Case 1: all 22": list(acc), f"Case 2: accurate, right >= {PASS:.0f}% ({len(good)})": good,
            "Case 3: cheapest 8 of the accurate": good[:8],
            "Case 3a: accurate, every model above 0.5 cents removed (7)": [m for m in good if cost[m] <= 0.5]}
    w = csv.writer(sys.stdout)
    w.writerow(["set", "models", "probe", "members_right_pct", "valid_right_pct", "pooled_majority",
                *[f"boards_right_pct_{n}" for n in SIZES], "mean_cents_per_trial"])
    for name, models in sets.items():
        mine = [r for r in rows if r["model"] in models]
        cents = sum(cost[m] for m in models) / len(models)
        for probe in [*SCENE, "ALL PROBES"]:
            k = [r for r in mine if probe == "ALL PROBES" or r["test_name"] == probe]
            valid = [r for r in k if r["status"] == "valid"]
            line = [name, len(models), probe, f"{100 * sum(map(right, k)) / len(k):.1f}",
                    f"{100 * sum(map(right, valid)) / len(valid):.1f}"]
            if probe == "ALL PROBES":
                w.writerow([*line, "", *[""] * len(SIZES), f"{cents:.3f}"])
                continue
            tally = collections.Counter(r["choice"] for r in valid)
            line.append("right" if tally.most_common(1)[0][0] == k[0]["correct_answer"] else "wrong")
            for n in SIZES:
                ok = 0
                for _ in range(DRAWS):
                    seats = [r for r in rnd.choices(k, k=n) if r["status"] == "valid"]
                    c = collections.Counter(r["choice"] for r in seats).most_common(2)
                    ok += bool(c) and c[0][0] == k[0]["correct_answer"] and (len(c) == 1 or c[0][1] > c[1][1])
                line.append(f"{100 * ok / DRAWS:.1f}")
            w.writerow([*line, f"{cents:.3f}"])
    print(f"# models at or above {PASS}%: {sorted(good)}", file=sys.stderr)
    print("# cents:", {m: round(cost[m], 3) for m in sorted(good, key=cost.get)}, file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1:])
