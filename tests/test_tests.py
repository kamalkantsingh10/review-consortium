"""Running Tests: validation, retries, refusals, results, the record, resume, privacy."""
import asyncio
import csv
import io
import json
import subprocess

import pytest

from conftest import make_clip, new_app, run_test
from consortium.core import render as R
from consortium.core import trials as T
from consortium.core.errors import ConsortiumError
from consortium.outdir import files
from consortium.services import records

Q = "Which robot seems more alive?"


def opened(app, tmp_path, ids=("r001", "r002", "r003", "r004"), purpose="study", name="out"):
    sid = app.open_session(str(tmp_path / name), "olaf", purpose)["session_id"]
    app.add_reviewers(sid, list(ids))
    return sid


async def code(coro) -> str:
    with pytest.raises(ConsortiumError) as e:
        await coro
    assert e.value.fix
    return e.value.code


# ------------------------------------------------------------------ validation
async def test_start_test_refusals_leave_nothing_behind(app, tmp_path, clips):
    sid = app.open_session(str(tmp_path / "out"))["session_id"]
    a, b = str(clips["a"]), str(clips["b"])
    assert await code(app.start_test(sid, "t", Q, [a])) == "board_empty"
    app.add_reviewers(sid, ["r001"])
    assert await code(app.start_test(sid, "", Q, [a])) == "name_missing"
    assert await code(app.start_test(sid, "t", "  ", [a])) == "question_missing"
    assert await code(app.start_test(sid, "t", Q, [])) == "clips_count"
    assert await code(app.start_test(sid, "t", Q, [a, b, a])) == "clips_count"
    assert await code(app.start_test(sid, "t", Q, [str(tmp_path / "nope.mp4")])) == "clip_missing"
    assert await code(app.start_test(sid, "t", Q, [a, a])) == "clips_identical"
    assert await code(app.start_test(sid, "t", Q, [a], answers=["Yes"])) == "answers_not_two"
    assert await code(app.start_test(sid, "t", Q, [a], answers=["Yes", "No", "Maybe"])) == "answers_not_two"
    assert await code(app.start_test(sid, "t", Q, [a], answers=["yes", "Yes"])) == "answers_not_two"
    assert await code(app.start_test(sid, "t", Q, [a], repeats=0)) == "repeats_invalid"
    assert await code(app.start_test(sid, "t", Q, [a], repeats=6)) == "repeats_invalid"
    assert await code(app.start_test(sid, "t", Q, [a], correct_answer="Maybe", cues=["blink"])) == "correct_answer_invalid"
    assert await code(app.start_test(sid, "t", Q, [a], correct_answer="Yes")) == "cue_missing"
    assert await code(app.start_test("s_none", "t", Q, [a])) == "session_unknown"
    assert not (tmp_path / "out" / "tests").exists() and not (tmp_path / "out" / "clips").exists()
    assert not files.read_json(tmp_path / "out" / "session.json")["board_frozen"]


async def test_a_file_that_is_not_a_video_is_refused(app, tmp_path):
    sid = opened(app, tmp_path)
    bad = tmp_path / "notes.mp4"
    bad.write_text("this is not a video")
    assert await code(app.start_test(sid, "t", Q, [str(bad)])) == "clip_not_video"
    assert app.list_tests(sid)["tests"] == []


async def test_a_clip_longer_than_a_model_takes_is_refused(home, tmp_path):
    app = new_app(home)
    long = make_clip(tmp_path / "long.mp4", seconds=4)
    app.build_pool(models=[{"id": "m1", "family": "f", "provider": "fake", "model": "fake/short", "max_clip_seconds": 3}])
    sid = opened(app, tmp_path)
    assert await code(app.start_test(sid, "t", Q, [str(long)])) == "clip_too_long"
    with pytest.raises(ConsortiumError) as e:
        app.estimate_test(sid, "t", Q, [str(long)])
    assert e.value.code == "clip_too_long"


