import pytest

from conftest import new_app, run_test
from consortium.core.errors import ConsortiumError
from consortium.outdir import files


def err(fn, *a, **k) -> str:
    with pytest.raises(ConsortiumError) as e:
        fn(*a, **k)
    assert e.value.fix, "every refusal says what to change"
    return e.value.code


def test_open_session_writes_session_json_and_locks(app, tmp_path):
    out = app.open_session(str(tmp_path / "out"), "olaf", "study")
    info = files.read_json(tmp_path / "out" / "session.json")
    assert out["session_id"] == info["session_id"] and info["purpose"] == "study" and info["pool_version"] == app.pool.version
    assert (tmp_path / "out" / "session.lock").exists()
    assert out["session_id"].startswith("s_") and len(out["session_id"]) == 10


def test_open_session_refusals(app, tmp_path):
    assert err(app.open_session, "", "p") == "folder_missing"
    assert err(app.open_session, str(tmp_path / "x"), "p", "research") == "purpose_invalid"
    f = tmp_path / "file.txt"
    f.write_text("x")
    assert err(app.open_session, str(f)) == "folder_not_a_folder"
    d = tmp_path / "full"
    d.mkdir()
    (d / "notes.txt").write_text("mine")
    assert err(app.open_session, str(d)) == "folder_not_empty"
    assert (d / "notes.txt").read_text() == "mine"


def test_same_folder_twice_continues_the_same_session(app, tmp_path):
    a = app.open_session(str(tmp_path / "out"), "olaf", "study")
    b = app.open_session(str(tmp_path / "out"), "other", "poll")
    assert a["session_id"] == b["session_id"] and b["purpose"] == "study" and b["project"] == "olaf"


def test_folder_held_by_another_live_server_is_refused(app, home, tmp_path):
    a = app.open_session(str(tmp_path / "out"))
    (tmp_path / "out" / "session.lock").write_text("1")  # pid 1 is alive and is not us
    other = new_app(home)
    assert err(other.open_session, str(tmp_path / "out")) == "folder_in_use"
    (tmp_path / "out" / "session.lock").write_text("999999999")  # a dead process: stale lock
    assert other.open_session(str(tmp_path / "out"))["session_id"] == a["session_id"]


def test_board_add_remove_and_refusals(app, tmp_path):
    sid = app.open_session(str(tmp_path / "out"))["session_id"]
    out = app.add_reviewers(sid, ["r001", "r002", "r003"])
    assert out["board"] == ["r001", "r002", "r003"] and out["balance"]["size"] == 3
    assert out["balance"]["matched_pairs"] == 1 and out["balance"]["without_partner"] == ["r003"]
    assert err(app.add_reviewers, sid, ["r001"]) == "reviewer_duplicate"
    assert err(app.add_reviewers, sid, ["r010", "r010"]) == "reviewer_duplicate"
    assert err(app.add_reviewers, sid, ["r999", "bob"]) == "reviewer_unknown"
    assert err(app.add_reviewers, sid, []) == "ids_missing"
    assert err(app.remove_reviewers, sid, ["r400"]) == "reviewer_not_on_board"
    assert app.remove_reviewers(sid, ["r002"])["board"] == ["r001", "r003"]
    assert err(app.add_reviewers, "s_nope", ["r001"]) == "session_unknown"
    assert files.read_json(tmp_path / "out" / "session.json")["board"] == ["r001", "r003"]


async def test_board_is_frozen_from_the_first_test(app, tmp_path, clips):
    sid = app.open_session(str(tmp_path / "out"))["session_id"]
    app.add_reviewers(sid, ["r001", "r002"])
    await run_test(app, sid, name="t", question="Is it moving?", clips=[str(clips["a"])])
    assert err(app.add_reviewers, sid, ["r003"]) == "board_frozen"
    assert err(app.remove_reviewers, sid, ["r001"]) == "board_frozen"
    snap = files.read_jsonl(tmp_path / "out" / "board" / "reviewers.jsonl")
    assert [r["id"] for r in snap] == ["r001", "r002"] and "card" in snap[0]


async def test_close_and_continue_keeps_board_pool_version_and_tests(app, home, tmp_path, clips):
    sid = app.open_session(str(tmp_path / "out"), "olaf", "study")["session_id"]
    app.add_reviewers(sid, ["r001", "r002"])
    await run_test(app, sid, name="t", question="Is it moving?", clips=[str(clips["a"])])
    closed = app.close_session(sid)
    assert closed["closed"] and len(closed["tests"]) == 1 and not (tmp_path / "out" / "session.lock").exists()
    assert err(app.list_tests, sid) == "session_unknown"
    app.build_pool(seed=99)  # the Pool moves on; the frozen Session keeps its own snapshot
    again = app.open_session(str(tmp_path / "out"))
    assert again["session_id"] == sid and again["tests"] == 1 and again["board_frozen"]
    out = await run_test(app, sid, name="t2", question="Is it moving?", clips=[str(clips["a"])])
    assert out["test_id"].startswith("002-")
    rows = (tmp_path / "out" / "dataset" / "votes.csv").read_text().splitlines()
    assert len(rows) == 1 + 2 * 2 * 2  # header + 2 reviewers x 2 repeats x 2 tests


def test_unfrozen_session_on_an_older_pool_is_refused(app, tmp_path):
    sid = app.open_session(str(tmp_path / "out"))["session_id"]
    app.close_session(sid)
    app.build_pool(seed=5)
    assert err(app.open_session, str(tmp_path / "out")) == "pool_version_differs"
