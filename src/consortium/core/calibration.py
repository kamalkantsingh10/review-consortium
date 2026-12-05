"""Calibration scoring and status (FR-24, FR-25) and the benchmark table (FR-27). Pure."""

from __future__ import annotations

from collections import defaultdict

THRESHOLD = 0.8  # share of known-answer Votes a Model must get right, on each kind of Clip


def score(rows: list[dict], signatures: dict[str, str]) -> dict[str, dict]:
    """Per Model signature: right and total known-answer Votes of one Calibration test."""
    out: dict[str, dict] = {}
    for r in rows:
        if r["correct"] == "":
            continue
        s = out.setdefault(signatures[r["model_id"]], {"right": 0, "total": 0, "model": r["model"]})
        s["right"] += int(r["correct"])
        s["total"] += 1
    return out


def status(result_rows: list[dict], signature: str, threshold: float = THRESHOLD) -> dict[str, str]:
    """cue -> pass | fail | incomplete, for one Model signature.

    A cue passes only if the Model is right at or above the threshold both on Clips
    with the cue and on matched Clips without it. With only one kind checked it is
    `incomplete`. Rows of other signatures (other settings) do not count.
    """
    agg: dict[str, dict[int, list[int]]] = defaultdict(lambda: {0: [0, 0], 1: [0, 0]})
    for r in result_rows:
        if r["signature"] == signature:
            a = agg[r["cue"]][1 if r["present"] else 0]
            a[0] += r["right"]
            a[1] += r["total"]
    out = {}
    for cue, kinds in sorted(agg.items()):
        shares = [k[0] / k[1] if k[1] else None for k in (kinds[1], kinds[0])]
        if any(s is not None and s < threshold for s in shares):
            out[cue] = "fail"
        elif None in shares:
            out[cue] = "incomplete"
        else:
            out[cue] = "pass"
    return out


def out_of_date(result_rows: list[dict], current_signatures: set[str]) -> list[dict]:
    """Earlier results that no longer apply: other settings or another Model."""
    seen = {}
    for r in result_rows:
        if r["signature"] not in current_signatures:
            seen[(r["model"], r["signature"], r["cue"])] = {"model": r["model"], "cue": r["cue"], "last_checked": r["ts"]}
    return list(seen.values())


BENCH_COLUMNS = ["candidate", "model", "upstream", "cue", "right_with_cue", "of_with_cue", "right_without_cue",
                 "of_without_cue", "passes", "consistency", "failed_tries_share", "cost_per_trial_usd",
                 "seconds_per_trial", "trials", "cost_usd"]


def benchmark_table(rows: list[dict], cue_present: dict[str, bool | None], models: list[dict],
                    tries: dict[str, list[int]], threshold: float = THRESHOLD) -> list[dict]:
    """One row per candidate and cue. `rows` are Trial rows of all benchmark Tests;
    `cue_present` maps test_id -> whether its Clip has the cue; `tries` maps model_id -> [failed, all]."""
    out = []
    for m in models:
        mine = [r for r in rows if r["model_id"] == m["id"]]
        n = len(mine) or 1
        cost = sum(float(r["cost_usd"]) for r in mine)
        secs = sum(float(r["seconds"]) for r in mine)
        cons = _consistency(mine)
        failed, total = tries.get(m["id"], [0, 0])
        cues = sorted({c for r in mine for c in r["cues"]}) or [""]
        for cue in cues:
            w = [r for r in mine if cue in r["cues"] and cue_present.get(r["test_id"]) is True and r["correct"] != ""]
            wo = [r for r in mine if cue in r["cues"] and cue_present.get(r["test_id"]) is False and r["correct"] != ""]
            rw, rwo = sum(r["correct"] for r in w), sum(r["correct"] for r in wo)
            ok = "incomplete" if not w or not wo else (
                "pass" if rw / len(w) >= threshold and rwo / len(wo) >= threshold else "fail")
            if any(len(x) and y / len(x) < threshold for x, y in ((w, rw), (wo, rwo))):
                ok = "fail"
            out.append({"candidate": m["id"], "model": m["model"], "upstream": m.get("upstream") or "",
                        "cue": cue, "right_with_cue": rw, "of_with_cue": len(w), "right_without_cue": rwo,
                        "of_without_cue": len(wo), "passes": ok, "consistency": cons,
                        "failed_tries_share": round(failed / total, 3) if total else "",
                        "cost_per_trial_usd": f"{cost / n:.6f}", "seconds_per_trial": round(secs / n, 2),
                        "trials": len(mine), "cost_usd": f"{cost:.6f}"})
    return out


def _consistency(rows: list[dict]) -> float | str:
    """Share of (reviewer, test) groups with 2+ valid Votes in which all Votes agree."""
    groups: dict[tuple, list[str]] = defaultdict(list)
    for r in rows:
        if r["status"] == "valid":
            groups[(r["reviewer"], r["test_id"])].append(r["choice"])
    multi = [v for v in groups.values() if len(v) >= 2]
    return round(sum(1 for v in multi if len(set(v)) == 1) / len(multi), 3) if multi else ""
