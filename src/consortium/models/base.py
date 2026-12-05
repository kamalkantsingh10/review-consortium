"""The Model port (AD-7): one operation, `ask`."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from pydantic import BaseModel

from consortium.core.pool import ModelDef
from consortium.core.render import TrialRequest


class AskResult(BaseModel):
    text: str | None = None
    error: str | None = None  # None | "transient" | "refused" | "fatal"
    error_message: str = ""
    cost: float | None = None  # as the provider reported it; None when it reported none
    usage: dict = {}
    served_by: str = ""
    raw: dict = {}  # what goes in responses.jsonl


class Model(Protocol):
    async def ask(self, request: TrialRequest, model: ModelDef, clips: dict[str, Path], seed: int) -> AskResult: ...
