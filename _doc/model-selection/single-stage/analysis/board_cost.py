"""Cost of one review by a board of 128 members, for several sets of models.

    python3 analysis/board_cost.py runs/* > board-cost.csv

Seats are shared equally between the models of a set. A one-clip test is 128 trials (one viewing per
member); a two-clip test is 256 trials (each member sees both clip orders). Per-trial costs are the
ones measured in this run, failed tries included.
"""
import collections
import csv
import sys

from single_stage import DISCARDED

SEATS = 128
SINGLE = ("Happy face", "Angry face", "Cars at the junction")
PAIR = ("Which looks happier", "Which is the time-lapse")
rows = [r for f in sys.argv[1:] for r in csv.DictReader(open(f.rstrip("/") + "/votes.csv")) if r["test_name"] not in DISCARDED]
cost = collections.defaultdict(lambda: collections.defaultdict(list))
right = collections.defaultdict(list)
for r in rows:
    cost[r["model"]][r["test_name"]].append(float(r["cost_usd"] or 0))
    right[r["model"]].append(r["status"] == "valid" and r["choice"] == r["correct_answer"])
acc = {m: 100 * sum(v) / len(v) for m, v in right.items()}
per = {m: sum(sum(v) for v in c.values()) / sum(len(v) for v in c.values()) for m, c in cost.items()}
good = sorted((m for m in acc if acc[m] >= 90), key=per.get)
sets = {"All 22": list(acc), "12 at 90% or above": good,
        "10: Muse wonder and Gemini 4 hydrogen removed": [m for m in good if m not in ("meta/muse-wonder", "google/gemini-4-hydrogen")],
        "8 cheapest passing": good[:8], "7: every model above 0.5 cents removed": [m for m in good if per[m] <= 0.005],
        "4 cheapest, one per family": ["meta/muse-ember", "qwen/qwen4-35b-a3b", "z-ai/glm-5.3-flash", "google/gemini-3.5-flash-lite"]}
mean = lambda xs: sum(xs) / len(xs)  # noqa: E731
w = csv.writer(sys.stdout)
w.writerow(["set", "models", "usd_one_clip_test", "usd_two_clip_test", "usd_battery_of_five", "dearest_model", "dearest_share_pct"])
for name, ms in sets.items():
    def test(t, n):
        return n * mean([mean(cost[m][t]) for m in ms])
    one = mean([test(t, SEATS) for t in SINGLE])
    two = mean([test(t, 2 * SEATS) for t in PAIR])
    total = sum(test(t, SEATS) for t in SINGLE) + sum(test(t, 2 * SEATS) for t in PAIR)
    top = max(ms, key=per.get)
    w.writerow([name, len(ms), f"{one:.2f}", f"{two:.2f}", f"{total:.2f}", top, f"{100 * per[top] / sum(per[m] for m in ms):.0f}"])
