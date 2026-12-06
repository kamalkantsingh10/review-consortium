"""Everything derived from the logs: result, Record files, Dataset, manifest (AD-4). Pure.

Every function here takes plain data (test.json, the Board snapshot, replayed
events) and returns plain data or text, so the files can be rebuilt byte-identically.
"""

from __future__ import annotations

import csv
import io
from collections import Counter, defaultdict
from datetime import datetime

from consortium.core.cost import usd
from consortium.core.display import TestMeta
from consortium.core.render import COULD_NOT_TELL
from consortium.core.trials import TestState, choice_of

ATTRS = ("profile", "nars", "age_band", "gender", "cultural_region", "robot_experience")
POLL_NOTE = "This was a poll, not a study: the result is design feedback, not research evidence."

TRIAL_COLUMNS = [
    "session_id", "project", "purpose", "pool_version", "test_id", "test_name", "kind", "question",
    "trial", "reviewer", "model_id", "model", "family", *ATTRS, "order", "repeat", "clip_a", "clip_b",
    "status", "choice", "position", "correct_answer", "correct", "attempts", "seconds", "cost_usd",
    "cost_estimated", "served_by", "started", "ended", "calibration", "description", "comment",
]


def _secs(a: str | None, b: str | None) -> float:
    if not a or not b:
        return 0.0
    f = "%Y-%m-%dT%H:%M:%S.%fZ"
    return round((datetime.strptime(b, f) - datetime.strptime(a, f)).total_seconds(), 3)


def correct_of(meta: TestMeta, choice: str | None) -> bool | None:
    if meta.correct_answer is None or choice is None:
        return None
    return choice.lower() == meta.correct_answer.lower()


def trial_rows(session: dict, meta: TestMeta, reviewers: list[dict], models: list[dict], st: TestState) -> list[dict]:
    rev = {r["id"]: r for r in reviewers}
    mod = {m["id"]: m for m in models}
    rows = []
    for key in sorted(st.trials):
        t = st.trials[key]
        r, m = rev[t["reviewer"]], mod[rev[t["reviewer"]]["model_id"]]
        choice, pos = choice_of(t["order"], t["answer"]) if t["state"] == "valid" else (None, None)
        ok = correct_of(meta, choice)
        cal = st.calibration.get(r["model_id"], {})
        rows.append({
            "session_id": session["session_id"], "project": session["project"], "purpose": session["purpose"],
            "pool_version": session["pool_version"], "test_id": meta.test_id, "test_name": meta.name,
            "kind": meta.kind, "question": meta.question, "trial": key, "reviewer": r["id"],
            "model_id": r["model_id"], "model": m["model"], "family": m["family"],
            **{a: r[a] for a in ATTRS}, "order": t["order"], "repeat": t["repeat"],
            "clip_a": meta.clips[0], "clip_b": meta.clips[1] if len(meta.clips) > 1 else "",
            "status": t["state"], "choice": choice or "", "position": pos or "",
            "correct_answer": meta.correct_answer or "", "correct": "" if ok is None else int(ok),
            "attempts": t["ended"] + t["lost"], "seconds": round(t["seconds"], 3), "cost_usd": usd(t["cost"]),
            "cost_estimated": int(t["cost_estimated"]), "served_by": t["served_by"],
            "started": t["first_start"] or "", "ended": t["end"] or "",
            "calibration": ";".join(f"{c}={cal.get(c, 'unchecked')}" for c in meta.cues),
            "description": t["description"], "comment": t["comment"],
        })
    return rows


def to_csv(rows: list[dict], columns: list[str]) -> str:
    buf = io.StringIO()
    wr = csv.DictWriter(buf, fieldnames=columns, lineterminator="\n")
    wr.writeheader()
    wr.writerows(rows)
    return buf.getvalue()


def options_of(meta: TestMeta) -> list[str]:
    """The answers a Vote can be: A and B for two Clips, else the caller's two; plus "Could not tell" if offered."""
    return (["A", "B"] if meta.kind == "pair" else list(meta.answers)) + ([COULD_NOT_TELL] if meta.could_not_tell else [])


def _tally(rows: list[dict], options: list[str]) -> dict:
    c = Counter(r["choice"] for r in rows if r["status"] == "valid")
    out = {o: c.get(o, 0) for o in options}
    out["no_answer"] = sum(1 for r in rows if r["status"] in ("invalid", "refused", "failed"))
    return out


