"""The two faces: the MCP tools (in memory and over real HTTP) and the Board view."""
import asyncio
import json
import os
import socket
import subprocess
import sys
import time

import httpx
import pytest
from mcp import Client

from consortium.mcp_api import tools

TOOLS = {"describe_pool", "get_reviewer_list", "build_pool", "open_session", "add_reviewers", "remove_reviewers",
         "close_session", "estimate_test", "start_test", "test_status", "test_result", "list_tests",
         "benchmark_models", "benchmark_result"}


async def call(c: Client, tool: str, /, **args) -> dict:
    r = await c.call_tool(tool, args)
    return json.loads(r.content[0].text)


async def until_finished(c, sid, tid, timeout=60):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        st = await call(c, "test_status", session_id=sid, test_id=tid)
        if st["state"] == "finished":
            return st
        await asyncio.sleep(0.1)
    raise AssertionError("the test did not finish")


async def whole_flow(c: Client, folder, clips) -> tuple[str, str]:
    listed = await call(c, "get_reviewer_list")
    assert listed["reviewers"] == 512 and len(listed["balanced_set"]) == 64
    s = await call(c, "open_session", output_folder=str(folder), project="olaf", purpose="poll")
    sid = s["session_id"]
    board = await call(c, "add_reviewers", session_id=sid, reviewer_ids=listed["balanced_set"])
    assert board["balance"]["size"] == 64 and board["balance"]["nars"] == {"high": 32, "low": 32}
    est = await call(c, "estimate_test", session_id=sid, name="t", question="Which seems more alive?",
                     clips=[str(clips["a"]), str(clips["b"])])
    assert est["trials"] == 128
    started = await call(c, "start_test", session_id=sid, name="Blink vs none", question="Which seems more alive?",
                         clips=[str(clips["a"]), str(clips["b"])], description="why we ask")
    assert started["state"] == "running" and started["trials"] == 128
    st = await until_finished(c, sid, started["test_id"])
    assert st["reviewers_by_state"].get("voted", 0) + st["reviewers_by_state"].get("no_answer", 0) == 64
    res = await call(c, "test_result", session_id=sid, test_id=started["test_id"])
    assert sum(res["tally"].values()) == 128 and len(res["reviewers"]) == 64 and "cost_usd" in res
    assert (folder / "dataset" / "votes.csv").exists() and (folder / "tests" / started["test_id"] / "replay.html").exists()
    listing = await call(c, "list_tests", session_id=sid)
    assert [t["state"] for t in listing["tests"]] == ["finished"]
    return sid, started["test_id"]


async def test_tools_in_memory(app, tmp_path, clips):
    async with Client(tools.build(app)) as c:
        listed = await c.list_tools()
        assert {t.name for t in listed.tools} == TOOLS and all(t.description for t in listed.tools)
        sid, tid = await whole_flow(c, tmp_path / "out", clips)
        # refusals have one stable shape and do not break the connection
        for name, args in [("add_reviewers", {"session_id": sid, "reviewer_ids": ["r001"]}),
                           ("test_result", {"session_id": sid, "test_id": "999-none"}),
                           ("open_session", {"output_folder": str(tmp_path / "out" / "session.json")}),
                           ("start_test", {"session_id": sid, "name": "t", "question": "q?", "clips": ["/nope.mp4"]}),
                           ("build_pool", {"models": [{"id": "m1", "family": "f", "provider": "openrouter", "model": "openrouter/auto"}]}),
                           ("benchmark_result", {"benchmark_id": sid})]:
            err = (await call(c, name, **args))["error"]
            assert set(err) == {"code", "message", "fix"} and err["code"] != "internal_error" and err["fix"], name
        closed = await call(c, "close_session", session_id=sid)
        assert closed["closed"] and closed["session_cost_usd"] == "0.000000"


