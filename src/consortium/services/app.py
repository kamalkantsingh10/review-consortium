"""The use cases. Both faces (MCP tools and the Board view) go through `App` (AD-2).

One `App` per process. All writes of a Session happen here, on the event loop,
one at a time (the Session's single writer, AD-4).
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import logging
import os
import re
import secrets
import shutil
from pathlib import Path
from typing import Any

from consortium.core import boards, calibration, tally
from consortium.core import cost as costs
from consortium.core import pool as pools
from consortium.core import trials as T
from consortium.core.display import TestMeta
from consortium.core.errors import ConsortiumError
from consortium.core.personas import DEFAULT_SEED
from consortium.core.pool import ModelDef, Pool, Reviewer
from consortium.core.render import COULD_NOT_TELL, PAIR_ANSWERS, render
from consortium.core.util import sha256
from consortium.engine.dispatch import Engine, Run
from consortium.home.store import Home
from consortium.media import ffmpeg
from consortium.models.base import Model
from consortium.outdir import files
from consortium.services import records

log = logging.getLogger(__name__)

PURPOSES = ("study", "poll")
DEFAULT_REPEATS = {"study": 2, "poll": 1, "benchmark": 2}
MAX_REPEATS = 5
BENCH_PERSONAS = 8


class TestRun:
    """One Test in memory: its folder, replayed state and live subscribers."""

    __test__ = False

    def __init__(self, folder: Path, meta: TestMeta, state: T.TestState) -> None:
        self.folder, self.meta, self.state = folder, meta, state
        self.annotated: list[dict] = []
        self.subscribers: set[asyncio.Queue] = set()
        self.task: asyncio.Task | None = None

    # the Writer protocol of the engine -----------------------------------
    def request(self, obj: dict) -> None:
        files.append_jsonl(self.folder / "requests.jsonl", obj)

    def response(self, obj: dict) -> None:
        files.append_jsonl(self.folder / "responses.jsonl", obj)

    def event(self, obj: dict) -> None:
        obj = {"t": files.now(), **obj}
        files.append_jsonl(self.folder / "timeline.jsonl", obj)
        a = self.state.apply(obj)
        if a:
            if "detail" in a and a["detail"]["status"] == "valid":
                ok = tally.correct_of(self.meta, a["detail"]["choice"])
                if ok is not None:
                    a["detail"]["correct"] = ok
            self.annotated.append(a)
        for q in list(self.subscribers):
            q.put_nowait(a or {"tick": obj["e"]})


class Session:
    def __init__(self, folder: Path, info: dict) -> None:
        self.folder, self.info = folder, info
        self.lock = files.Lock(folder)
        self.tests: dict[str, TestRun] = {}
        self.benchmark: dict | None = None

    @property
    def id(self) -> str:
        return self.info["session_id"]

    def save(self) -> None:
        files.write_json(self.folder / "session.json", self.info)

    def running(self) -> TestRun | None:
        return next((t for t in self.tests.values() if t.task is not None and not t.task.done()), None)

    def public(self) -> dict:
        return records.public_session(self.info)


class App:
    def __init__(self, home: Home, adapters: dict[str, Model], *, live: bool, concurrency: int = 8,
                 backoff_base: float = 2.0, default_models: list[ModelDef] | None = None) -> None:
        self.home, self.live = home, live
        self.engine = Engine(adapters, concurrency=concurrency, backoff_base=backoff_base)
        self.sessions: dict[str, Session] = {}
        self.default_models = default_models
        self.pool: Pool = self._ensure_pool()

    # ====================================================================== Pool
    def _ensure_pool(self) -> Pool:
        """On first launch the default Pool is built (FR-2a). Later launches load the current one."""
        current = self.home.get("current_pool")
        if current and self.home.has_pool(current):
            stored = self.home.load_pool(current)
            # The same seed and Models must give the same Pool. If they no longer do, the Persona
            # generator or the wording changed since it was built: publish the new version.
            fresh = pools.build(stored.seed, list(stored.models))
            if fresh.version == stored.version:
                return stored
            self.home.save_pool(fresh, files.now(), f"rebuilt: Personas or wording changed since {stored.version}")
            log.warning("Pool %s was built by older Persona rules; now using %s", stored.version, fresh.version)
            return fresh
        pool = pools.build(DEFAULT_SEED, self.default_models)
        self.home.save_pool(pool, files.now(), "default Pool built at first launch")
        return pool

    def build_pool(self, seed: int | None = None, models: list[dict] | None = None) -> dict:
        defs = None
        if models is not None:
            try:
                defs = [ModelDef.model_validate(m) for m in models]
            except Exception as err:
                raise ConsortiumError("models_invalid", f"a Model definition is not valid: {str(err)[:200]}",
                                      "give each Model: id, family, provider, model") from err
        pool = pools.build(self.pool.seed if seed is None else seed, defs or list(self.pool.models))
        new = self.home.save_pool(pool, files.now(), "build_pool")
        self.pool = pool
        return {"pool_version": pool.version, "published": new,
                "note": "new version published and made current" if new else
                        "these inputs give an existing version; nothing was changed"}

    def _adapter_provider(self, m: ModelDef) -> str:
        return m.provider if (self.live or m.provider == "fake") else "fake"

    def calibration_status(self, models: list[ModelDef] | None = None) -> dict[str, dict[str, str]]:
        rows = self.home.calibration_rows()
        return {m.id: calibration.status(rows, self._signature(m)) for m in (models or self.pool.models)}

    def _signature(self, m: ModelDef) -> str:
        """Calibration done in fake mode never counts for a real Model."""
        return m.signature() + ("" if self._adapter_provider(m) == m.provider else ":fake")

    def describe_pool(self) -> dict:
        p = self.pool
        cal = self.calibration_status()
        per_model = []
        for m in p.models:
            mine = [r for r in p.reviewers if r.model_id == m.id]
            per_model.append({"id": m.id, "family": m.family, "provider": m.provider, "model": m.model,
                              "upstream": m.upstream, "reviewers": len(mine), "calibration": cal[m.id],
                              "spread": {k: v for k, v in boards.balance(mine).items()
                                         if k in ("nars", "age_band", "gender")}})
        from consortium.core import wording
        rows = self.home.calibration_rows()
        return {
            "pool_version": p.version, "size": len(p.reviewers), "seed": p.seed,
            "models_mode": "live" if self.live else "fake (no API key: every Model is played by the Fake model)",
            "attributes": {"big_five_profile": "32 profiles, H or L for O, C, E, A, N", "nars": list(("low", "high")),
                           "age_band": list(wording.AGE_BANDS), "gender": list(wording.GENDERS),
                           "cultural_region": list(wording.REGIONS), "robot_experience": list(wording.EXPERIENCE)},
            "models": per_model,
            "balanced_set": {"size": sum(r.balanced_set for r in p.reviewers),
                             "how": "add every Reviewer marked balanced_64 = yes in the reviewer list"},
            "calibration_threshold": calibration.THRESHOLD,
            "calibration_out_of_date": calibration.out_of_date(rows, {self._signature(m) for m in p.models}),
            "wording": {"version": p.wording_version, "child_wording_approved": wording.CHILD_WORDING_APPROVED},
            "builds": self.home.pool_builds()[-10:],
        }

    def get_reviewer_list(self) -> dict:
        text = boards.reviewer_list(self.pool, self.calibration_status())
        path = self.home.pool_dir(self.pool.version) / "reviewer-list.txt"
        files.write_text(path, text)
        return {"pool_version": self.pool.version, "path": str(path), "reviewers": len(self.pool.reviewers),
                "balanced_set": [r.id for r in self.pool.reviewers if r.balanced_set], "text": text}

    # ================================================================== Sessions
    def _session(self, session_id: str) -> Session:
        s = self.sessions.get(session_id)
        if s is None:
            raise ConsortiumError("session_unknown", f"no open Session '{session_id}'",
                                  "call open_session with the Output folder to open or continue it")
        return s

    def open_session(self, output_folder: str, project: str = "", purpose: str = "poll", send_persona: bool = False) -> dict:
        if not output_folder or not str(output_folder).strip():
            raise ConsortiumError("folder_missing", "no Output folder was given", "give the path of a folder")
        if purpose not in PURPOSES:
            raise ConsortiumError("purpose_invalid", f"purpose '{purpose}' is not known", "use 'study' or 'poll'")
        folder = Path(output_folder).expanduser().resolve()
        if folder.exists() and not folder.is_dir():
            raise ConsortiumError("folder_not_a_folder", "the Output folder path is a file", "give a folder path")
        for s in self.sessions.values():
            if s.folder == folder:
                return self._session_reply(s, "this folder's Session is already open here; continuing it")
        sj = folder / "session.json"
        if sj.exists():
            info = files.read_json(sj)
            if info.get("purpose") == "benchmark":
                raise ConsortiumError("folder_is_benchmark", "this folder holds a Model benchmark",
                                      "use another folder for a Session")
            if info["pool_version"] != self.pool.version and not info.get("board_frozen"):
                raise ConsortiumError("pool_version_differs",
                                      f"this folder's Session was opened on Pool {info['pool_version']}, the current Pool is {self.pool.version}",
                                      "use a new folder, or build_pool back to that version")
            note = "continuing the Session already in this folder; project and purpose are kept as first given"
        else:
            if folder.exists() and any(folder.iterdir()):
                raise ConsortiumError("folder_not_empty", "the Output folder has files but no Session",
                                      "give an empty or new folder")
            info = {"session_id": "s_" + _b32(secrets.token_bytes(8)), "project": project or "", "purpose": purpose,
                    "pool_version": self.pool.version, "created": files.now(), "seed": secrets.randbelow(2**31),
                    "clip_salt": secrets.token_hex(16), "board": [], "board_frozen": False, "persona_sent": bool(send_persona),
                    "models_mode": "live" if self.live else "fake"}
            note = "new Session"
        s = Session(folder, info)
        if not s.lock.take():
            raise ConsortiumError("folder_in_use", "another running server holds this Output folder",
                                  "close that Session first, or use another folder")
        s.save()
        self._load_tests(s)
        self.sessions[s.id] = s
        self.home.index_session(info, folder, True)
        return self._session_reply(s, note)

    def _session_reply(self, s: Session, note: str) -> dict:
        return {"session_id": s.id, "output_folder": str(s.folder), "project": s.info["project"],
                "purpose": s.info["purpose"], "pool_version": s.info["pool_version"],
                "board_size": len(s.info["board"]), "board_frozen": s.info["board_frozen"],
                "persona_sent": s.info.get("persona_sent", True),
                "tests": len(s.tests), "note": note}

    def _load_tests(self, s: Session) -> None:
        for td in records.test_dirs(s.folder):
            meta, events, st = records.load_test(td)
            run = TestRun(td, meta, st)
            run.annotated = records.view_payload(s.public(), meta, *records.load_board(s.folder), events, st, [])["events"]
            s.tests[meta.test_id] = run

    def _board(self, s: Session) -> tuple[list[Reviewer], list[ModelDef]]:
        """The Session's Reviewers and Models: from its snapshot once frozen, else from the Pool."""
        if s.info["board_frozen"]:
            revs, mods = records.load_board(s.folder)
            return [Reviewer.model_validate(r) for r in revs], [ModelDef.model_validate(m) for m in mods]
        return [self.pool.reviewer(i) for i in s.info["board"]], list(self.pool.models)  # type: ignore[misc]

    @staticmethod
    def _cards(s: Session, revs: list[Reviewer]) -> dict[str, str | None]:
        """The Persona card each Reviewer's request carries: none, unless the Session was opened when cards
        were still sent (before 2026-12-06, no `persona_sent` in session.json). A Session never mixes the two."""
        sent = s.info.get("persona_sent", True)
        return {r.id: r.card if sent else None for r in revs}

    def _change_board(self, session_id: str, ids: list[str], add: bool) -> dict:
        s = self._session(session_id)
        if s.info["board_frozen"]:
            raise ConsortiumError("board_frozen", "the Board is fixed from the Session's first Test",
                                  "open a new Session in another folder to use a different Board")
        if not isinstance(ids, list) or not ids:
            raise ConsortiumError("ids_missing", "no Reviewer IDs were given", "give a list such as ['r001', 'r002']")
        ids = [str(i).strip() for i in ids]
        dup = sorted({i for i in ids if ids.count(i) > 1})
        if dup:
            raise ConsortiumError("reviewer_duplicate", f"listed more than once: {', '.join(dup[:10])}",
                                  "list each Reviewer once")
        unknown = [i for i in ids if self.pool.reviewer(i) is None]
        if unknown:
            raise ConsortiumError("reviewer_unknown", f"not in the Pool: {', '.join(unknown[:10])}",
                                  "use IDs from get_reviewer_list (r001 to r512)")
        board: list[str] = s.info["board"]
        if add:
            already = [i for i in ids if i in board]
            if already:
                raise ConsortiumError("reviewer_duplicate", f"already on the Board: {', '.join(already[:10])}",
                                      "add only Reviewers that are not on the Board")
            board.extend(ids)
        else:
            missing = [i for i in ids if i not in board]
            if missing:
                raise ConsortiumError("reviewer_not_on_board", f"not on the Board: {', '.join(missing[:10])}",
                                      "remove only Reviewers that are on the Board")
            s.info["board"] = [i for i in board if i not in ids]
        s.save()
        revs, _ = self._board(s)
        cal = self.calibration_status()
        failing = sorted({f"{r.model_id}:{c}" for r in revs for c, v in cal.get(r.model_id, {}).items() if v == "fail"})
        return {"session_id": s.id, "board": s.info["board"], "balance": boards.balance(revs),
                "models_failing_a_cue": failing}

    def add_reviewers(self, session_id: str, reviewer_ids: list[str]) -> dict:
        return self._change_board(session_id, reviewer_ids, True)

    def remove_reviewers(self, session_id: str, reviewer_ids: list[str]) -> dict:
        return self._change_board(session_id, reviewer_ids, False)

    def close_session(self, session_id: str) -> dict:
        s = self._session(session_id)
        if s.running():
            raise ConsortiumError("test_running", "a Test is still running in this Session",
                                  "wait for it to finish (test_status), then close")
        out = self.list_tests(session_id)
        s.lock.release()
        self.home.index_session(s.info, s.folder, False)
        del self.sessions[session_id]
        return {"closed": True, **out}

    # ===================================================================== Tests
    def _check_test(self, s: Session, name: str, question: str, clips: list[str], answers: list[str] | None,
                    repeats: int | None, cues: list[str] | None, correct_answer: str | None,
                    could_not_tell: bool = True) -> dict:
        """Everything that can be refused before a file is touched."""
        notes = []
        if not isinstance(name, str) or not name.strip():
            raise ConsortiumError("name_missing", "the Test has no name", "give a short name")
        if not isinstance(question, str) or not question.strip():
            raise ConsortiumError("question_missing", "the Test has no question", "give the question to ask")
        if not isinstance(clips, list) or len(clips) not in (1, 2):
            raise ConsortiumError("clips_count", "a Test takes one or two Clips", "give one or two file paths")
        if not s.info["board"]:
            raise ConsortiumError("board_empty", "the Board has no Reviewers",
                                  "call add_reviewers first (get_reviewer_list shows who there is)")
        kind = "single" if len(clips) == 1 else "pair"
        if kind == "pair":
            if answers:
                notes.append("answers are ignored for two Clips: the answer is one of the two Clips (A or B)")
            answers = ["A", "B"]
        else:
            answers = ["Yes", "No"] if answers is None else answers
            if (not isinstance(answers, list) or len(answers) != 2
                    or any(not isinstance(a, str) or not a.strip() for a in answers)
                    or answers[0].strip().lower() == answers[1].strip().lower()):
                raise ConsortiumError("answers_not_two", "a question needs exactly two different answers",
                                      "give two answer labels, such as ['Yes', 'No']")
            answers = [a.strip() for a in answers]
            if could_not_tell and any(a.lower() == COULD_NOT_TELL.lower() for a in answers):
                raise ConsortiumError("answers_not_two", f'"{COULD_NOT_TELL}" is already offered as a third answer',
                                      "give two other answers, or set could_not_tell to false")
        if repeats is None:
            repeats = DEFAULT_REPEATS[s.info["purpose"]]
        if not isinstance(repeats, int) or isinstance(repeats, bool) or not 1 <= repeats <= MAX_REPEATS:
            raise ConsortiumError("repeats_invalid", f"repeats must be a whole number from 1 to {MAX_REPEATS}",
                                  "give repeats between 1 and 5, or leave it out")
        cues = [str(c).strip().lower() for c in (cues or []) if str(c).strip()]
        if correct_answer is not None:
            match = [a for a in answers if a.lower() == str(correct_answer).strip().lower()]
            if not match:
                raise ConsortiumError("correct_answer_invalid", "the correct answer is not one of the answers",
                                      f"use one of: {', '.join(answers)}")
            correct_answer = match[0]
            if not cues:
                raise ConsortiumError("cue_missing", "a Test with a correct answer must name the cue it checks",
                                      "give cues, such as ['blink']")
        return {"kind": kind, "answers": answers, "repeats": repeats, "cues": cues, "could_not_tell": bool(could_not_tell),
                "correct_answer": correct_answer, "notes": notes}

    def _sources(self, clips: list[str]) -> list[Path]:
        out = []
        for c in clips:
            p = Path(str(c)).expanduser()
            if not p.is_file():
                raise ConsortiumError("clip_missing", f"Clip file {len(out) + 1} was not found",
                                      "give the full path of an existing video file")
            out.append(p)
        return out

    def _check_limits(self, mods: list[ModelDef], used: set[str], seconds: list[float], total_bytes: int | None) -> None:
        for m in mods:
            if m.id not in used:
                continue
            if max(seconds) > m.max_clip_seconds:
                raise ConsortiumError("clip_too_long", f"a Clip is {max(seconds):.0f} s; Model {m.id} takes at most {m.max_clip_seconds:.0f} s",
                                      "send shorter Clips")
            if total_bytes is not None and total_bytes > m.max_inline_bytes:
                raise ConsortiumError("clips_too_large", f"the Clips are too large for Model {m.id} after re-encoding",
                                      "send shorter Clips")

    def estimate_test(self, session_id: str, name: str, question: str, clips: list[str],
                      answers: list[str] | None = None, repeats: int | None = None,
                      cues: list[str] | None = None, correct_answer: str | None = None,
                      could_not_tell: bool = True) -> dict:
        """Counts and cost. Sends nothing and stores nothing."""
        s = self._session(session_id)
        chk = self._check_test(s, name, question, clips, answers, repeats, cues, correct_answer, could_not_tell)
        ffmpeg.check()
        seconds = [ffmpeg.probe(p)["seconds"] for p in self._sources(clips)]
        revs, mods = self._board(s)
        self._check_limits(mods, {r.model_id for r in revs}, seconds, None)
        ids = ["c1", "c2"][:len(clips)]
        secs = dict(zip(ids, seconds, strict=True))
        plan = T.plan([(r.id, r.model_id) for r in revs], ids, chk["repeats"])
        card = self._cards(s, revs)
        mod = {m.id: m for m in mods}
        once = sum(costs.estimate(render(card[t["reviewer"]], question, chk["answers"], t["clips"], chk["could_not_tell"]),
                                  mod[t["model_id"]], secs) for t in plan)
        waves = -(-len(plan) // max(1, self.engine.concurrency * max(1, len({r.model_id for r in revs}))))
        return {"trials": len(plan), "reviewers": len(revs), "repeats": chk["repeats"], "kind": chk["kind"],
                "expected_cost_usd": costs.usd(once), "worst_case_cost_usd": costs.usd(once * costs.MAX_ATTEMPTS),
                "expected_seconds": round(waves * (20 if self.live else 1)),
                "models_mode": "live" if self.live else "fake (no cost)",
                "note": "an estimate from Clip length and listed prices; the result reports what was charged",
                "notes": chk["notes"]}

    async def start_test(self, session_id: str, name: str, question: str, clips: list[str],
                         description: str = "", answers: list[str] | None = None, repeats: int | None = None,
                         cues: list[str] | None = None, correct_answer: str | None = None,
                         cue_present: bool | None = None, could_not_tell: bool = True) -> dict:
        s = self._session(session_id)
        running = s.running()
        if running:
            raise ConsortiumError("test_running", f"Test {running.meta.test_id} is still running in this Session",
                                  "wait for it to finish (test_status); a Session runs one Test at a time")
        chk = self._check_test(s, name, question, clips, answers, repeats, cues, correct_answer, could_not_tell)
        sources = self._sources(clips)
        ffmpeg.check()
        loop = asyncio.get_running_loop()
        for p in sources:  # refuse a bad file before anything is written
            await loop.run_in_executor(None, ffmpeg.probe, p)
        shas = [await loop.run_in_executor(None, _file_sha, p) for p in sources]
        if len(shas) == 2 and shas[0] == shas[1]:
            raise ConsortiumError("clips_identical", "the two Clips are the same file", "send two different Clips")
        is_cal = chk["correct_answer"] is not None
        if s.info["purpose"] == "study" and not is_cal:
            for i, sha in enumerate(shas):
                if self.home.is_calibration_clip(sha):
                    raise ConsortiumError("calibration_clip_in_study", f"Clip {i + 1} was used in a Calibration test",
                                          "a study Test may not reuse calibration Clips; send other Clips")
        revs, mods = self._board(s)
        used = {r.model_id for r in revs}
        if self.live:
            gone = await self._not_served([m for m in mods if m.id in used])
            if gone:
                raise ConsortiumError("model_not_served", f"no longer served: {', '.join(gone)}",
                                      "publish a new Pool version without it (build_pool) and open a new Session")
        # ---- Clips: re-encode, strip, store under an ID from the Session secret (AD-12)
        index_path = s.folder / "clips" / "index.json"
        index = files.read_json(index_path) if index_path.exists() else {}
        clip_ids = []
        for sha, src in zip(shas, sources, strict=True):
            cid = "c_" + _b32(hmac.new(bytes.fromhex(s.info["clip_salt"]), sha.encode(), hashlib.sha256).digest())
            if cid not in index:
                info = await loop.run_in_executor(None, ffmpeg.canonicalize, src, s.folder / "clips" / f"{cid}.mp4")
                index[cid] = {**info, "source_sha256": sha, "sha256": _file_sha(s.folder / "clips" / f"{cid}.mp4")}
            clip_ids.append(cid)
        files.write_json(index_path, index)
        seconds = [index[c]["seconds"] for c in clip_ids]
        self._check_limits(mods, used, seconds, sum(index[c]["bytes"] for c in clip_ids))
        # ---- freeze the Board at the first Test (AD-10)
        if not s.info["board_frozen"]:
            files.write_text(s.folder / "board" / "reviewers.jsonl",
                             "".join(r.model_dump_json() + "\n" for r in revs))
            files.write_json(s.folder / "board" / "models.json", [m.model_dump() for m in mods])
            files.write_text(s.folder / "board" / "reviewer-list.txt", boards.reviewer_list(self.pool, self.calibration_status()))
            self._copy_display(s, [r.id for r in revs])
            s.info["board_frozen"] = True
            s.save()
        if is_cal:
            for sha in shas:
                self.home.register_calibration_clip(sha, ",".join(chk["cues"]), files.now())
        # ---- the Test
        n = len(records.test_dirs(s.folder)) + 1
        test_id = f"{n:03d}-{_slug(name)}"
        if cue_present is None and is_cal and chk["kind"] == "single":
            cue_present = chk["correct_answer"] == chk["answers"][0]
        meta = TestMeta(test_id=test_id, name=name.strip(), description=(description or "").strip(),
                        purpose=s.info["purpose"], kind=chk["kind"], question=question.strip(),
                        answers=chk["answers"], clips=clip_ids, clip_sha256=[index[c]["sha256"] for c in clip_ids],
                        clip_seconds=seconds, repeats=chk["repeats"], could_not_tell=chk["could_not_tell"], cues=chk["cues"],
                        correct_answer=chk["correct_answer"], cue_present=cue_present, created=files.now())
        folder = s.folder / "tests" / test_id
        files.write_json(folder / "test.json", meta.model_dump())
        run = TestRun(folder, meta, T.TestState())
        plan = T.plan([(r.id, r.model_id) for r in revs], clip_ids, meta.repeats)
        cal_now = self.calibration_status(mods)
        cal = {m: {c: v.get(c, "unchecked") for c in meta.cues} for m, v in cal_now.items() if m in used}
        run.event({"e": "test_started", "test": test_id, "trials": plan,
                   "dispatch_order": T.dispatch_order(plan, s.info["seed"], test_id),
                   "calibration": cal, "mode": "live" if self.live else "fake"})
        s.tests[test_id] = run
        run.task = asyncio.create_task(self._run_test(s, run))
        providers = sorted({f"openrouter -> {m.upstream or 'any upstream'}" if self._adapter_provider(m) == "openrouter"
                            else "none (Fake model, nothing leaves this machine)" for m in mods if m.id in used})
        return {"test_id": test_id, "state": "running", "trials": len(plan), "record_path": str(folder),
                "clips": clip_ids, "clips_sent_to": providers, "calibration_for_cues": cal,
                "notes": chk["notes"] + (["no Reviewer is refused for calibration; each row carries its status"]
                                         if meta.cues else [])}

    def _copy_display(self, s: Session, ids: list[str]) -> None:
        """Names and portraits of the Board, copied so a replay shows them with no server.
        Shown to people only: no request and no Dataset file reads them."""
        names = self.home.display_names()
        files.write_json(s.folder / "display" / "names.json", {i: names[i] for i in ids if i in names})
        for i in ids:
            src = self.home.portrait(i)
            if src:
                target = s.folder / "display" / "portraits" / f"{i}{src.suffix}"
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, target)

    async def _not_served(self, mods: list[ModelDef]) -> list[str]:
        adapter = self.engine.adapters.get("openrouter")
        check = getattr(adapter, "missing_models", None)
        if check is None:
            return []
        try:
            return await check([m.model for m in mods if m.provider == "openrouter"])
        except Exception:  # the check is a courtesy; a failed check must not block a Test
            log.warning("could not check which Models are served")
            return []

    async def _run_test(self, s: Session, run: TestRun) -> None:
        try:
            revs, mods = self._board(s)
            index = files.read_json(s.folder / "clips" / "index.json")
            meta = run.meta
            await self.engine.run(Run(
                test_id=meta.test_id, session_seed=s.info["seed"], question=meta.question,
                answers=PAIR_ANSWERS if meta.kind == "pair" else meta.answers,
                cards=self._cards(s, revs),
                models={m.id: m.model_copy(update={"provider": self._adapter_provider(m)}) for m in mods},
                clip_paths={c: s.folder / "clips" / f"{c}.mp4" for c in meta.clips},
                clip_sha={c: index[c]["sha256"] for c in meta.clips},
                clip_seconds={c: index[c]["seconds"] for c in meta.clips}, state=run.state, writer=run,
                could_not_tell=meta.could_not_tell))
            run.event({"e": "test_finished"})
            self._finish(s, run)
        except Exception:
            log.exception("Test %s stopped on an error; it will resume when the server restarts", run.meta.test_id)

    def _finish(self, s: Session, run: TestRun) -> None:
        records.write_test(s.folder, s.public(), run.folder)
        records.write_dataset(s.folder, s.public())
        meta = run.meta
        if meta.is_calibration and meta.cue_present is not None:
            revs, mods = self._board(s)
            rows = tally.trial_rows(s.public(), meta, [r.model_dump() for r in revs], [m.model_dump() for m in mods], run.state)
            sigs = {m.id: self._signature(m) for m in mods}
            ts = files.now()
            self.home.save_calibration([
                (ts, sig, v["model"], cue, int(meta.cue_present), v["right"], v["total"], s.id, meta.test_id)
                for sig, v in calibration.score(rows, sigs).items() for cue in meta.cues])

    def _test(self, session_id: str, test_id: str) -> tuple[Session, TestRun]:
        s = self._session(session_id)
        run = s.tests.get(test_id)
        if run is None:
            raise ConsortiumError("test_unknown", f"no Test '{test_id}' in this Session", "use an ID from list_tests")
        return s, run

    def test_status(self, session_id: str, test_id: str) -> dict:
        s, run = self._test(session_id, test_id)
        st = run.state
        revs, _ = self._board(s)
        seats = [st.seat(r.id) for r in revs]
        by: dict[str, int] = {}
        for seat in seats:
            by[seat["state"]] = by.get(seat["state"], 0) + 1
        return {"test_id": test_id, "state": "finished" if st.finished else "running",
                "trials": st.counts(), "cost_usd_so_far": costs.usd(st.cost()), "reviewers_by_state": by,
                "reviewers": [{k: v for k, v in seat.items() if v not in ("", 0) or k in ("done", "total")} for seat in seats]}

    def test_result(self, session_id: str, test_id: str) -> dict:
        s, run = self._test(session_id, test_id)
        revs, mods = self._board(s)
        res = tally.result(s.public(), run.meta, [r.model_dump() for r in revs], [m.model_dump() for m in mods],
                           run.state, str(run.folder))
        if not run.state.finished:
            res["note_running"] = "the Test is still running: this is a partial result"
        return res

    def list_tests(self, session_id: str) -> dict:
        s = self._session(session_id)
        tests, total = [], 0.0
        for tid, run in sorted(s.tests.items()):
            c = run.state.cost()
            total += c
            tests.append({"test_id": tid, "name": run.meta.name, "state": "finished" if run.state.finished else "running",
                          "cost_usd": costs.usd(c), "record_path": str(run.folder)})
        return {"session_id": s.id, "output_folder": str(s.folder), "tests": tests, "session_cost_usd": costs.usd(total)}

    # ==================================================================== Resume
    async def resume_unfinished(self) -> list[str]:
        """At start-up: reopen indexed Sessions and finish any Test that was interrupted (AD-14)."""
        resumed = []
        for row in self.home.sessions():
            folder = Path(row["folder"])
            if not row["open"] or not (folder / "session.json").exists():
                continue
            info = files.read_json(folder / "session.json")
            s = Session(folder, info)
            if not s.lock.take():
                continue
            self._load_tests(s)
            self.sessions[s.id] = s
            for run in s.tests.values():
                if run.state.finished:
                    continue
                for key, tr in run.state.trials.items():
                    if tr["in_flight"] is not None:  # sent, no response: lost, and not one of the 3 tries
                        est = 0.0
                        run.event({"e": "attempt_lost", "trial": key, "attempt": tr["in_flight"], "cost": est})
                run.event({"e": "resumed"})
                run.task = asyncio.create_task(self._run_test(s, run))
                resumed.append(f"{s.id}/{run.meta.test_id}")
        return resumed

    async def wait(self, session_id: str, test_id: str) -> None:
        """For tests and scripts: wait until a Test has finished."""
        _, run = self._test(session_id, test_id)
        if run.task:
            await run.task

    # ================================================================ Board view
    def overview(self) -> dict:
        out = []
        for s in self.sessions.values():
            tests = []
            for tid, run in sorted(s.tests.items(), reverse=True):
                seats = [run.state.seat(r) for r in run.state.by_reviewer]
                labels: dict[str, int] = {}
                for seat in seats:
                    k = seat["label"] if seat["state"] == "voted" else seat["state"]
                    labels[k] = labels.get(k, 0) + 1
                tests.append({"test_id": tid, "name": run.meta.name, "kind": run.meta.kind,
                              "question": run.meta.question, "calibration": run.meta.is_calibration,
                              "state": "finished" if run.state.finished else "running",
                              "cost_usd": costs.usd(run.state.cost()), "seats": labels})
            out.append({"session_id": s.id, "project": s.info["project"], "purpose": s.info["purpose"],
                        "folder": str(s.folder), "board_size": len(s.info["board"]), "board": list(s.info["board"]),
                        "board_frozen": s.info["board_frozen"], "tests": tests})
        return {"sessions": out, "pool_version": self.pool.version, "models_mode": "live" if self.live else "fake"}

    def view(self, session_id: str, test_id: str) -> dict:
        s, run = self._test(session_id, test_id)
        revs, mods = records.load_board(s.folder)
        events = files.read_jsonl(run.folder / "timeline.jsonl")
        names = self.home.display_names()
        display = {"names": names, "portraits": {r["id"]: f"/portraits/{r['id']}" for r in revs if self.home.portrait(r["id"])}}
        return records.view_payload(s.public(), run.meta, revs, mods, events, T.replay(events),
                                    [f"/clips/{s.id}/{c}.mp4" for c in run.meta.clips], display)

    def personas(self) -> dict:
        """Every Reviewer of the current Pool, for people to read. Names and portraits are display only."""
        from consortium.core import wording
        names = self.home.display_names()
        mod = {m.id: m for m in self.pool.models}
        return {"pool_version": self.pool.version, "child_wording_approved": wording.CHILD_WORDING_APPROVED,
                "models_mode": "live" if self.live else "fake",
                "reviewers": [{**r.model_dump(), "model": mod[r.model_id].model, "family": mod[r.model_id].family,
                               "name": names.get(r.id, ""),
                               "portrait": f"/portraits/{r.id}" if self.home.portrait(r.id) else ""}
                              for r in self.pool.reviewers]}

    def subscribe(self, session_id: str, test_id: str) -> tuple[TestRun, asyncio.Queue]:
        _, run = self._test(session_id, test_id)
        q: asyncio.Queue = asyncio.Queue()
        run.subscribers.add(q)
        return run, q

    def clip_path(self, session_id: str, name: str) -> Path | None:
        s = self.sessions.get(session_id)
        if s is None or not re.fullmatch(r"c_[a-z2-7]{8}\.mp4", name):
            return None
        p = s.folder / "clips" / name
        return p if p.exists() else None

    def shutdown(self) -> None:
        for s in self.sessions.values():
            s.lock.release()

    # ================================================================= Benchmark
    async def benchmark_models(self, output_folder: str, candidates: list[dict], tests: list[dict],
                               project: str = "", repeats: int = 2, personas: list[str] | None = None,
                               send_persona: bool = False) -> dict:
        """Run calibration Clips against candidate Models (FR-27). Each `tests` item:
        {name, clip or clips, question, correct_answer, cue, answers?}. `personas` names the Pool
        Reviewers whose Personas every candidate plays; without it, the first 8 of the balanced 64.
        A background job."""
        if not isinstance(candidates, list) or not candidates:
            raise ConsortiumError("candidates_missing", "no candidate Models were given",
                                  "give a list such as [{'model': 'qwen/qwen3.8-omni-flash'}]")
        if not isinstance(tests, list) or not tests:
            raise ConsortiumError("tests_missing", "no calibration Tests were given",
                                  "give a list of {name, clip, question, correct_answer, cue}")
        folder = Path(output_folder).expanduser().resolve()
        if folder.exists() and any(folder.iterdir()):
            raise ConsortiumError("folder_not_empty", "a benchmark needs an empty or new folder", "give a new folder")
        mods, refused = [], []
        for i, c in enumerate(candidates):
            name = str((c or {}).get("model", "")).strip() if isinstance(c, dict) else str(c).strip()
            if not name or name.startswith(pools.ALIAS_PREFIXES):
                refused.append({"candidate": name or f"#{i + 1}", "reason": "an alias or empty Model ID; use the exact ID"})
                continue
            extra = {k: c[k] for k in ("upstream", "usd_per_mtok_in", "usd_per_mtok_out", "temperature") if isinstance(c, dict) and c.get(k) is not None}
            mods.append(ModelDef(id=f"c{len(mods) + 1}", family=name.split("/")[0], provider=(c.get("provider") if isinstance(c, dict) and c.get("provider") else "openrouter"),
                                 model=name, **extra))
        if self.live and mods:
            gone = set(await self._not_served(mods))
            unsuited = set(await self._no_video(mods))
            for m in list(mods):
                if m.model in gone or m.model in unsuited:
                    refused.append({"candidate": m.model, "reason": "not served by OpenRouter" if m.model in gone
                                    else "does not accept video input"})
                    mods.remove(m)
            mods = [m.model_copy(update={"id": f"c{i + 1}"}) for i, m in enumerate(mods)]
        if not mods:
            raise ConsortiumError("candidates_refused", "every candidate was refused: " + "; ".join(f"{r['candidate']} ({r['reason']})" for r in refused),
                                  "give exact IDs of Models that accept video")
        if personas:
            by_id = {r.id: r for r in self.pool.reviewers}
            unknown = [p for p in personas if p not in by_id]
            if unknown or len(set(personas)) != len(personas) or len(personas) > 64:
                raise ConsortiumError("personas_invalid", "personas must be up to 64 different Reviewer IDs of the Pool"
                                      + (f"; unknown: {', '.join(map(str, unknown[:5]))}" if unknown else ""),
                                      "use IDs from get_reviewer_list")
            base = [by_id[p] for p in personas]
        else:
            base = [r for r in self.pool.reviewers if r.balanced_set][:BENCH_PERSONAS]
        revs = [r.model_copy(update={"id": f"{m.id}-{r.id}", "model_id": m.id})
                for m in mods for r in base]
        info = {"session_id": "s_" + _b32(secrets.token_bytes(8)), "project": project or "", "purpose": "benchmark",
                "pool_version": self.pool.version, "created": files.now(), "seed": secrets.randbelow(2**31),
                "clip_salt": secrets.token_hex(16), "board": [r.id for r in revs], "board_frozen": True, "persona_sent": bool(send_persona),
                "models_mode": "live" if self.live else "fake"}
        s = Session(folder, info)
        # validate every test before anything runs
        specs = []
        for t in tests:
            if not isinstance(t, dict):
                raise ConsortiumError("tests_invalid", "each calibration Test must be an object", "give {name, clip, question, correct_answer, cue}")
            if not t.get("cue") or t.get("correct_answer") is None:
                raise ConsortiumError("tests_invalid", "each calibration Test needs a cue and a correct answer",
                                      "give {name, clip, question, correct_answer, cue}")
            clips = t.get("clips") or [t.get("clip")]
            chk_s = Session(folder, {**info, "board": ["x"]})
            chk = self._check_test(chk_s, t.get("name", ""), t.get("question", ""), clips, t.get("answers"),
                                   repeats, [t["cue"]], t["correct_answer"], bool(t.get("could_not_tell", True)))
            self._sources(clips)
            specs.append((t, clips, chk))
        if not s.lock.take():
            raise ConsortiumError("folder_in_use", "another running server holds this folder", "use another folder")
        s.save()
        files.write_text(folder / "board" / "reviewers.jsonl", "".join(r.model_dump_json() + "\n" for r in revs))
        files.write_json(folder / "board" / "models.json", [m.model_dump() for m in mods])
        self.sessions[s.id] = s
        self.home.index_session(info, folder, True)
        s.benchmark = {"state": "running", "refused": refused, "tests": len(specs), "done": 0}
        s.benchmark["task"] = asyncio.create_task(self._run_benchmark(s, specs))
        return {"benchmark_id": s.id, "output_folder": str(folder), "state": "running",
                "candidates": [{"id": m.id, "model": m.model} for m in mods], "refused": refused,
                "tests": len(specs), "trials": sum(len(revs) * repeats * (2 if chk["kind"] == "pair" else 1) for _, _, chk in specs),
                "personas": [r.id for r in base],
                "note": f"collect with benchmark_result; each candidate is asked through the ordinary request, with the same {len(base)} Personas"}

    async def _no_video(self, mods: list[ModelDef]) -> list[str]:
        adapter = self.engine.adapters.get("openrouter")
        check = getattr(adapter, "without_video", None)
        if check is None:
            return []
        try:
            return await check([m.model for m in mods if m.provider == "openrouter"])
        except Exception:
            return []

    async def _run_benchmark(self, s: Session, specs: list) -> None:
        try:
            for t, clips, chk in specs:
                out = await self.start_test(s.id, t["name"], t["question"], clips, t.get("description", ""),
                                            t.get("answers"), chk["repeats"], chk["cues"], chk["correct_answer"],
                                            t.get("cue_present"), chk["could_not_tell"])
                await self.wait(s.id, out["test_id"])
                s.benchmark["done"] += 1
            self._write_benchmark(s)
            s.benchmark["state"] = "finished"
        except ConsortiumError as err:
            s.benchmark.update(state="stopped", error=err.as_dict())
        except Exception as err:
            log.exception("benchmark stopped")
            s.benchmark.update(state="stopped", error={"code": "internal", "message": type(err).__name__, "fix": ""})

    def _write_benchmark(self, s: Session) -> list[dict]:
        revs, mods = records.load_board(s.folder)
        rows, present, tries = [], {}, {}
        for run in s.tests.values():
            present[run.meta.test_id] = run.meta.cue_present
            for r in tally.trial_rows(s.public(), run.meta, revs, mods, run.state):
                rows.append({**r, "cues": run.meta.cues})
            for ev in files.read_jsonl(run.folder / "timeline.jsonl"):
                if ev["e"] == "attempt_ended":
                    t = tries.setdefault(run.state.trials[ev["trial"]]["model_id"], [0, 0])
                    t[0] += ev["outcome"] != "valid"
                    t[1] += 1
        table = calibration.benchmark_table(rows, present, mods, tries)
        files.write_text(s.folder / "benchmark.csv", tally.to_csv(table, calibration.BENCH_COLUMNS))
        return table

    def benchmark_result(self, benchmark_id: str) -> dict:
        s = self._session(benchmark_id)
        if s.benchmark is None:
            raise ConsortiumError("not_a_benchmark", "this Session is not a benchmark", "use an ID from benchmark_models")
        b = {k: v for k, v in s.benchmark.items() if k != "task"}
        out: dict[str, Any] = {"benchmark_id": s.id, **b, "output_folder": str(s.folder),
                               "cost_usd": self.list_tests(s.id)["session_cost_usd"]}
        if b["state"] == "finished":
            out["table"] = self._write_benchmark(s)
            out["table_path"] = str(s.folder / "benchmark.csv")
            out["note"] = ("passes = right at or above %.0f%% both with and without the cue. This table recommends "
                           "nothing: choose Models and publish them with build_pool." % (calibration.THRESHOLD * 100))
        return out


def _b32(data: bytes) -> str:
    return base64.b32encode(data).decode("ascii").lower()[:8]


def _slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40].strip("-")
    return slug or "test"


def _file_sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def env_flag(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes")


__all__ = ["App", "Session", "TestRun", "env_flag", "sha256"]