def stability(rows: list[dict]) -> dict:
    """Consistency of each Reviewer with itself, and position-following on pairs (FR-26)."""
    per: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        if r["status"] == "valid":
            per[r["reviewer"]].append(r)
    reviewers, by_model = {}, defaultdict(list)
    pos_pairs = pos_followed = 0
    for rid, rs in per.items():
        entry: dict = {}
        if len(rs) >= 2:
            top = Counter(x["choice"] for x in rs).most_common(1)[0][1]
            entry["consistency"] = round(top / len(rs), 3)
            by_model[rs[0]["model_id"]].append(entry["consistency"])
        reps: dict[int, dict[str, dict]] = defaultdict(dict)
        for x in rs:
            if x["order"] in ("ab", "ba"):
                reps[x["repeat"]][x["order"]] = x
        both = [v for v in reps.values() if len(v) == 2 and v["ab"]["position"] and v["ba"]["position"]]
        if both:
            followed = sum(1 for v in both if v["ab"]["position"] == v["ba"]["position"])
            entry["pairs"], entry["followed_position"] = len(both), followed
            pos_pairs += len(both)
            pos_followed += followed
        if entry:
            reviewers[rid] = entry
    return {
        "reviewers": dict(sorted(reviewers.items())),
        "consistency_by_model": {m: round(sum(v) / len(v), 3) for m, v in sorted(by_model.items())},
        "position_pairs": pos_pairs, "position_followed": pos_followed,
        "position_followed_share": round(pos_followed / pos_pairs, 3) if pos_pairs else None,
    }


def result(session: dict, meta: TestMeta, reviewers: list[dict], models: list[dict], st: TestState,
           record_path: str) -> dict:
    rows = trial_rows(session, meta, reviewers, models, st)
    options = options_of(meta)
    finished = st.finished is not None
    res: dict = {
        "test_id": meta.test_id, "name": meta.name, "state": "finished" if finished else "running",
        "kind": meta.kind, "question": meta.question, "options": options,
        "pool_version": session["pool_version"], "purpose": session["purpose"], "record_path": record_path,
        "trials": len(rows), "tally": _tally(rows, options),
        "tally_by_model": {}, "tally_by_nars": {}, "tally_by_age_band": {},
    }
    for field, name in (("model_id", "tally_by_model"), ("nars", "tally_by_nars"), ("age_band", "tally_by_age_band")):
        for level in sorted({r[field] for r in rows}):
            res[name][level] = _tally([r for r in rows if r[field] == level], options)
    if meta.kind == "pair":
        valid = [r for r in rows if r["status"] == "valid"]
        res["position"] = {"chose_first_shown": sum(1 for r in valid if r["position"] == 1),
                           "chose_second_shown": sum(1 for r in valid if r["position"] == 2)}
        res["note_pair"] = "A is the first Clip you sent, B the second. Each Reviewer saw both orders; a Vote counts for the Clip, not the side."
    fails: dict = {"by_model": {}, "by_attribute": {}}
    for m in sorted({r["model_id"] for r in rows}):
        c = Counter(r["status"] for r in rows if r["model_id"] == m)
        fails["by_model"][m] = {s: c.get(s, 0) for s in ("invalid", "refused", "failed")}
    for a in ("nars", "age_band", "gender"):
        for level in sorted({r[a] for r in rows}):
            c = Counter(r["status"] for r in rows if r[a] == level)
            fails["by_attribute"][f"{a}={level}"] = {s: c.get(s, 0) for s in ("invalid", "refused", "failed")}
    res["failures"] = fails
    res["retried_trials"] = sum(1 for r in rows if r["attempts"] > 1)
    total = sum(st.trials[k]["cost"] for k in st.trials)
    by_model: dict[str, float] = defaultdict(float)
    for r in rows:
        by_model[r["model_id"]] += st.trials[r["trial"]]["cost"]
    res["cost_usd"] = usd(total)
    res["cost_usd_by_model"] = {m: usd(v) for m, v in sorted(by_model.items())}
    res["cost_estimated_trials"] = sum(r["cost_estimated"] for r in rows)
    res["duration_seconds"] = _secs(st.started, st.finished)
    res["calibration_by_model"] = {m: {c: v.get(c, "unchecked") for c in meta.cues}
                                   for m, v in sorted(st.calibration.items())} if meta.cues else {}
    if meta.correct_answer is not None:
        res["correct_answer"] = meta.correct_answer
        scored = [r for r in rows if r["correct"] != ""]
        res["right"], res["wrong"] = sum(r["correct"] for r in scored), sum(1 - r["correct"] for r in scored)
        res["right_by_model"] = {}
        for m in sorted({r["model_id"] for r in rows}):
            ms = [r for r in scored if r["model_id"] == m]
            res["right_by_model"][m] = {"right": sum(r["correct"] for r in ms), "of": len(ms)}
    res["stability"] = stability(rows)
    per: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        per[r["reviewer"]].append(r)
    res["reviewers"] = [{
        "reviewer": rid, "model_id": rs[0]["model_id"], "nars": rs[0]["nars"], "age_band": rs[0]["age_band"],
        "calibration": rs[0]["calibration"], "state": st.seat(rid)["state"], "label": st.seat(rid)["label"],
        "votes": [{"order": r["order"], "repeat": r["repeat"], "status": r["status"], "choice": r["choice"],
                   **({"correct": bool(r["correct"])} if r["correct"] != "" else {}),
                   "description": r["description"], "comment": r["comment"]} for r in rs],
    } for rid, rs in sorted(per.items())]
    if session["purpose"] == "poll":
        res["note"] = POLL_NOTE
    return res


