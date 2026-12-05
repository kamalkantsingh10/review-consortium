"""Parse and validate a Model's reply: Description, Vote, Comment (FR-15). Pure."""

from __future__ import annotations

import json
import re

MAX_TEXT = 1200


def parse(text: str | None, answers: list[str]) -> tuple[dict | None, str]:
    """Return ({description, vote, comment}, "") or (None, reason)."""
    if not text or not text.strip():
        return None, "empty reply"
    body = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", body, re.DOTALL)
    if fenced:
        body = fenced.group(1)
    elif not body.startswith("{"):
        start, end = body.find("{"), body.rfind("}")
        if start < 0 or end <= start:
            return None, "reply is not a JSON object"
        body = body[start:end + 1]
    try:
        obj = json.loads(body)
    except ValueError:
        return None, "reply is not valid JSON"
    if not isinstance(obj, dict):
        return None, "reply is not a JSON object"
    out = {}
    for key in ("description", "vote", "comment"):
        v = obj.get(key)
        if not isinstance(v, str) or not v.strip():
            return None, f"'{key}' is missing or empty"
        out[key] = " ".join(v.split())[:MAX_TEXT]
    wanted = {a.strip().lower(): a for a in answers}
    vote = out["vote"].strip().strip('."').lower()
    if vote not in wanted:
        return None, "vote is not one of the allowed answers"
    out["vote"] = wanted[vote]
    return out, ""