async def test_one_test_at_a_time_per_session_but_sessions_run_side_by_side(home, tmp_path, clips):
    from consortium.models.fake import FakeModel
    from consortium.services.app import App
    app = App(home, {"fake": FakeModel(delay=(0.2, 0.3))}, live=False, backoff_base=0)
    s1, s2 = opened(app, tmp_path, name="one"), opened(app, tmp_path, name="two")
    t1 = await app.start_test(s1, "t", Q, [str(clips["a"])])
    assert await code(app.start_test(s1, "t2", Q, [str(clips["a"])])) == "test_running"
    with pytest.raises(ConsortiumError) as e:
        app.close_session(s1)
    assert e.value.code == "test_running"
    st = app.test_status(s1, t1["test_id"])
    assert st["state"] == "running" and sum(st["reviewers_by_state"].values()) == 4
    assert app.test_result(s1, t1["test_id"])["state"] == "running"
    t2 = await app.start_test(s2, "t", Q, [str(clips["a"])])
    await asyncio.gather(app.wait(s1, t1["test_id"]), app.wait(s2, t2["test_id"]))
    assert app.test_status(s1, t1["test_id"])["state"] == "finished"


# ------------------------------------------------------------------- the plan
def test_plan_orders_and_keys():
    p = T.plan([("r001", "m1")], ["c_a", "c_b"], 2)
    assert [t["key"] for t in p] == ["r001/ab/1", "r001/ba/1", "r001/ab/2", "r001/ba/2"]
    assert p[0]["clips"] == ["c_a", "c_b"] and p[1]["clips"] == ["c_b", "c_a"]
    assert [t["key"] for t in T.plan([("r001", "m1")], ["c_a"], 1)] == ["r001/a/1"]
    assert T.choice_of("ba", "Clip 1") == ("B", 1) and T.choice_of("ab", "Clip 2") == ("B", 2)
    assert T.choice_of("ab", "Clip 1") == ("A", 1) and T.choice_of("a", "Yes") == ("Yes", None)
    assert T.dispatch_order(p, 5, "t") == T.dispatch_order(p, 5, "t") != T.dispatch_order(p, 6, "t")


async def test_pair_counts_votes_by_clip_not_position(home, tmp_path, clips):
    app = new_app(home, script=lambda req, m, seed, n: json.dumps({"description": "d", "vote": "Clip 1", "comment": "c"}))
    sid = opened(app, tmp_path)
    out = await run_test(app, sid, name="t", question=Q, clips=[str(clips["a"]), str(clips["b"])])
    r = app.test_result(sid, out["test_id"])
    assert r["trials"] == 16 and r["tally"] == {"A": 8, "B": 8, "Could not tell": 0, "no_answer": 0}
    assert r["position"] == {"chose_first_shown": 16, "chose_second_shown": 0}
    assert r["stability"]["position_followed_share"] == 1.0
    assert {x["label"] for x in r["reviewers"]} == {"split"}


# ------------------------------------------------------- retries and refusals
def scripted(plan: dict):
    """plan: reviewer card marker -> list of behaviours per attempt."""
    seen: dict[str, int] = {}

    def script(req, model, seed, n):
        key = req.system[:60]
        seen[key] = seen.get(key, 0) + 1
        seq = plan.get("*", ["ok"])
        return seq[min(seen[key], len(seq)) - 1]
    return script