def votes_txt(meta: TestMeta, res: dict) -> str:
    out = [f"Test {meta.test_id}: {meta.name}", f"Question: {meta.question}",
           f"Options: {', '.join(res['options'])}", ""]
    if meta.correct_answer is not None:
        out[3:3] = [f"Correct answer (known to the server only): {meta.correct_answer}"]
    for r in res["reviewers"]:
        out.append(f"{r['reviewer']}  ({r['model_id']}, attitude to robots: {r['nars']}, age {r['age_band']})")
        for v in r["votes"]:
            where = "" if v["order"] == "a" else f" [order {v['order'].upper()}]"
            rep = f" [repeat {v['repeat']}]" if meta.repeats > 1 else ""
            if v["status"] == "valid":
                mark = "" if "correct" not in v else ("  (right)" if v["correct"] else "  (wrong)")
                out += [f"  Vote{where}{rep}: {v['choice']}{mark}", f"    Saw: {v['description']}",
                        f"    Why: {v['comment']}"]
            else:
                out.append(f"  No answer{where}{rep}: {v['status']}")
        out.append("")
    return "\n".join(out)


def summary_md(meta: TestMeta, res: dict) -> str:
    t = res["tally"]
    lines = [f"# {meta.test_id}: {meta.name}", "", meta.description or "(no description)", "",
             f"- Question: {meta.question}", f"- Clips: {', '.join(meta.clips)}",
             f"- State: {res['state']}",
             f"- Trials: {res['trials']} ({meta.repeats} repeat(s){', both orders' if meta.kind == 'pair' else ''})",
             "- Votes: " + ", ".join(f"{o} {t[o]}" for o in res["options"]) + f", no answer {t['no_answer']}",
             f"- Trials that needed a retry: {res['retried_trials']}",
             f"- Cost: ${res['cost_usd']}" + (f" ({res['cost_estimated_trials']} trial(s) include an estimate)" if res["cost_estimated_trials"] else ""),
             f"- Duration: {res['duration_seconds']} s", f"- Pool version: {res['pool_version']}"]
    if "correct_answer" in res:
        lines.append(f"- Correct answer: {res['correct_answer']}. Right {res['right']}, wrong {res['wrong']}.")
    lines += ["", "## By model", "", "| Model | " + " | ".join(res["options"]) + " | No answer | Cost |", "|---|" + "---|" * (len(res["options"]) + 2)]
    for m, tm in res["tally_by_model"].items():
        lines.append(f"| {m} | " + " | ".join(str(tm[o]) for o in res["options"]) + f" | {tm['no_answer']} | ${res['cost_usd_by_model'].get(m, '0')} |")
    if res.get("note"):
        lines += ["", res["note"]]
    return "\n".join(lines) + "\n"


# ---- Dataset and manifest ---------------------------------------------------

TEST_COLUMNS = ["session_id", "test_id", "name", "description", "kind", "question", "options", "clips",
                "repeats", "cues", "correct_answer", "state", "trials", "valid", "no_answer", "retried_trials",
                "cost_usd", "duration_seconds", "started", "finished"]
REVIEWER_COLUMNS = ["reviewer", "model_id", "model", "family", *ATTRS, "card"]

