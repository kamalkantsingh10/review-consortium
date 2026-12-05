"""A small check against the real OpenRouter (story 4.4). Costs a few cents. Run: uv run pytest -m live -s"""
import os
from pathlib import Path

import pytest

from consortium.home.store import Home
from consortium.models.openrouter import OpenRouterModel
from consortium.serve import load_dotenv
from consortium.services.app import App

pytestmark = pytest.mark.live


async def test_one_reviewer_per_model_answers_for_real(tmp_path, clips):
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        pytest.skip("no OPENROUTER_API_KEY")
    app = App(Home(tmp_path / "home"), {"openrouter": OpenRouterModel(key)}, live=True, backoff_base=1)
    gone = await app._not_served(list(app.pool.models))
    novideo = await app._no_video(list(app.pool.models))
    print("\nnot served:", gone, "| no video input:", novideo)
    served = [m for m in app.pool.models if m.model not in gone]
    if gone and served:  # still try the first Model that exists; the missing ones fail the test below
        app.build_pool(models=[served[0].model_dump()])
    ids = [next(r.id for r in app.pool.reviewers if r.model_id == m.id) for m in app.pool.models]
    sid = app.open_session(str(tmp_path / "out"), "live-check", "poll")["session_id"]
    app.add_reviewers(sid, ids)
    try:
        out = await app.start_test(sid, "live", "Does the picture in this clip change over time?", [str(clips["a"])])
    except Exception as err:
        pytest.fail(f"start_test refused: {getattr(err, 'code', err)} {getattr(err, 'message', '')}")
    await app.wait(sid, out["test_id"])
    res = app.test_result(sid, out["test_id"])
    for r in res["reviewers"]:
        print(r["reviewer"], r["model_id"], r["state"], r["label"], "|", r["votes"][0]["description"][:110])
    print("tally", res["tally"], "cost", res["cost_usd"], res["cost_usd_by_model"], "failures", res["failures"]["by_model"])
    blob = b"".join(p.read_bytes() for p in tmp_path.rglob("*") if p.is_file() and p.suffix != ".mp4")
    assert key.encode() not in blob, "the key must never be written"
    assert not gone, f"Model IDs no longer served: {gone}"
    assert res["tally"]["no_answer"] == 0
