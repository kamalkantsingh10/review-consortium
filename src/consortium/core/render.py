"""Build the provider-neutral request of a Trial from an allow-list (AD-8). Pure.

Inputs, and nothing else: the Persona card, the one briefing, the question, the
the answer labels and one or two Clip IDs in order. This module must not import
`core.display`.
"""

from __future__ import annotations

from pydantic import BaseModel

PAIR_ANSWERS = ["Clip 1", "Clip 2"]
COULD_NOT_TELL = "Could not tell"

BRIEFING = (
    "You are taking part in a viewing study. You will be shown {what}. Watch and listen carefully, "
    "then answer as yourself, the person described above.\n"
    "First, describe in one or two sentences what you saw and heard. "
    "Then answer the question with exactly one of the allowed answers. "
    "Then give your reason in one or two sentences.\n"
    'Reply with only a JSON object and nothing else: '
    '{{"description": "...", "vote": "...", "comment": "..."}}'
)


class Part(BaseModel):
    type: str  # "text" | "clip"
    text: str = ""
    clip_id: str = ""


class TrialRequest(BaseModel):
    system: str
    parts: list[Part]
    answers: list[str]


def render(card: str, question: str, answers: list[str], clip_ids: list[str], could_not_tell: bool = False) -> TrialRequest:
    if len(clip_ids) == 1:
        what = "one video clip"
        parts = [Part(type="clip", clip_id=clip_ids[0])]
    elif len(clip_ids) == 2:
        what = "two video clips, one after the other"
        answers = PAIR_ANSWERS
        parts = [Part(type="text", text="Clip 1:"), Part(type="clip", clip_id=clip_ids[0]),
                 Part(type="text", text="Clip 2:"), Part(type="clip", clip_id=clip_ids[1])]
    else:
        raise ValueError("a Trial shows one or two Clips")
    answers = list(answers) + ([COULD_NOT_TELL] if could_not_tell else [])
    allowed = " or ".join(f'"{a}"' for a in answers)
    if could_not_tell:
        allowed += f'\nAnswer "{COULD_NOT_TELL}" only if you honestly cannot decide from what you saw and heard.'
    parts.append(Part(type="text", text=f"Question: {question}\nAllowed answers: {allowed}"))
    return TrialRequest(system=card + "\n\n" + BRIEFING.format(what=what), parts=parts, answers=list(answers))
