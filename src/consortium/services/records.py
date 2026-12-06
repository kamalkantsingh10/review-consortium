"""Write the derived files of an Output folder from its logs (AD-4).

Everything here can be deleted and rebuilt byte-identically with `rebuild`.
"""

from __future__ import annotations

import json
from pathlib import Path

from consortium.core import tally
from consortium.core.display import TestMeta
from consortium.core.render import BRIEFING, BRIEFING_PLAIN
from consortium.core.trials import TestState, annotate, replay
from consortium.outdir import files

TEMPLATE = Path(__file__).resolve().parent.parent / "outdir" / "board.html"
DERIVED = ("trials.csv", "votes.txt", "summary.md", "replay.html")


def load_board(folder: Path) -> tuple[list[dict], list[dict]]:
    return files.read_jsonl(folder / "board" / "reviewers.jsonl"), files.read_json(folder / "board" / "models.json")


def test_dirs(folder: Path) -> list[Path]:
    root = folder / "tests"
    return sorted(p for p in root.iterdir() if (p / "test.json").exists()) if root.exists() else []


def load_test(test_dir: Path) -> tuple[TestMeta, list[dict], TestState]:
    meta = TestMeta.model_validate(files.read_json(test_dir / "test.json"))
    events = files.read_jsonl(test_dir / "timeline.jsonl")
    return meta, events, replay(events)


def view_payload(session: dict, meta: TestMeta, reviewers: list[dict], models: list[dict], events: list[dict],
                 st: TestState, clip_urls: list[str], display: dict | None = None) -> dict:
    """What the Board view needs for one Test. Names and portraits only via `display`."""
    fam = {m["id"]: m for m in models}
    ann = annotate(events)
    for a in ann:  # mark right or wrong on a Calibration test (the page never computes it)
        if "detail" in a and a["detail"]["status"] == "valid":
            ok = tally.correct_of(meta, a["detail"]["choice"])
            if ok is not None:
                a["detail"]["correct"] = ok
    return {
        "session": {"session_id": session["session_id"], "project": session["project"], "purpose": session["purpose"],
                    "pool_version": session["pool_version"]},
        "test": {"test_id": meta.test_id, "name": meta.name, "description": meta.description, "kind": meta.kind,
                 "question": meta.question, "options": tally.options_of(meta),
                 "clips": meta.clips, "clip_urls": clip_urls, "clip_seconds": meta.clip_seconds,
                 "repeats": meta.repeats, "correct_answer": meta.correct_answer, "cues": meta.cues,
                 "started": st.started, "finished": st.finished},
        "board": [{"id": r["id"], "model_id": r["model_id"],
                   "family": fam[r["model_id"]]["family"], "model": fam[r["model_id"]]["model"],
                   **{a: r[a] for a in tally.ATTRS},
                   "name": (display or {}).get("names", {}).get(r["id"], ""),
                   "portrait": (display or {}).get("portraits", {}).get(r["id"], "")} for r in reviewers],
        "events": ann,
        "seats": [st.seat(r["id"]) for r in reviewers],
    }


def write_test(folder: Path, session: dict, test_dir: Path) -> dict:
    """Write one Test's derived files; returns its result."""
    reviewers, models = load_board(folder)
    meta, events, st = load_test(test_dir)
    res = tally.result(session, meta, reviewers, models, st, str(test_dir))
    rows = tally.trial_rows(session, meta, reviewers, models, st)
    files.write_text(test_dir / "trials.csv", tally.to_csv(rows, tally.TRIAL_COLUMNS))
    files.write_text(test_dir / "votes.txt", tally.votes_txt(meta, res))
    files.write_text(test_dir / "summary.md", tally.summary_md(meta, res))
    payload = view_payload(session, meta, reviewers, models, events, st,
                           [f"../../clips/{c}.mp4" for c in meta.clips], _offline_display(folder))
    html = TEMPLATE.read_text(encoding="utf-8").replace(
        "/*EMBED*/null", json.dumps(payload, ensure_ascii=False, sort_keys=True).replace("</", "<\\/"))
    files.write_text(test_dir / "replay.html", html)
    return res


def _offline_display(folder: Path) -> dict:
    """Names and portraits copied under display/ for offline replay (never read by the Dataset)."""
    d = folder / "display"
    names = files.read_json(d / "names.json") if (d / "names.json").exists() else {}
    portraits = {p.stem: f"../../display/portraits/{p.name}" for p in sorted((d / "portraits").glob("*"))} if (d / "portraits").exists() else {}
    return {"names": names, "portraits": portraits}


def write_dataset(folder: Path, session: dict) -> None:
    """Dataset and manifest across every Test of the folder."""
    if not (folder / "board" / "models.json").exists():
        return
    reviewers, models = load_board(folder)
    all_rows, test_rows, tests_manifest = [], [], []
    served: dict[str, dict[str, int]] = {}
    for td in test_dirs(folder):
        meta, _events, st = load_test(td)
        res = tally.result(session, meta, reviewers, models, st, str(td))
        rows = tally.trial_rows(session, meta, reviewers, models, st)
        all_rows += rows
        test_rows.append(tally.test_row(session, meta, res, st))
        tests_manifest.append({"test_id": meta.test_id, "name": meta.name, "question": meta.question,
                               "kind": meta.kind, "clips": meta.clips, "clip_sha256": meta.clip_sha256,
                               "repeats": meta.repeats, "state": res["state"], "trials": res["trials"],
                               "tally": res["tally"], "cost_usd": res["cost_usd"],
                               "started": st.started, "finished": st.finished})
        for r in rows:
            if r["served_by"]:
                by = served.setdefault(r["model_id"], {})
                by[r["served_by"]] = by.get(r["served_by"], 0) + 1
    ds = folder / "dataset"
    files.write_text(ds / "votes.csv", tally.to_csv(all_rows, tally.TRIAL_COLUMNS))
    files.write_text(ds / "tests.csv", tally.to_csv(test_rows, tally.TEST_COLUMNS))
    files.write_text(ds / "reviewers.csv", tally.to_csv(tally.reviewer_rows(reviewers, models), tally.REVIEWER_COLUMNS))
    files.write_text(ds / "codebook.md", tally.CODEBOOK.format(
        pool_version=session["pool_version"], session_id=session["session_id"], purpose=session["purpose"],
        persona=("The Persona card was sent to the Model with every request." if session.get("persona_sent", True) else
                 "The Persona card was NOT sent to the Model. A Reviewer's name, portrait and Persona attributes (profile, "
                 "nars, age_band, gender, cultural_region, robot_experience, card) are for display only and did not "
                 "reach the Model: every Reviewer of a Model received the same request.")))
    files.write_json(folder / "manifest.json", tally.manifest(session, models, reviewers, tests_manifest, served,
                                                              BRIEFING if session.get("persona_sent", True) else BRIEFING_PLAIN))


def rebuild(folder: Path) -> None:
    """Rebuild every derived file of an Output folder from its logs and snapshot."""
    session = public_session(files.read_json(folder / "session.json"))
    for td in test_dirs(folder):
        write_test(folder, session, td)
    write_dataset(folder, session)


def public_session(raw: dict) -> dict:
    """session.json without what derived files must never carry."""
    return {k: v for k, v in raw.items() if k not in ("clip_salt", "seed")}
