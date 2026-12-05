"""The OpenRouter adapter against a mock transport: no network."""
import json

import httpx
import pytest

from consortium.core.pool import ModelDef
from consortium.core.render import render
from consortium.models.openrouter import OpenRouterModel, build_body, categorise

M = ModelDef(id="m1", family="qwen", provider="openrouter", model="qwen/x", upstream="alibaba")
REQ = render("card text", "Did it blink?", ["Yes", "No"], ["c_a"])


def adapter(handler):
    return OpenRouterModel("sk-test-SECRETKEY", transport=httpx.MockTransport(handler))


@pytest.fixture
def clip(tmp_path):
    p = tmp_path / "c_a.mp4"
    p.write_bytes(b"\x00\x01video")
    return {"c_a": p}


def test_body_pins_the_upstream_and_sends_video_inline(clip):
    body = build_body(REQ, M, clip, 7)
    assert body["model"] == "qwen/x" and body["seed"] == 7 and body["temperature"] == 0.7
    assert body["provider"] == {"order": ["alibaba"], "allow_fallbacks": False}
    assert body["messages"][0] == {"role": "system", "content": REQ.system}
    kinds = [p["type"] for p in body["messages"][1]["content"]]
    assert kinds == ["video_url", "text"]
    assert body["messages"][1]["content"][0]["video_url"]["url"].startswith("data:video/mp4;base64,")
    assert "provider" not in build_body(REQ, M.model_copy(update={"upstream": None}), clip, 7)


async def test_success_reports_cost_and_who_served(clip):
    seen = {}

    def handler(request: httpx.Request):
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"provider": "Alibaba", "choices": [{"message": {"content": '{"vote":"Yes"}'}}],
                                         "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cost": 0.0012}})
    r = await adapter(handler).ask(REQ, M, clip, 1)
    assert r.error is None and r.text == '{"vote":"Yes"}' and r.cost == 0.0012 and r.served_by.startswith("Alibaba")
    assert seen["auth"] == "Bearer sk-test-SECRETKEY"
    assert "SECRETKEY" not in json.dumps(r.raw) and "SECRETKEY" not in json.dumps(seen["body"])


@pytest.mark.parametrize("status,payload,kind", [
    (429, {"error": {"message": "slow down", "code": 429}}, "transient"),
    (503, {"error": {"message": "overloaded"}}, "transient"),
    (401, {"error": {"message": "bad key"}}, "fatal"),
    (402, {"error": {"message": "no credits"}}, "fatal"),
    (404, {"error": {"message": "no such model"}}, "fatal"),
    (403, {"error": {"message": "flagged", "metadata": {"reasons": ["violence"]}}}, "refused"),
    (200, {"error": {"message": "moderation", "code": 403, "metadata": {"reasons": ["x"]}}}, "refused"),
    (200, {"choices": [{"message": {"content": None, "refusal": "I cannot"}}]}, "refused"),
    (200, {"choices": [{"finish_reason": "content_filter", "message": {"content": ""}}]}, "refused"),
])
async def test_errors_are_sorted_into_three_kinds(clip, status, payload, kind):
    r = await adapter(lambda req: httpx.Response(status, json=payload)).ask(REQ, M, clip, 1)
    assert r.error == kind, r


async def test_network_trouble_and_garbage_are_transient_never_a_crash(clip):
    def boom(request):
        raise httpx.ConnectError("no route")
    assert (await adapter(boom).ask(REQ, M, clip, 1)).error == "transient"

    def slow(request):
        raise httpx.ReadTimeout("slow")
    assert (await adapter(slow).ask(REQ, M, clip, 1)).error == "transient"
    # a 200 with no usable reply is not an error of the call: it has no text, so the engine records it invalid
    for resp in (httpx.Response(200, content=b"<html>gateway</html>"), httpx.Response(200, json=[1, 2]),
                 httpx.Response(200, json={"choices": []})):
        r = await adapter(lambda req, resp=resp: resp).ask(REQ, M, clip, 1)
        assert r.error is None and r.text is None


async def test_a_missing_clip_file_is_fatal_not_a_crash(tmp_path):
    r = await adapter(lambda req: httpx.Response(200, json={})).ask(REQ, M, {"c_a": tmp_path / "gone.mp4"}, 1)
    assert r.error == "fatal"


async def test_catalogue_checks():
    def handler(request):
        return httpx.Response(200, json={"data": [
            {"id": "a/video", "architecture": {"input_modalities": ["text", "video"]}},
            {"id": "a/text", "architecture": {"input_modalities": ["text"]}}]})
    a = adapter(handler)
    assert await a.missing_models(["a/video", "a/gone"]) == ["a/gone"]
    assert await a.without_video(["a/video", "a/text", "a/gone"]) == ["a/text"]


def test_categorise_defaults():
    assert categorise(500, {}) == "transient" and categorise(400, {}) == "fatal" and categorise(None, {"type": "timeout"}) == "transient"
