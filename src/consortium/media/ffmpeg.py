"""Clip ingest (AD-12): one ffmpeg re-encode, all metadata stripped. Error text never names the source."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from consortium.core.errors import ConsortiumError

# The one standard profile: small enough that two Clips fit a Model's inline limit.
HEIGHT, FPS, VIDEO_KBPS, AUDIO_KBPS, AUDIO_RATE = 480, 24, 400, 48, 48000
TIMEOUT_S = 600


def check() -> None:
    for tool in ("ffmpeg", "ffprobe"):
        if shutil.which(tool) is None:
            raise ConsortiumError("ffmpeg_missing", f"{tool} was not found", "install ffmpeg 6 or newer")


def probe(path: Path) -> dict:
    """Duration, and whether the file has video and audio. Raises `clip_unreadable`."""
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams",
             "file:" + str(path.resolve())],
            capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
        info = json.loads(out.stdout or "{}")
    except (OSError, subprocess.TimeoutExpired, ValueError) as err:
        raise ConsortiumError("clip_unreadable", "a Clip file could not be read", "send a playable video file") from err
    streams = info.get("streams") or []
    kinds = {s.get("codec_type") for s in streams}
    try:
        duration = float((info.get("format") or {}).get("duration") or 0)
    except ValueError:
        duration = 0.0
    if out.returncode != 0 or "video" not in kinds or duration <= 0:
        raise ConsortiumError("clip_not_video", "a Clip file is not a playable video",
                              "send a video file such as .mp4 or .mov")
    return {"seconds": round(duration, 3), "has_audio": "audio" in kinds}


def canonicalize(source: Path, target: Path) -> dict:
    """Re-encode `source` to the standard profile at `target`. Returns the stored Clip's facts."""
    info = probe(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".tmp.mp4")
    args = ["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", "file:" + str(source.resolve())]
    if not info["has_audio"]:  # give every Clip an audio track so presence of sound is not a tell
        args += ["-f", "lavfi", "-i", f"anullsrc=channel_layout=stereo:sample_rate={AUDIO_RATE}", "-shortest"]
    args += ["-map", "0:v:0", "-map", "0:a:0" if info["has_audio"] else "1:a:0",
             "-map_metadata", "-1", "-map_chapters", "-1", "-fflags", "+bitexact",
             "-flags:v", "+bitexact", "-flags:a", "+bitexact",
             "-vf", f"scale='if(gt(iw,ih),-2,min({HEIGHT},iw))':'if(gt(iw,ih),min({HEIGHT},ih),-2)',fps={FPS},format=yuv420p,setsar=1",
             "-c:v", "libx264", "-preset", "medium", "-b:v", f"{VIDEO_KBPS}k", "-maxrate", f"{VIDEO_KBPS}k",
             "-bufsize", f"{VIDEO_KBPS * 2}k", "-threads", "1",
             "-c:a", "aac", "-b:a", f"{AUDIO_KBPS}k", "-ar", str(AUDIO_RATE), "-ac", "2",
             "-movflags", "+faststart", "-f", "mp4", "file:" + str(tmp.resolve())]
    try:
        run = subprocess.run(args, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=TIMEOUT_S)
    except (OSError, subprocess.TimeoutExpired) as err:
        tmp.unlink(missing_ok=True)
        raise ConsortiumError("clip_unreadable", "a Clip file could not be re-encoded", "send a playable video file") from err
    if run.returncode != 0 or not tmp.exists():
        tmp.unlink(missing_ok=True)
        raise ConsortiumError("clip_unreadable", "a Clip file could not be re-encoded", "send a playable video file")
    tmp.replace(target)
    stored = probe(target)
    return {"seconds": stored["seconds"], "bytes": target.stat().st_size}
