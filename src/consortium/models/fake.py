"""The Fake model: synthetic answers, no network, no cost (NFR-9).

Deterministic from the seed. A `script` can force behaviour per call for tests:
it receives (request, model, seed, call_number) and returns "ok", "bad",
"refuse", "error", "fatal" or a literal reply text.
"""

from __future__ import annotations

import asyncio
import json
import random
from collections.abc import Callable
from pathlib import Path

from consortium.core.pool import ModelDef
from consortium.core.render import TrialRequest
from consortium.models.base import AskResult

SAW = ["A small robot sits on a table and moves its head a little while a low hum plays.",
       "The robot shifts slightly, its eyes change and there is a short sound.",
       "A robot is shown from the front; it stays mostly still and then moves once."]
WHY = ["The small movements made it feel like it was paying attention.",
       "It looked switched off most of the time, so I went with my first impression.",
       "The timing of the movement and the sound felt natural to me.",
       "Nothing much seemed to happen, so I was not strongly convinced either way."]


class FakeModel:
    def __init__(self, delay: tuple[float, float] = (0.0, 0.0), fail_rate: float = 0.0,
                 script: Callable[[TrialRequest, ModelDef, int, int], str] | None = None) -> None:
        self.delay, self.fail_rate, self.script = delay, fail_rate, script
        self.calls = 0

    async def ask(self, request: TrialRequest, model: ModelDef, clips: dict[str, Path], seed: int) -> AskResult:
        self.calls += 1
        r = random.Random(seed)
        lo, hi = self.delay
        if hi > 0:
            await asyncio.sleep(r.uniform(lo, hi))
        how = self.script(request, model, seed, self.calls) if self.script else (
            r.choice(["bad", "error", "refuse"]) if r.random() < self.fail_rate else "ok")
        served = f"fake:{model.model}"
        if how == "error":
            return AskResult(error="transient", error_message="simulated provider error", served_by=served,
                             raw={"error": "simulated provider error"})
        if how == "fatal":
            return AskResult(error="fatal", error_message="simulated fatal error", served_by=served,
                             raw={"error": "simulated fatal error"})
        if how == "refuse":
            return AskResult(error="refused", error_message="simulated refusal", served_by=served,
                             raw={"error": "simulated refusal"})
        if how == "bad":
            text = "I think the first one, probably."
        elif how == "ok":
            # A stable lean per card and question, plus noise, so Reviewers differ but repeat themselves.
            lean = random.Random(f"{request.system[:80]}|{request.parts[-1].text}").random()
            vote = request.answers[0] if r.random() < 0.25 + 0.5 * lean else request.answers[1]
            text = json.dumps({"description": r.choice(SAW), "vote": vote, "comment": r.choice(WHY)})
        else:
            text = how
        return AskResult(text=text, cost=0.0, served_by=served, usage={"prompt_tokens": 0, "completion_tokens": 0},
                         raw={"text": text})
