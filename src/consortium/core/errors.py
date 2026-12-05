"""The one error type. Tools return it as ``{code, message, fix}``."""

from __future__ import annotations


class ConsortiumError(Exception):
    def __init__(self, code: str, message: str, fix: str = "") -> None:
        super().__init__(f"{code}: {message}")
        self.code, self.message, self.fix = code, message, fix

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message, "fix": self.fix}
