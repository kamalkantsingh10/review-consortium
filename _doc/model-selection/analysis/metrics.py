"""Compute the model-selection measures from the vote tables.

    python3 analysis/metrics.py stage1-screening/benchmark-wide-01 [more run folders] > metrics.csv

Each run folder holds a votes.csv written by the Review Consortium. One output row per model.
"""
import collections
import csv
import re
import sys

# Known answers for tests that were sent as ordinary tests (no correct answer recorded in the run).
TRUTH = {"Drone shot check": "Yes", "Drone shot check 2": "No", "OLAF blink": "Yes", "OLAF eyes close": "Yes",
         "Which is the drone shot": "A"}
SILENT = ("Drone clip", "Fixed clip", "Drone shot check", "Drone shot check 2")  # single clips with no sound at all

UNEASE = re.compile(r"uneas|nervous|wary|unsettl|distance|uncomfortab|creep|cautious|anxious|worr", re.I)
NO_SOUND = re.compile(r"no (sound|audio|speech|talking|distinct|dialogue|music|noise)|silent|without (any )?(sound|audio)|"
                      r"did not hear|didn't hear|heard no|hear no|no one talking|quiet", re.I)
SOUND = re.compile(r"(hear|heard|sound of|sounds of|accompanied by|music play|background music|soundtrack|"
                   r"ambient (sound|noise|audio)|gentle (music|sound)|wind (blow|noise)|lapping|birds? (chirp|sing)|hum of|engine)", re.I)


def claims_sound(description: str) -> bool:
    """A sentence reports a sound, and that sentence does not say there was none."""
    return any(SOUND.search(s) and not NO_SOUND.search(s) for s in re.split(r"(?<=[.!?])\s+", description))


def pct(a: int, b: int) -> str:
    return f"{100 * a / b:.1f}" if b else ""


def main(folders: list[str]) -> None:
    rows = []
    for f in folders:
        for r in csv.DictReader(open(f.rstrip("/") + "/votes.csv")):
            r["truth"] = r["correct_answer"] or TRUTH.get(r["test_name"], "")
            r["run"] = f
            rows.append(r)
    tests = sorted({r["test_name"] for r in rows})
    out = []
    for model in sorted({r["model"] for r in rows}):
        mine = [r for r in rows if r["model"] == model]
        valid = [r for r in mine if r["status"] == "valid"]
        row = {"model": model, "trials": len(mine), "answered_pct": pct(len(valid), len(mine))}
        known = [r for r in mine if r["truth"]]
        row["right_pct"] = pct(sum(r["status"] == "valid" and r["choice"] == r["truth"] for r in known), len(known))
        for t in tests:
            k = [r for r in known if r["test_name"] == t]
            row[f"right_pct: {t}"] = pct(sum(r["status"] == "valid" and r["choice"] == r["truth"] for r in k), len(k))
            row[f"n: {t}"] = len(k) or ""
        silent = [r for r in valid if r["test_name"] in SILENT]
        row["invented_sound_pct"] = pct(sum(claims_sound(r["description"]) for r in silent), len(silent))
        row["silent_answers"] = len(silent)
        groups = collections.defaultdict(list)
        for r in valid:
            groups[(r["run"], r["test_id"], r["reviewer"])].append(r["choice"])
        multi = [v for v in groups.values() if len(v) >= 2]
        row["stable_pct"] = pct(sum(len(set(v)) == 1 for v in multi), len(multi))
        hi = [r for r in valid if r["nars"] == "high"]
        lo = [r for r in valid if r["nars"] == "low"]
        row["unease_uneasy_pct"] = pct(sum(bool(UNEASE.search(r["comment"])) for r in hi), len(hi))
        row["unease_at_ease_pct"] = pct(sum(bool(UNEASE.search(r["comment"])) for r in lo), len(lo))
        row["persona_gap_points"] = (f"{float(row['unease_uneasy_pct']) - float(row['unease_at_ease_pct']):.1f}"
                                     if hi and lo else "")
        row["could_not_tell"] = sum(r["choice"] == "Could not tell" for r in valid)
        row["cents_per_trial"] = f"{100 * sum(float(r['cost_usd'] or 0) for r in mine) / len(mine):.3f}"
        out.append(row)
    cols = list(dict.fromkeys(k for r in out for k in r))
    w = csv.DictWriter(sys.stdout, fieldnames=cols)
    w.writeheader()
    w.writerows(out)


if __name__ == "__main__":
    main(sys.argv[1:])
