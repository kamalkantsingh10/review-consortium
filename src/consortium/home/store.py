"""The application home (AD-3): Pool versions, calibration, the Session index, display assets."""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

from consortium.core.pool import Pool

SCHEMA = """
CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pool_builds (ts TEXT, version TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS sessions (session_id TEXT PRIMARY KEY, folder TEXT, project TEXT, purpose TEXT,
                                     created TEXT, open INTEGER);
CREATE TABLE IF NOT EXISTS calibration_clips (sha256 TEXT PRIMARY KEY, cue TEXT, first_seen TEXT);
CREATE TABLE IF NOT EXISTS calibration_results (
    ts TEXT, signature TEXT, model TEXT, cue TEXT, present INTEGER, right INTEGER, total INTEGER,
    session_id TEXT, test_id TEXT, PRIMARY KEY (signature, cue, session_id, test_id));
"""


SHIPPED = Path(__file__).resolve().parent.parent / "display"  # names and portraits; for people only


def default_home() -> Path:
    env = os.environ.get("CONSORTIUM_HOME")
    if env:
        return Path(env)
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "review-consortium"


class Home:
    def __init__(self, root: Path | None = None) -> None:
        self.root = root or default_home()
        self._shipped: dict | None = None
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "pools").mkdir(exist_ok=True)
        (self.root / "display" / "portraits").mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.root / "state.db", check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self.db.commit()

    # ---- pools --------------------------------------------------------------
    def pool_dir(self, version: str) -> Path:
        return self.root / "pools" / version

    def has_pool(self, version: str) -> bool:
        return (self.pool_dir(version) / "pool.json").exists()

    def save_pool(self, pool: Pool, ts: str, note: str) -> bool:
        """Publish a version. Returns False (and writes nothing) if it already exists."""
        new = not self.has_pool(pool.version)
        if new:
            d = self.pool_dir(pool.version)
            d.mkdir(parents=True)
            (d / "pool.json").write_text(pool.model_dump_json(indent=1), encoding="utf-8")
        self.db.execute("INSERT INTO pool_builds VALUES (?,?,?)", (ts, pool.version, note if new else note + " (already published)"))
        self.set("current_pool", pool.version)
        return new

    def load_pool(self, version: str) -> Pool:
        return Pool.model_validate_json((self.pool_dir(version) / "pool.json").read_text(encoding="utf-8"))

    def pool_builds(self) -> list[dict]:
        return [dict(r) for r in self.db.execute("SELECT * FROM pool_builds ORDER BY ts")]

    # ---- key/value ----------------------------------------------------------
    def get(self, k: str) -> str | None:
        row = self.db.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
        return row["v"] if row else None

    def set(self, k: str, v: str) -> None:
        self.db.execute("INSERT INTO kv VALUES (?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, v))
        self.db.commit()

    # ---- sessions -----------------------------------------------------------
    def index_session(self, s: dict, folder: Path, is_open: bool) -> None:
        self.db.execute("INSERT INTO sessions VALUES (?,?,?,?,?,?) ON CONFLICT(session_id) DO UPDATE SET open=excluded.open, folder=excluded.folder",
                        (s["session_id"], str(folder), s["project"], s["purpose"], s["created"], int(is_open)))
        self.db.commit()

    def sessions(self) -> list[dict]:
        return [dict(r) for r in self.db.execute("SELECT * FROM sessions ORDER BY created DESC")]

    # ---- calibration --------------------------------------------------------
    def register_calibration_clip(self, sha: str, cue: str, ts: str) -> None:
        self.db.execute("INSERT OR IGNORE INTO calibration_clips VALUES (?,?,?)", (sha, cue, ts))
        self.db.commit()

    def is_calibration_clip(self, sha: str) -> bool:
        return self.db.execute("SELECT 1 FROM calibration_clips WHERE sha256=?", (sha,)).fetchone() is not None

    def save_calibration(self, rows: list[tuple]) -> None:
        self.db.executemany("INSERT OR REPLACE INTO calibration_results VALUES (?,?,?,?,?,?,?,?,?)", rows)
        self.db.commit()

    def calibration_rows(self) -> list[dict]:
        return [dict(r) for r in self.db.execute("SELECT * FROM calibration_results ORDER BY ts")]

    # ---- display (never read by render or the Dataset builder) ---------------
    def display_names(self) -> dict[str, str]:
        """The names shipped with the application, overridden by display/names.json in the home."""
        out: dict[str, str] = {}
        for p in (SHIPPED / "names.json", self.root / "display" / "names.json"):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(data, dict):
                out.update({k: str(v) for k, v in data.items()})
        return out

    def portrait(self, rid: str) -> Path | None:
        """A portrait in the home wins; else the shipped one (a matched pair shares a portrait)."""
        for ext in ("webp", "jpg", "png"):
            p = self.root / "display" / "portraits" / f"{rid}.{ext}"
            if p.exists():
                return p
        if self._shipped is None:
            try:
                self._shipped = json.loads((SHIPPED / "portraits.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                self._shipped = {}
        name = self._shipped.get(rid)
        p = SHIPPED / "portraits" / name if isinstance(name, str) and "/" not in name else None
        return p if p and p.exists() else None
