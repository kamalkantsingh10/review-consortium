"""Generate missing portrait sheets through OpenRouter. Skips sheets that already exist.

    uv run python tools/portrait_generate_openrouter.py SHEETS_DIR [MODEL] [ONLY_SHEET_NUMBER]

The key is read from OPENROUTER_API_KEY in the environment or the project's .env; it is never printed.
Only the sheet prompt is sent: sixteen "region, gender word, age" lines, no names and no Reviewer IDs.
"""
import base64
import json
import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from portrait_sheets import prompt, sheets  # noqa: E402

MODEL = "google/gemini-3-pro-image-preview"  # the model the first 19 sheets were drawn with


def key() -> str:
    k = os.environ.get("OPENROUTER_API_KEY")
    if not k:
        for line in (Path(__file__).resolve().parent.parent / ".env").read_text().splitlines():
            if line.startswith("OPENROUTER_API_KEY="):
                k = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not k:
        raise SystemExit("OPENROUTER_API_KEY is not set")
    return k


def draw(text: str, model: str, k: str) -> tuple[bytes, float]:
    body = {"model": model, "modalities": ["image", "text"], "image_config": {"aspect_ratio": "1:1"},
            "usage": {"include": True},
            "messages": [{"role": "user", "content": text + "\nStyle: flat vector illustration."}]}
    req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + k, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        d = json.load(r)
    if "error" in d:
        raise RuntimeError(str(d["error"])[:300])
    images = d["choices"][0]["message"].get("images") or []
    if not images:
        raise RuntimeError("no image in the reply: " + str(d["choices"][0]["message"].get("content"))[:200])
    url = images[0]["image_url"]["url"]
    return base64.b64decode(url.split(",", 1)[1]), float((d.get("usage") or {}).get("cost") or 0)


def main(out: Path, model: str, only: int | None) -> None:
    out.mkdir(parents=True, exist_ok=True)
    k, total = key(), 0.0
    for i, g in enumerate(sheets()):
        target = out / f"sheet-{i + 1:02d}.png"
        if target.exists() or (only and only != i + 1):
            continue
        for attempt in range(3):
            try:
                data, cost = draw(prompt(g), model, k)
                target.write_bytes(data)
                total += cost
                print(target.name, "ok", len(data), "bytes", f"${cost:.3f}", flush=True)
                break
            except Exception as err:  # noqa: BLE001
                print(target.name, "try", attempt + 1, type(err).__name__, str(err)[:200], flush=True)
    print(f"total ${total:.2f}")


main(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else MODEL, int(sys.argv[3]) if len(sys.argv) > 3 else None)
