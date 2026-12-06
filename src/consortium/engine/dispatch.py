"""The one path for every Model call (AD-7): attempts, the 3-tries rule, log-before-state.

The engine knows Trials, Reviewers' cards, the question and the Clips. It never
sees a Test's name, description or correct answer (it may not import core.display).
"""

from __future__ import annotations

import asyncio
import logging
import time
from pathlib import Path
from typing import Protocol

from consortium.core import cost as costs
from consortium.core import validate
from consortium.core.pool import ModelDef
from consortium.core.render import render
from consortium.core.trials import TestState
from consortium.core.util import derive_seed
from consortium.models.base import AskResult, Model

log = logging.getLogger(__name__)


class Writer(Protocol):
    """The Session's single writer. Every write of a Test goes through it."""

    def request(self, obj: dict) -> None: ...
    def response(self, obj: dict) -> None: ...
    def event(self, obj: dict) -> None: ...


class Run:
    """What the engine needs to run one Test."""

    def __init__(self, *, test_id: str, session_seed: int, question: str, answers: list[str],
                 cards: dict[str, str | None], models: dict[str, ModelDef], clip_paths: dict[str, Path],
                 clip_sha: dict[str, str], clip_seconds: dict[str, float], state: TestState, writer: Writer,
                 could_not_tell: bool = False) -> None:
        self.could_not_tell = could_not_tell
        self.test_id, self.session_seed, self.question, self.answers = test_id, session_seed, question, answers
        self.cards, self.models, self.clip_paths = cards, models, clip_paths
        self.clip_sha, self.clip_seconds, self.state, self.writer = clip_sha, clip_seconds, state, writer


class Engine:
    def __init__(self, adapters: dict[str, Model], concurrency: int = 8, backoff_base: float = 2.0) -> None:
        self.adapters, self.concurrency, self.backoff_base = adapters, concurrency, backoff_base
        self._sems: dict[str, asyncio.Semaphore] = {}

    def _sem(self, model: ModelDef) -> asyncio.Semaphore:
        """One cap per upstream provider, shared by every Session."""
        key = f"{model.provider}:{model.upstream or model.model.split('/')[0]}"
        return self._sems.setdefault(key, asyncio.Semaphore(self.concurrency))

    async def run(self, run: Run) -> None:
        await asyncio.gather(*(self._trial(run, key) for key in run.state.open_trials()))

    async def _trial(self, run: Run, key: str) -> None:
        st, tr = run.state, run.state.trials[key]
        model = run.models[tr["model_id"]]
        adapter = self.adapters[model.provider]
        request = render(run.cards[tr["reviewer"]], run.question, run.answers, tr["clips"], run.could_not_tell)
        last_transient = False
        outcome = tr.get("last_outcome", "failed")
        if outcome == "valid":  # answered before a server stop, but never closed
            run.writer.event({"e": "trial_closed", "trial": key, "state": "valid", "attempts": tr["ended"]})
            return
        while st.attempts_left(key) > 0:
            if last_transient and self.backoff_base > 0:
                await asyncio.sleep(min(self.backoff_base * 2 ** (tr["ended"] - 1), 30.0))
            async with self._sem(model):
                attempt = tr["ended"] + tr["lost"] + 1
                seed = derive_seed(run.session_seed, "model", f"{run.test_id}/{key}/{attempt}")
                run.writer.request({
                    "trial": key, "attempt": attempt, "reviewer": tr["reviewer"], "model_id": model.id,
                    "model": model.model, "upstream": model.upstream, "seed": seed,
                    "settings": {"temperature": model.temperature, "max_tokens": model.max_output_tokens,
                                 "reasoning_effort": model.reasoning_effort},
                    "system": request.system,
                    "parts": [p.model_dump() | ({"sha256": run.clip_sha[p.clip_id]} if p.type == "clip" else {})
                              for p in request.parts]})
                run.writer.event({"e": "attempt_started", "trial": key, "attempt": attempt, "seed": seed})
                t0 = time.monotonic()
                try:
                    res = await adapter.ask(request, model, run.clip_paths, seed)
                except Exception as err:  # an adapter bug must not hang the Test
                    log.exception("adapter error")
                    res = AskResult(error="fatal", error_message=f"adapter error ({type(err).__name__})",
                                    raw={"error": type(err).__name__})
                seconds = round(time.monotonic() - t0, 3)
                run.writer.response({"trial": key, "attempt": attempt, "served_by": res.served_by,
                                     "usage": res.usage, "cost": res.cost, "error": res.error,
                                     "error_message": res.error_message, "response": res.raw})
                parsed, reason = (None, res.error_message)
                if res.error is None:
                    parsed, reason = validate.parse(res.text, request.answers)
                    outcome = "valid" if parsed else "invalid"
                else:
                    outcome = "refused" if res.error == "refused" else "failed"
                estimated = res.cost is None and res.error is None
                cost = res.cost if res.cost is not None else (
                    costs.estimate(request, model, run.clip_seconds) if estimated else 0.0)
                ev = {"e": "attempt_ended", "trial": key, "attempt": attempt, "outcome": outcome, "reason": reason,
                      "cost": cost, "cost_estimated": estimated, "served_by": res.served_by, "seconds": seconds}
                if parsed:
                    ev.update(answer=parsed["vote"], description=parsed["description"], comment=parsed["comment"])
                run.writer.event(ev)
                last_transient = res.error == "transient"
            if outcome == "valid":
                break
        run.writer.event({"e": "trial_closed", "trial": key, "state": outcome, "attempts": tr["ended"]})