CODEBOOK = """# Codebook

Pool version {pool_version}. Session {session_id} ({purpose}).

## Unit of analysis

{persona}

A Reviewer is one Persona played by one Model. Reviewers that share a Model are NOT independent
participants: they share that Model's habits. Treat Reviewer, Model and Clip as crossed factors, and
report results split by Model. This tool computes tallies only; it does no statistics.

## votes.csv: one row per Trial (one request to one Reviewer)

| Column | Meaning |
|---|---|
| session_id, project, purpose | The Session. purpose is `study`, `poll` or `benchmark`; a poll is not research evidence. |
| pool_version | The version of the Reviewer Pool that answered. |
| test_id, test_name, kind, question | The Test. kind is `single` (one Clip) or `pair` (two Clips). |
| trial | `<reviewer>/<order>/<repeat>`. |
| reviewer | Reviewer ID. |
| model_id, model, family | The Model that plays this Reviewer. |
| profile | Big Five profile, H or L for Openness, Conscientiousness, Extraversion, Agreeableness, Neuroticism. |
| nars | Attitude to robots: `low` = at ease, `high` = uneasy. |
| age_band, gender, cultural_region, robot_experience | Persona attributes. |
| order | `a` for one Clip; `ab` or `ba` for the order a pair was shown in. |
| repeat | Repeat number, from 1. |
| clip_a, clip_b | Anonymized Clip IDs. A is the first Clip the caller sent. |
| status | `valid`, or why there is no Vote: `invalid`, `refused`, `failed` (after 3 tries). |
| choice | The Vote. For a pair: `A` or `B`, the Clip chosen, whatever side it was shown on. |
| position | For a pair: 1 if the chosen Clip was shown first, 2 if second. |
| correct_answer, correct | For a Calibration test: the known answer, and 1 or 0. Reviewers never saw it. |
| attempts | Tries used (1 to 3, plus any lost to a server stop). |
| seconds | Time the Model took, summed over tries. |
| cost_usd | What the provider charged, summed over tries. |
| cost_estimated | 1 if any try's cost was estimated because the provider reported none. |
| served_by | The provider and model that actually answered. |
| started, ended | UTC times. |
| calibration | For each cue the Test names: whether this Reviewer's Model passed calibration when the Test started. |
| description | What the Reviewer said it saw and heard. |
| comment | The Reviewer's stated reason. A Model's stated reason is illustration, not evidence of why it chose. |

## tests.csv: one row per Test. reviewers.csv: one row per Reviewer on the Board, with its Persona card.
"""


def test_row(session: dict, meta: TestMeta, res: dict, st: TestState) -> dict:
    t = res["tally"]
    return {"session_id": session["session_id"], "test_id": meta.test_id, "name": meta.name,
            "description": meta.description, "kind": meta.kind, "question": meta.question,
            "options": "|".join(res["options"]), "clips": "|".join(meta.clips), "repeats": meta.repeats,
            "cues": "|".join(meta.cues), "correct_answer": meta.correct_answer or "", "state": res["state"],
            "trials": res["trials"], "valid": sum(t[o] for o in res["options"]), "no_answer": t["no_answer"],
            "retried_trials": res["retried_trials"], "cost_usd": res["cost_usd"],
            "duration_seconds": res["duration_seconds"], "started": st.started or "", "finished": st.finished or ""}


def reviewer_rows(reviewers: list[dict], models: list[dict]) -> list[dict]:
    mod = {m["id"]: m for m in models}
    return [{"reviewer": r["id"], "model_id": r["model_id"],
             "model": mod[r["model_id"]]["model"], "family": mod[r["model_id"]]["family"],
             **{a: r[a] for a in ATTRS}, "card": r["card"]} for r in reviewers]


def manifest(session: dict, models: list[dict], reviewers: list[dict], tests: list[dict], served: dict,
             briefing: str) -> dict:
    return {
        "session_id": session["session_id"], "project": session["project"], "purpose": session["purpose"],
        "pool_version": session["pool_version"], "models_mode": session.get("models_mode", ""),
        "created": session["created"],
        "models": [{k: m[k] for k in ("id", "family", "provider", "model", "upstream", "temperature",
                                      "max_output_tokens", "reasoning_effort")} for m in models],
        "served_by": served, "board": [r["id"] for r in reviewers], "board_size": len(reviewers),
        "persona_sent": session.get("persona_sent", True), "briefing": briefing,
        "response_format": '{"description": "...", "vote": "...", "comment": "..."}',
        "retry_rule": "up to 3 tries per Trial for any failure",
        "tests": tests,
        "cost_usd_total": usd(sum(float(t["cost_usd"]) for t in tests)),
        "unit_of_analysis": "Reviewers that share a Model are not independent; Reviewer, Model and Clip are crossed factors.",
    }