@pytest.mark.parametrize("seq,state,attempts", [
    (["ok"], "valid", 1), (["bad", "ok"], "valid", 2), (["error", "refuse", "ok"], "valid", 3),
    (["bad", "bad", "bad", "ok"], "invalid", 3), (["refuse", "refuse", "refuse"], "refused", 3),
    (["error", "error", "error"], "failed", 3), (["fatal", "fatal", "fatal"], "failed", 3),
    (["bad", "error", "refuse"], "refused", 3),
])
async def test_three_tries_then_recorded_as_it_ended(home, tmp_path, clips, seq, state, attempts):
    app = new_app(home, script=scripted({"*": seq}))
    sid = opened(app, tmp_path, ids=["r001"], purpose="poll")
    out = await run_test(app, sid, name="t", question="Did it blink?", clips=[str(clips["a"])])
    rows = list(csv.DictReader(io.StringIO((tmp_path / "out" / "tests" / out["test_id"] / "trials.csv").read_text())))
    assert len(rows) == 1 and rows[0]["status"] == state and int(rows[0]["attempts"]) == attempts
    assert len(files.read_jsonl(tmp_path / "out" / "tests" / out["test_id"] / "requests.jsonl")) == attempts
    assert len(files.read_jsonl(tmp_path / "out" / "tests" / out["test_id"] / "responses.jsonl")) == attempts
    r = app.test_result(sid, out["test_id"])
    assert r["tally"]["no_answer"] == (0 if state == "valid" else 1)
    assert r["retried_trials"] == (1 if attempts > 1 else 0)
    seat = app.test_status(sid, out["test_id"])["reviewers"][0]
    assert seat["state"] == ("voted" if state == "valid" else "no_answer")


async def test_no_answer_is_never_replaced_and_failures_are_counted(home, tmp_path, clips):
    def script(req, model, seed, n):
        return "refuse" if "uneasy" in req.system.lower() or "nervous" in req.system.lower() else "ok"
    app = new_app(home, script=script)
    sid = opened(app, tmp_path)
    out = await run_test(app, sid, name="t", question="Did it blink?", clips=[str(clips["a"])])
    r = app.test_result(sid, out["test_id"])
    f = r["failures"]["by_attribute"]
    assert r["trials"] == 8 and r["tally"]["no_answer"] == f["nars=high"]["refused"]
    assert f["nars=low"]["refused"] == 0


async def test_every_bad_reply_shape_is_invalid_not_a_crash(home, tmp_path, clips):
    bad = ["", "null", "[]", "{}", '{"vote": "Yes"}', '{"description": "d", "vote": "Maybe", "comment": "c"}',
           '{"description": "", "vote": "Yes", "comment": "c"}', '{"description": "d", "vote": ["Yes"], "comment": "c"}',
           "Yes", "\x00\x01", "{" * 500, '{"description": "d", "vote": "Yes", "comment": 5}']
    for i, reply in enumerate(bad):
        app = new_app(home, script=lambda *a, reply=reply: reply)
        sid = opened(app, tmp_path, ids=["r001"], name=f"o{i}", purpose="poll")
        out = await run_test(app, sid, name="t", question="Did it blink?", clips=[str(clips["a"])])
        assert app.test_result(sid, out["test_id"])["tally"]["no_answer"] == 1, reply


async def test_tolerated_reply_shapes_are_valid(home, tmp_path, clips):
    good = ['```json\n{"description": "d", "vote": "Yes", "comment": "c"}\n```',
            'Here you go: {"description": "d", "vote": "yes", "comment": "c"} hope it helps',
            '{"description": "d \\"quoted\\" ü 🙂", "vote": " Yes ", "comment": "c", "extra": 1}']
    for i, reply in enumerate(good):
        app = new_app(home, script=lambda *a, reply=reply: reply)
        sid = opened(app, tmp_path, ids=["r001"], name=f"o{i}", purpose="poll")
        out = await run_test(app, sid, name="t", question="Did it blink?", clips=[str(clips["a"])])
        assert app.test_result(sid, out["test_id"])["tally"] == {"Yes": 1, "No": 0, "Could not tell": 0, "no_answer": 0}, reply


# ------------------------------------------------------------------ the record
async def finished(app, tmp_path, clips, **kw):
    sid = opened(app, tmp_path, **kw)
    out = await run_test(app, sid, name="Blink HIGH vs none", description="hypothesis: SECRET-DESCRIPTION wins",
                         question=Q, clips=[str(clips["a"]), str(clips["b"])])
    return sid, out, tmp_path / kw.get("name", "out")