async def test_benchmark_compares_candidates_through_the_ordinary_request(app, tmp_path, clips):
    async with Client(tools.build(app)) as c:
        bad = await call(c, "benchmark_models", output_folder=str(tmp_path / "b0"), candidates=[{"model": "openrouter/auto"}],
                         tests=[{"name": "t", "clip": str(clips["a"]), "question": "Did it blink?", "correct_answer": "Yes", "cue": "blink"}])
        assert bad["error"]["code"] == "candidates_refused"
        bad = await call(c, "benchmark_models", output_folder=str(tmp_path / "b0"), candidates=[{"model": "x/y", "provider": "fake"}],
                         tests=[{"name": "t", "clip": str(clips["a"]), "question": "Did it blink?"}])
        assert bad["error"]["code"] == "tests_invalid" and not (tmp_path / "b0").exists()
        out = await call(c, "benchmark_models", output_folder=str(tmp_path / "bench"),
                         candidates=[{"model": "paid/model-a", "provider": "fake"}, {"model": "free/model-b:free", "provider": "fake"},
                                     {"model": "~some/alias-latest"}],
                         tests=[{"name": "blink yes", "clip": str(clips["a"]), "question": "Did the robot blink?", "correct_answer": "Yes", "cue": "blink"},
                                {"name": "blink no", "clip": str(clips["b"]), "question": "Did the robot blink?", "correct_answer": "No", "cue": "blink"}])
        assert out["trials"] == 2 * 16 * 2 and len(out["refused"]) == 1 and len(out["candidates"]) == 2
        for _ in range(600):
            res = await call(c, "benchmark_result", benchmark_id=out["benchmark_id"])
            if res["state"] != "running":
                break
            await asyncio.sleep(0.05)
        assert res["state"] == "finished", res
        assert [(r["model"], r["cue"]) for r in res["table"]] == [("paid/model-a", "blink"), ("free/model-b:free", "blink")]
        row = res["table"][0]
        assert row["of_with_cue"] == 16 and row["of_without_cue"] == 16 and row["passes"] in ("pass", "fail")
        assert (tmp_path / "bench" / "benchmark.csv").exists() and (tmp_path / "bench" / "dataset" / "votes.csv").exists()
        assert "recommends nothing" in res["note"]
        # the benchmark does not change the Pool, and a candidate saw the ordinary request
        assert (await call(c, "describe_pool"))["pool_version"] == app.pool.version
        reqs = (tmp_path / "bench" / "tests" / "001-blink-yes" / "requests.jsonl").read_text()
        assert "benchmark" not in reqs and "blink yes" not in reqs


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def server(tmp_path):
    port = free_port()
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "OPENROUTER_API_KEY")}
    env.update(CONSORTIUM_HOME=str(tmp_path / "home"), CONSORTIUM_FAKE="1", CONSORTIUM_FAKE_DELAY_MAX="0.05",
               CONSORTIUM_FAKE_DELAY_MIN="0", CONSORTIUM_BACKOFF="0")
    proc = subprocess.Popen([sys.executable, "-m", "consortium.serve", "serve", "--port", str(port)], env=env,
                            cwd=tmp_path, stderr=subprocess.PIPE, text=True)
    base = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            if httpx.get(base + "/api/overview", timeout=1).status_code == 200:
                break
        except httpx.HTTPError:
            time.sleep(0.1)
    else:
        proc.kill()
        raise AssertionError("server did not start: " + proc.stderr.read()[-2000:])
    yield base, proc
    proc.terminate()
    proc.wait(timeout=10)


