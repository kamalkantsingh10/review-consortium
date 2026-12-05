"""Seeds (AD-11), hashes and canonical JSON. Pure."""

from __future__ import annotations

import hashlib
import json
import random
from typing import Any


def canonical(obj: Any) -> bytes:
    """Canonical JSON: sorted keys, UTF-8, no whitespace."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def derive_seed(root: int | str, purpose: str, key: str = "") -> int:
    """sha256("<root>:<purpose>:<key>"), first 8 hex digits, masked to 31 bits."""
    digest = hashlib.sha256(f"{root}:{purpose}:{key}".encode()).hexdigest()
    return int(digest[:8], 16) & 0x7FFFFFFF


def rng(root: int | str, purpose: str, key: str = "") -> random.Random:
    return random.Random(derive_seed(root, purpose, key))
