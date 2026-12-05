"""OpenRouter adapter (Story 4.1): OpenAI-compatible Chat Completions over httpx.

- Clips go inline as base64 `video_url` data URIs. OpenRouter has no setting for
  frame rate or media resolution: the upstream Model's default sampling applies.
- With `upstream` set, the request pins it: provider.order=[upstream], allow_fallbacks=false.
- The result records who actually served the call and the cost OpenRouter charged.
- Errors: moderation blocks and refusals are `refused`; 408, 429 and 5xx are
  `transient`; everything else is `fatal`. An error can also arrive inside a 200 body.
The request text is sent exactly as `core.render` built it.
"""

from __future__ import annotations

import base64
import time
from pathlib import Path

import httpx

from consortium.core.pool import ModelDef
from consortium.core.render import TrialRequest
from consortium.models.base import AskResult

BASE_URL = "https://openrouter.ai/api/v1"
REFUSED_TYPES = {"content_policy_violation", "refusal", "moderation"}
TRANSIENT_TYPES = {"rate_limit_exceeded", "provider_overloaded", "provider_unavailable", "server", "timeout"}
TRANSIENT_STATUS = {408, 409, 425, 429}


def categorise(status: int | None, error: dict) -> str:
    meta = error.get("metadata") if isinstance(error.get("metadata"), dict) else {}
    etype = str(meta.get("error_type") or error.get("type") or "").lower()
    code = error.get("code")
    if isinstance(code, str) and code.isdigit():
        code = int(code)
    if isinstance(code, int) and not isinstance(code, bool):
        status = code
    if etype in REFUSED_TYPES or (status == 403 and "reasons" in meta):
        return "refused"
    if status is not None and (status in TRANSIENT_STATUS or status >= 500):
        return "transient"
    if status is None and etype in TRANSIENT_TYPES:
        return "transient"
    return "fatal"


def build_body(request: TrialRequest, model: ModelDef, clips: dict[str, Path], seed: int) -> dict:
    content: list[dict] = []
    for p in request.parts:
        if p.type == "text":
            content.append({"type": "text", "text": p.text})
        else:
            data = base64.b64encode(clips[p.clip_id].read_bytes()).decode("ascii")
            content.append({"type": "video_url", "video_url": {"url": "data:video/mp4;base64," + data}})
    body: dict = {
        "model": model.model,
        "messages": [{"role": "system", "content": request.system}, {"role": "user", "content": content}],
        "temperature": model.temperature, "max_tokens": model.max_output_tokens, "seed": seed,
        "usage": {"include": True},
    }
    if model.reasoning_effort:
        body["reasoning"] = {"effort": model.reasoning_effort}
    if model.upstream:
        body["provider"] = {"order": [model.upstream], "allow_fallbacks": False}
    return body


class OpenRouterModel:
    def __init__(self, api_key: str, base_url: str = BASE_URL, timeout: float = 180.0,
                 transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._client = httpx.AsyncClient(base_url=base_url, timeout=timeout, transport=transport,
                                         headers={"Authorization": f"Bearer {api_key}",
                                                  "X-Title": "review-consortium"})
        self._models: dict[str, dict] | None = None
        self._models_at = 0.0

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _catalogue(self) -> dict[str, dict]:
        """OpenRouter's Model list, cached for ten minutes."""
        now = time.monotonic()
        if self._models is None or now - self._models_at > 600:
            resp = await self._client.get("/models", timeout=30.0)
            resp.raise_for_status()
            self._models = {m["id"]: m for m in resp.json().get("data", []) if isinstance(m, dict) and "id" in m}
            self._models_at = now
        return self._models

    async def missing_models(self, ids: list[str]) -> list[str]:
        """Which of these Model IDs OpenRouter no longer serves."""
        cat = await self._catalogue()
        return [i for i in ids if i not in cat]

    async def without_video(self, ids: list[str]) -> list[str]:
        """Which of these Models do not list video as an input."""
        cat = await self._catalogue()
        return [i for i in ids if i in cat and "video" not in ((cat[i].get("architecture") or {}).get("input_modalities") or [])]

    async def ask(self, request: TrialRequest, model: ModelDef, clips: dict[str, Path], seed: int) -> AskResult:
        try:
            body = build_body(request, model, clips, seed)
        except (OSError, KeyError) as err:
            return AskResult(error="fatal", error_message=f"a stored Clip could not be read ({type(err).__name__})",
                             raw={"error": type(err).__name__})
        try:
            resp = await self._client.post("/chat/completions", json=body)
        except httpx.TimeoutException:
            return AskResult(error="transient", error_message="the provider timed out", raw={"error": "timeout"})
        except httpx.HTTPError as err:
            return AskResult(error="transient", error_message=f"connection error ({type(err).__name__})",
                             raw={"error": type(err).__name__})
        try:
            data = resp.json()
        except ValueError:
            data = {}
        if not isinstance(data, dict):
            data = {}
        served = ":".join(str(x) for x in (data.get("provider") or "unknown", data.get("model") or model.model))
        usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
        cost = usage.get("cost") if isinstance(usage.get("cost"), (int, float)) else None
        choices = data.get("choices") if isinstance(data.get("choices"), list) else []
        error = data.get("error") if isinstance(data.get("error"), dict) else None
        if error is None and choices and isinstance(choices[0], dict) and isinstance(choices[0].get("error"), dict):
            error = choices[0]["error"]
        if resp.status_code >= 400 or error is not None:
            error = error or {"message": f"HTTP {resp.status_code}"}
            cat = categorise(resp.status_code if resp.status_code >= 400 else None, error)
            msg = str(error.get("message") or f"HTTP {resp.status_code}")[:300]
            return AskResult(error=cat, error_message=msg, cost=cost, usage=usage, served_by=served,
                             raw={"status": resp.status_code, "error": error})
        choice = choices[0] if choices and isinstance(choices[0], dict) else {}
        message = choice.get("message") if isinstance(choice.get("message"), dict) else {}
        text = message.get("content")
        if isinstance(text, list):  # some providers return content parts
            text = "".join(p.get("text", "") for p in text if isinstance(p, dict))
        raw = {"status": resp.status_code, "id": data.get("id"), "provider": data.get("provider"),
               "model": data.get("model"), "finish_reason": choice.get("finish_reason"),
               "native_finish_reason": choice.get("native_finish_reason"), "content": text,
               "refusal": message.get("refusal"), "usage": usage}
        if choice.get("finish_reason") == "content_filter" or (not text and message.get("refusal")):
            return AskResult(error="refused", error_message="the model refused or was filtered", cost=cost,
                             usage=usage, served_by=served, raw=raw)
        if not text and choice.get("finish_reason") == "length":
            return AskResult(error="fatal", error_message="the reply was cut off before any answer (output-token limit)",
                             cost=cost, usage=usage, served_by=served, raw=raw)
        return AskResult(text=text if isinstance(text, str) else None, cost=cost, usage=usage,
                         served_by=served, raw=raw)
