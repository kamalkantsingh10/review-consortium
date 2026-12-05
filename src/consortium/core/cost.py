"""The offline cost estimate (AD-13). Used for `estimate_test` and for an attempt
whose provider reported no cost. Never used to limit anything. Pure."""

from __future__ import annotations

from decimal import Decimal

from consortium.core.pool import ModelDef
from consortium.core.render import TrialRequest

MAX_ATTEMPTS = 3  # the one constant of the retry rule (AD-5)


def estimate(request: TrialRequest, model: ModelDef, clip_seconds: dict[str, float]) -> float:
    text = len(request.system) + sum(len(p.text) for p in request.parts)
    seconds = sum(clip_seconds.get(p.clip_id, 0.0) for p in request.parts if p.type == "clip")
    tokens_in = text / 4 + seconds * model.tokens_per_second
    return (tokens_in * model.usd_per_mtok_in + min(model.max_output_tokens, 800) * model.usd_per_mtok_out) / 1_000_000


def usd(amount: float) -> str:
    """Money as a decimal string."""
    return str(Decimal(str(amount)).quantize(Decimal("0.000001")))
