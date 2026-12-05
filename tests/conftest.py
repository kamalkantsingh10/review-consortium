from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from consortium.home.store import Home
from consortium.models.fake import FakeModel
from consortium.services.app import App


def make_clip(path: Path, source: str = "testsrc", seconds: int = 2, audio: bool = True) -> Path:
    args = ["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "lavfi", "-i", f"{source}=duration={seconds}:size=320x240:rate=15"]
    if audio:
        args += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}"]
    args += ["-metadata", "title=SECRET CONDITION blink-high", "-metadata", "comment=lab clip", "-pix_fmt", "yuv420p", str(path)]
    subprocess.run(args, check=True)
    return path


@pytest.fixture(scope="session")
def clips(tmp_path_factory) -> dict[str, Path]:
    d = tmp_path_factory.mktemp("src clips")
    return {"a": make_clip(d / "blink_HIGH_condition.mp4", "testsrc"),
            "b": make_clip(d / "no-blink condition B.mov", "testsrc2"),
            "c": make_clip(d / "third.mp4", "smptebars", audio=False),
            "dir": d}


@pytest.fixture
def home(tmp_path) -> Home:
    return Home(tmp_path / "home")


def new_app(home: Home, script=None, **kw) -> App:
    fake = FakeModel(script=script)
    return App(home, {"fake": fake}, live=False, backoff_base=0, **kw)


@pytest.fixture
def app(home) -> App:
    return new_app(home)


async def run_test(app: App, sid: str, **kw) -> dict:
    out = await app.start_test(sid, **kw)
    await app.wait(sid, out["test_id"])
    return out