async def test_record_files_and_dataset(app, tmp_path, clips):
    sid, out, folder = await finished(app, tmp_path, clips)
    td = folder / "tests" / out["test_id"]
    for f in ("test.json", "requests.jsonl", "responses.jsonl", "timeline.jsonl", "trials.csv", "votes.txt", "summary.md", "replay.html"):
        assert (td / f).stat().st_size > 0, f
    rows = list(csv.DictReader(io.StringIO((folder / "dataset" / "votes.csv").read_text())))
    assert len(rows) == 16 and all(r["description"] and r["comment"] and r["choice"] in "AB" for r in rows)
    assert {r["reviewer"] for r in rows} == {"r001", "r002", "r003", "r004"}
    assert rows[0]["pool_version"] == app.pool.version and rows[0]["session_id"] == sid
    man = files.read_json(folder / "manifest.json")
    assert man["pool_version"] == app.pool.version and man["tests"][0]["test_id"] == out["test_id"]
    assert len(list(csv.DictReader(io.StringIO((folder / "dataset" / "reviewers.csv").read_text())))) == 4
    assert "Codebook" in (folder / "dataset" / "codebook.md").read_text()
    # the result an agent gets carries every reviewer's description, vote and comment
    r = app.test_result(sid, out["test_id"])
    assert len(r["reviewers"]) == 4 and all(len(x["votes"]) == 4 and x["votes"][0]["comment"] for x in r["reviewers"])
    assert r["record_path"] == str(td) and "note" not in r


async def test_derived_files_rebuild_byte_for_byte_from_the_logs(app, tmp_path, clips):
    sid, out, folder = await finished(app, tmp_path, clips)
    await run_test(app, sid, name="check", question="Did it blink?", clips=[str(clips["a"])], correct_answer="Yes", cues=["blink"])
    derived = [p for p in folder.rglob("*") if p.is_file() and (p.name in records.DERIVED or p.parent.name == "dataset" or p.name == "manifest.json")]
    assert len(derived) >= 13
    before = {p: p.read_bytes() for p in derived}
    for p in derived:
        p.unlink()
    records.rebuild(folder)
    assert {p: p.read_bytes() for p in derived} == before


async def test_clips_are_reencoded_stripped_and_named_by_a_secret_id(app, tmp_path, clips):
    sid, out, folder = await finished(app, tmp_path, clips)
    names = sorted(p.name for p in (folder / "clips").glob("*.mp4"))
    assert len(names) == 2 and all(n.startswith("c_") and len(n) == 14 for n in names)
    for n in names:
        tags = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags", "-of", "json", str(folder / "clips" / n)],
                              capture_output=True, text=True).stdout
        assert "SECRET" not in tags and "lab clip" not in tags
    blob = b"".join(p.read_bytes() for p in folder.rglob("*") if p.is_file() and p.suffix != ".mp4")
    for leak in (b"blink_HIGH_condition", b"no-blink condition", str(clips["dir"]).encode()):
        assert leak not in blob, leak
    # the same Clip gets the same ID in this Session, another ID in another Session
    out2 = await run_test(app, sid, name="again", question=Q, clips=[str(clips["b"]), str(clips["a"])])
    assert sorted(out2["clips"]) == sorted(out["clips"]) and out2["clips"] == out["clips"][::-1]
    assert len(list((folder / "clips").glob("*.mp4"))) == 2
    sid_b = opened(app, tmp_path, name="other")
    out3 = await run_test(app, sid_b, name="t", question=Q, clips=[str(clips["a"]), str(clips["b"])])
    assert not set(out3["clips"]) & set(out["clips"])


async def test_a_clip_without_sound_still_works(app, tmp_path, clips):
    sid = opened(app, tmp_path)
    out = await run_test(app, sid, name="silent", question="Did it move?", clips=[str(clips["c"])])
    assert app.test_result(sid, out["test_id"])["tally"]["no_answer"] == 0


