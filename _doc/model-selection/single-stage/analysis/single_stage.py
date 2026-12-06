"""Measures of the single-stage run (see single-stage-plan.md).

    python3 analysis/single_stage.py single-stage/RUN-A single-stage/RUN-B > single-stage/metrics.csv
    python3 analysis/single_stage.py --misses RUN...   # list the answers the scene rule marks as a miss
"""
import csv
import re
import sys

from metrics import UNEASE, claims_sound, pct

HAPPY = r"smil|happ|joy|cheer|grin|laugh|delight|beam"
SAD = r"sad|cry|cries|tear|frown|distress|sorrow|upset|unhapp|grief|pain|down|miser|gloom|melanchol"
SCENE = {
    "Happy face": [HAPPY],
    "Angry face": [r"ang(ry|er)|frown|scowl|furrow|stern|upset|irritat|annoy|frustrat|tens|glar|displeas|aggress|"
                   r"intens|agitat|shout|yell|hostil|mad\b|serious|confront|forceful|harsh"],
    "Which looks happier": [HAPPY, SAD],
    "Cars at the junction": [r"\bcars?\b|vehicle|traffic"],
    "Which is the time-lapse": [r"time.?lapse|sped|speed|fast|accelerat|blur|streak|quick|rapid|hyperlapse"],
}
SILENT = ("Happy face", "Angry face", "Which looks happier")
DISCARDED = ("Snowy square",)  # see plan.md


def scene_ok(r: dict) -> bool:
    return all(re.search(p, r["description"], re.I) for p in SCENE[r["test_name"]])


def main(args: list[str]) -> None:
    misses = "--misses" in args
    rows = [r for f in args if not f.startswith("--") for r in csv.DictReader(open(f.rstrip("/") + "/votes.csv"))
            if r["test_name"] not in DISCARDED]
    if misses:
        for r in rows:
            if r["status"] == "valid" and not scene_ok(r):
                print(f"{r['model']} | {r['test_name']} | {r['choice']} | {r['description']}\n")
        return
    out = []
    for model in sorted({r["model"] for r in rows}):
        mine = [r for r in rows if r["model"] == model]
        valid = [r for r in mine if r["status"] == "valid"]
        silent = [r for r in valid if r["test_name"] in SILENT]
        right = 100 * sum(r["status"] == "valid" and r["choice"] == r["correct_answer"] for r in mine) / len(mine)
        scene = 100 * sum(scene_ok(r) for r in valid) / len(valid) if valid else 0.0
        clean = 100 - 100 * sum(claims_sound(r["description"]) for r in silent) / len(silent) if silent else 0.0
        answered = 100 * len(valid) / len(mine)
        row = {"model": model, "trials": len(mine), "right_pct": f"{right:.1f}", "scene_pct": f"{scene:.1f}",
               "did_not_invent_pct": f"{clean:.1f}", "answered_pct": f"{answered:.1f}",
               "average": f"{(right + scene + clean + answered) / 4:.1f}",
               "cents_per_trial": f"{100 * sum(float(r['cost_usd'] or 0) for r in mine) / len(mine):.3f}"}
        for t in SCENE:
            k = [r for r in mine if r["test_name"] == t]
            row[f"right_pct: {t}"] = pct(sum(r["status"] == "valid" and r["choice"] == r["correct_answer"] for r in k), len(k))
        hi = [r for r in valid if r["nars"] == "high"]
        lo = [r for r in valid if r["nars"] == "low"]
        gap = (100 * sum(bool(UNEASE.search(r["comment"])) for r in hi) / len(hi)
               - 100 * sum(bool(UNEASE.search(r["comment"])) for r in lo) / len(lo)) if hi and lo else 0.0
        row["persona_gap_points"] = f"{gap:.1f}"
        row["could_not_tell"] = sum(r["choice"] == "Could not tell" for r in valid)
        out.append(row)
    out.sort(key=lambda r: -float(r["average"]))
    w = csv.DictWriter(sys.stdout, fieldnames=list(out[0]))
    w.writeheader()
    w.writerows(out)


if __name__ == "__main__":
    main(sys.argv[1:])
