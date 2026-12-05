"""Everything a Model must never see (AD-8).

Test name and description, the correct answer and cue of a Calibration test, the
Session purpose, display names and portraits. `core.render`, `engine` and
`models` may not import this module (import-linter contract).
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class TestMeta(BaseModel):
    """`test.json`: what the caller said about a Test, for people and for scoring."""

    __test__ = False  # not a pytest class

    test_id: str
    name: str
    description: str = ""
    purpose: str  # the Session's: "study" | "poll" | "benchmark"
    kind: str  # "single" | "pair"
    question: str
    answers: list[str]
    clips: list[str]  # Clip IDs; for a pair, A then B
    clip_sha256: list[str] = Field(default_factory=list)  # of the stored Clips
    clip_seconds: list[float] = Field(default_factory=list)
    repeats: int = 1
    could_not_tell: bool = False  # whether "Could not tell" was offered as a third answer
    cues: list[str] = Field(default_factory=list)
    correct_answer: str | None = None  # an answer label; for a pair "A" or "B"
    cue_present: bool | None = None
    created: str = ""

    @property
    def is_calibration(self) -> bool:
        return self.correct_answer is not None


def secret_strings(meta: TestMeta, extra: list[str] | None = None) -> list[str]:
    """Strings that must appear in no request (used by tests of AD-8)."""
    out = [meta.name, meta.description, meta.purpose, *meta.cues, *(extra or [])]
    return [s for s in out if s and len(s) > 3]