# ------------------------------------------------------------- privacy (AD-8)
async def test_no_request_carries_what_reviewers_must_not_see(app, home, tmp_path, clips):
    (home.root / "display").mkdir(parents=True, exist_ok=True)
    (home.root / "display" / "names.json").write_text('{"r001": "Amara Okafor"}')
    sid, out, folder = await finished(app, tmp_path, clips)
    # what is sent is the system text and the parts; the rest of a log line is bookkeeping
    reqs = json.dumps([[r["system"], r["parts"]] for r in files.read_jsonl(folder / "tests" / out["test_id"] / "requests.jsonl")])
    for secret in ("Blink HIGH vs none", "SECRET-DESCRIPTION", "hypothesis", "olaf", sid, "Amara", "r001",
                   out["test_id"], "calibrat", "blink_HIGH"):
        assert secret not in reqs, secret
    assert "Amara" not in "".join(p.read_text() for p in (folder / "dataset").iterdir())
    view = app.view(sid, out["test_id"])
    assert view["board"][0]["name"] == "Amara Okafor", "names are shown to people only"
    replay = (folder / "tests" / out["test_id"] / "replay.html").read_text()
    assert "Amara Okafor" in replay and "../../display/portraits/r001.webp" in replay
    assert (folder / "display" / "portraits" / "r002.webp").stat().st_size > 1000
    assert view["board"][1]["name"] and view["board"][1]["portrait"] == "/portraits/r002"
    assert view["board"][0]["portrait"] == view["board"][0]["portrait"] and view["board"][2]["name"] != view["board"][0]["name"]


async def test_a_check_and_an_ordinary_test_send_byte_identical_requests(home, tmp_path, clips):
    bodies = []
    for i, extra in enumerate([{}, {"correct_answer": "Yes", "cues": ["blink"], "description": "CALIBRATION of blink"}]):
        app = new_app(home)
        sid = opened(app, tmp_path, name=f"o{i}", purpose="poll")
        out = await run_test(app, sid, name=f"name {i}", question="Did the robot blink?", clips=[str(clips["a"])], **extra)
        reqs = files.read_jsonl(tmp_path / f"o{i}" / "tests" / out["test_id"] / "requests.jsonl")
        clip = out["clips"][0]
        bodies.append(sorted(json.dumps({"system": r["system"], "parts": r["parts"], "settings": r["settings"],
                                         "model": r["model"]}, sort_keys=True).replace(clip, "CLIP") for r in reqs))
    assert bodies[0] == bodies[1]
    r = R.render("card", "q?", ["Yes", "No"], ["c_x"])
    assert "card" in r.system and [p.type for p in r.parts] == ["clip", "text"]


async def test_checks_score_right_and_wrong_and_feed_calibration(home, tmp_path, clips):
    app = new_app(home, script=lambda req, m, seed, n: json.dumps({"description": "d", "vote": "Yes", "comment": "c"}))
    sid = opened(app, tmp_path, purpose="poll")
    a = await run_test(app, sid, name="with", question="Did it blink?", clips=[str(clips["a"])], correct_answer="Yes", cues=["Blink"])
    def cal():
        return {m["id"]: m["calibration"] for m in app.describe_pool()["models"]}
    assert cal() == {"m1": {"blink": "incomplete"}, "m2": {"blink": "incomplete"}, "m3": {}, "m4": {"blink": "incomplete"}}
    b = await run_test(app, sid, name="without", question="Did it blink?", clips=[str(clips["b"])], correct_answer="No", cues=["blink"])
    ra, rb = app.test_result(sid, a["test_id"]), app.test_result(sid, b["test_id"])
    assert (ra["right"], ra["wrong"], rb["right"], rb["wrong"]) == (4, 0, 0, 4)
    assert cal()["m4"] == {"blink": "fail"}, "always-yes must not pass"
    # a later ordinary Test naming the cue is not refused: each row carries the status instead
    c = await run_test(app, sid, name="real", question="Did it blink?", clips=[str(clips["c"])], cues=["blink"])
    rc = app.test_result(sid, c["test_id"])
    assert rc["calibration_by_model"]["m4"] == {"blink": "fail"} and "right" not in rc
    row = list(csv.DictReader(io.StringIO((tmp_path / "out" / "dataset" / "votes.csv").read_text())))[-1]
    assert "blink=fail" in row["calibration"]