async def test_over_http_with_the_board_view(server, tmp_path, clips):
    base, proc = server
    async with Client(base + "/mcp") as c:
        sid, tid = await whole_flow(c, tmp_path / "out", clips)
    async with httpx.AsyncClient(base_url=base) as h:
        page = await h.get("/")
        assert page.status_code == 200 and "The board" in page.text and "/*EMBED*/null" in page.text
        ov = (await h.get("/api/overview")).json()
        assert len(ov["sessions"][0]["board"]) == 64 and ov["sessions"][0]["board_frozen"] and "showSeated" in page.text
        assert ov["sessions"][0]["tests"][0]["test_id"] == tid and "fake" in ov["models_mode"]
        view = (await h.get("/api/view", params={"session": sid, "test": tid})).json()
        assert len(view["board"]) == 64 and len(view["seats"]) == 64 and view["test"]["finished"]
        assert {s["state"] for s in view["seats"]} <= {"voted", "no_answer"}
        assert sum(1 for e in view["events"] if e["line"]["text"].startswith("asked")) >= 128
        people = (await h.get("/api/personas")).json()
        assert len(people["reviewers"]) == 512 and people["reviewers"][0]["card"] and people["reviewers"][0]["family"]
        assert "The reviewers" in (await h.get("/personas")).text and 'href="/personas"' in page.text
        clip = await h.get(view["test"]["clip_urls"][0])
        assert clip.status_code == 200 and clip.headers["content-type"] == "video/mp4"
        async with h.stream("GET", "/api/events", params={"session": sid, "test": tid, "from": len(view["events"])}) as s:
            first = await anext(s.aiter_lines())
            assert json.loads(first.removeprefix("data: ")) == {"finished": True}
        # the page is read-only and nothing outside the Session's Clips is served
        for path in (f"/clips/{sid}/..%2Fsession.json", f"/clips/{sid}/session.json", "/clips/nope/c_aaaaaaaa.mp4",
                     "/api/view?session=x&test=y", "/portraits/..%2F..%2Fstate.db"):
            assert (await h.get(path)).status_code == 404, path
        assert (await h.post("/api/overview")).status_code == 405
    stderr_so_far = (tmp_path / "home").exists()
    assert stderr_so_far


def test_server_listens_on_loopback_only_and_never_prints_the_key(tmp_path):
    port = free_port()
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env.update(CONSORTIUM_HOME=str(tmp_path / "home"), OPENROUTER_API_KEY="sk-or-v1-NOT-A-REAL-KEY-123456")
    env.pop("CONSORTIUM_FAKE", None)
    proc = subprocess.Popen([sys.executable, "-m", "consortium.serve", "serve", "--port", str(port)], env=env, cwd=tmp_path,
                            stderr=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        for _ in range(100):
            try:
                ov = httpx.get(f"http://127.0.0.1:{port}/api/overview", timeout=1).json()
                break
            except httpx.HTTPError:
                time.sleep(0.1)
        assert ov["models_mode"] == "live"
    finally:
        proc.terminate()
        out, err = proc.communicate(timeout=10)
    assert "127.0.0.1" in err and "NOT-A-REAL-KEY" not in out + err
    blob = b"".join(p.read_bytes() for p in (tmp_path / "home").rglob("*") if p.is_file())
    assert b"NOT-A-REAL-KEY" not in blob


async def test_benchmark_takes_named_personas_and_a_two_clip_test(app, tmp_path, clips):
    async with Client(tools.build(app)) as c:
        ids = [r.id for r in app.pool.reviewers if r.balanced_set][10:14]
        bad = await call(c, "benchmark_models", output_folder=str(tmp_path / "b0"), candidates=[{"model": "x/y", "provider": "fake"}],
                         personas=["r001", "nobody"],
                         tests=[{"name": "t", "clip": str(clips["a"]), "question": "Did it blink?", "correct_answer": "Yes", "cue": "blink"}])
        assert bad["error"]["code"] == "personas_invalid"
        out = await call(c, "benchmark_models", output_folder=str(tmp_path / "bench2"), personas=ids,
                         candidates=[{"model": "paid/model-a", "provider": "fake"}],
                         tests=[{"name": "which", "clips": [str(clips["a"]), str(clips["b"])], "question": "Which one blinks?",
                                 "correct_answer": "A", "cue": "blink", "cue_present": True}])
        assert out["personas"] == ids and out["trials"] == 4 * 2 * 2, out  # 4 personas, both orders, 2 repeats
        for _ in range(600):
            res = await call(c, "benchmark_result", benchmark_id=out["benchmark_id"])
            if res["state"] != "running":
                break
            await asyncio.sleep(0.05)
        assert res["state"] == "finished" and res["table"][0]["of_with_cue"] == 16, res
