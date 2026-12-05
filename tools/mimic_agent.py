"""Act as a calling agent against a running server, one step at a time.

    uv run python tools/mimic_agent.py board  FOLDER PROJECT          # pick 32 older reviewers and seat them
    uv run python tools/mimic_agent.py call   TOOL '{"json": "args"}'  # any single tool call
"""
import asyncio
import json
import os
import sys
from collections import Counter

from mcp import Client

URL = os.environ.get("CONSORTIUM_URL", "http://127.0.0.1:8765/mcp")




async def call(c, tool, /, **a):
    return json.loads((await c.call_tool(tool, a)).content[0].text)


async def board(folder: str, project: str) -> None:
    async with Client(URL) as c:
        listed = await call(c, "get_reviewer_list")
        rows = [ln.split("\t") for ln in listed["text"].splitlines() if ln and not ln.startswith("#")]
        rows = [dict(zip(rows[0], r, strict=True)) for r in rows[1:]]
        old = [r for r in rows if r["age_band"] == "36-60"]
        print(f"pool {listed['pool_version']}: {len(rows)} reviewers, {len(old)} aged 36-60")
        # 32 seats: 8 per model, and within each model 4 at ease / 4 uneasy, 4 women / 4 men; spread the regions.
        used, picked = Counter(), []
        for model in sorted({r["model"] for r in old}):
            for nars in ("low", "high"):
                for gender in ("female", "male"):
                    cands = [r for r in old if (r["model"], r["nars"], r["gender"]) == (model, nars, gender) and r not in picked]
                    for _ in range(2):
                        best = min(cands, key=lambda r: (used[r["cultural_region"]], used[r["big_five_OCEAN"]], r["id"]))
                        cands.remove(best)
                        picked.append(best)
                        used[best["cultural_region"]] += 1
                        used[best["big_five_OCEAN"]] += 1
        ids = sorted(r["id"] for r in picked)
        s = await call(c, "open_session", output_folder=folder, project=project, purpose="poll")
        print("session:", json.dumps(s))
        if "error" in s:
            return
        out = await call(c, "add_reviewers", session_id=s["session_id"], reviewer_ids=ids)
        print("board:", json.dumps(out))


async def one(tool: str, args: str) -> None:
    async with Client(URL) as c:
        print(json.dumps(await call(c, tool, **json.loads(args)), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(board(sys.argv[2], sys.argv[3]) if sys.argv[1] == "board" else one(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "{}"))