async def test_study_refuses_a_calibration_clip_as_an_ordinary_stimulus(app, tmp_path, clips):
    sid = opened(app, tmp_path, purpose="study")
    await run_test(app, sid, name="check", question="Did it blink?", clips=[str(clips["a"])], correct_answer="Yes", cues=["blink"])
    assert await code(app.start_test(sid, "real", Q, [str(clips["a"]), str(clips["b"])])) == "calibration_clip_in_study"
    poll = opened(app, tmp_path, purpose="poll", name="poll")
    out = await run_test(app, poll, name="real", question=Q, clips=[str(clips["a"]), str(clips["b"])])
    assert POLL in app.test_result(poll, out["test_id"])["note"]
    assert POLL in (tmp_path / "poll" / "tests" / out["test_id"] / "summary.md").read_text()


POLL = "not research evidence"


# ----------------------------------------------------------------- cost
async def test_cost_is_reported_with_no_limit(home, tmp_path, clips):
    from consortium.models.base import AskResult

    class Paid:
        async def ask(self, request, model, clips, seed):
            return AskResult(text=json.dumps({"description": "d", "vote": request.answers[0], "comment": "c"}),
                             cost=0.25, served_by="x", usage={}, raw={})
    from consortium.services.app import App
    app = App(home, {"fake": Paid()}, live=False, backoff_base=0)
    sid = opened(app, tmp_path)
    out = await run_test(app, sid, name="t", question="Did it blink?", clips=[str(clips["a"])])
    r = app.test_result(sid, out["test_id"])
    assert r["cost_usd"] == "2.000000" and r["cost_usd_by_model"] and r["cost_estimated_trials"] == 0
    assert app.list_tests(sid)["session_cost_usd"] == "2.000000"
    assert app.close_session(sid)["session_cost_usd"] == "2.000000"


async def test_estimate_sends_and_stores_nothing(app, tmp_path, clips):
    sid = opened(app, tmp_path)
    before = sorted(p.name for p in (tmp_path / "out").rglob("*"))
    est = app.estimate_test(sid, "t", Q, [str(clips["a"]), str(clips["b"])])
    assert est["trials"] == 16 and float(est["worst_case_cost_usd"]) == pytest.approx(3 * float(est["expected_cost_usd"]), rel=1e-4)
    assert sorted(p.name for p in (tmp_path / "out").rglob("*")) == before
    assert app.engine.adapters["fake"].calls == 0


# --------------------------------------------------------------------- resume
async def test_an_interrupted_test_resumes_without_asking_twice(home, tmp_path, clips):
    from consortium.models.fake import FakeModel
    from consortium.services.app import App
    slow = FakeModel(delay=(0.05, 0.4))
    app = App(home, {"fake": slow}, live=False, backoff_base=0, concurrency=3)
    sid = opened(app, tmp_path, ids=[f"r{i:03d}" for i in range(1, 13)])
    out = await app.start_test(sid, "t", Q, [str(clips["a"]), str(clips["b"])], repeats=1)
    td = tmp_path / "out" / "tests" / out["test_id"]
    await asyncio.sleep(0.5)
    run = app.sessions[sid].tests[out["test_id"]]
    run.task.cancel()  # the server dies mid-Test
    await asyncio.gather(run.task, return_exceptions=True)
    done_before = {e["trial"] for e in files.read_jsonl(td / "timeline.jsonl") if e["e"] == "attempt_ended" and e["outcome"] == "valid"}
    assert 0 < len(done_before) < 24
    assert not (td / "trials.csv").exists()
    app.shutdown()

    app2 = App(home, {"fake": FakeModel()}, live=False, backoff_base=0)
    assert await app2.resume_unfinished() == [f"{sid}/{out['test_id']}"]
    await app2.wait(sid, out["test_id"])
    ev = files.read_jsonl(td / "timeline.jsonl")
    valid = [e["trial"] for e in ev if e["e"] == "attempt_ended" and e["outcome"] == "valid"]
    assert len(valid) == len(set(valid)) == 24, "no Trial answered twice, none missing"
    lost = [e for e in ev if e["e"] == "attempt_lost"]
    r = app2.test_result(sid, out["test_id"])
    assert r["state"] == "finished" and r["tally"]["no_answer"] == 0
    reqs = files.read_jsonl(td / "requests.jsonl")
    assert len(reqs) == 24 + len(lost), "a lost attempt was asked again and is not one of the 3 tries"
    st = T.replay(ev)
    assert all(t["ended"] == 1 for t in st.trials.values())
    assert (td / "trials.csv").exists() and (td / "replay.html").exists()


async def test_a_torn_last_log_line_is_ignored(app, tmp_path, clips):
    sid, out, folder = await finished(app, tmp_path, clips)
    tl = folder / "tests" / out["test_id"] / "timeline.jsonl"
    n = len(files.read_jsonl(tl))
    with tl.open("a") as f:
        f.write('{"e": "attempt_started", "tri')
    assert len(files.read_jsonl(tl)) == n


def test_the_shorter_side_is_scaled_to_480_so_portrait_video_keeps_its_detail(tmp_path):
    from consortium.media import ffmpeg
    for size, want in (("480x848", (480, 848)), ("1920x1080", (854, 480)), ("320x240", (320, 240)), ("1080x1920", (480, 854))):
        src = tmp_path / f"{size}.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc=duration=1:size={size}:rate=15",
                        "-pix_fmt", "yuv420p", str(src)], check=True)
        ffmpeg.canonicalize(src, tmp_path / f"out-{size}.mp4")
        got = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                              "-of", "csv=p=0", str(tmp_path / f"out-{size}.mp4")], capture_output=True, text=True).stdout.strip()
        assert got == f"{want[0]},{want[1]}", size


def test_could_not_tell_is_offered_as_a_third_answer_and_counted_apart():
    from consortium.core import tally
    from consortium.core.render import COULD_NOT_TELL, render
    from consortium.core.trials import choice_of
    req = render("card", "Does it blink?", ["Yes", "No"], ["c_1"], True)
    assert req.answers == ["Yes", "No", COULD_NOT_TELL] and COULD_NOT_TELL in req.parts[-1].text
    assert render("card", "Does it blink?", ["Yes", "No"], ["c_1"]).answers == ["Yes", "No"]
    assert render("card", "Which?", ["x", "y"], ["c_1", "c_2"], True).answers == ["Clip 1", "Clip 2", COULD_NOT_TELL]
    assert choice_of("ba", COULD_NOT_TELL) == (COULD_NOT_TELL, None) and choice_of("ba", "Clip 1") == ("B", 1)
    rows = [{"choice": "Yes", "status": "valid"}, {"choice": COULD_NOT_TELL, "status": "valid"}, {"choice": None, "status": "failed"}]
    assert tally._tally(rows, ["Yes", "No", COULD_NOT_TELL]) == {"Yes": 1, "No": 0, COULD_NOT_TELL: 1, "no_answer": 1}


def test_a_request_carries_the_persona_only_when_asked():
    from consortium.core.render import BRIEFING_PLAIN, render
    plain = render(None, "Does it blink?", ["Yes", "No"], ["c_1"])
    assert plain.system == BRIEFING_PLAIN.format(what="one video clip") and "described above" not in plain.system
    assert render("You are a person.", "Does it blink?", ["Yes", "No"], ["c_1"]).system.startswith("You are a person.\n\n")


def test_a_session_sends_no_persona_unless_opened_with_send_persona(home, tmp_path):
    app = new_app(home)
    a = app.open_session(str(tmp_path / "a"))
    b = app.open_session(str(tmp_path / "b"), send_persona=True)
    assert a["persona_sent"] is False and b["persona_sent"] is True
    revs = app.pool.reviewers[:2]
    assert set(app._cards(app.sessions[a["session_id"]], revs).values()) == {None}
    assert list(app._cards(app.sessions[b["session_id"]], revs).values()) == [r.card for r in revs]
    old = app.sessions[a["session_id"]]
    old.info.pop("persona_sent")  # a Session opened before the option existed did send its cards
    assert list(app._cards(old, revs).values()) == [r.card for r in revs]
