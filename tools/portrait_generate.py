"""Generate the portrait sheets through the local imagen MCP server. Skips sheets that already exist.

    uv run python tools/portrait_generate.py SHEETS_DIR [http://localhost:8101/mcp]
"""
import asyncio
import sys
from pathlib import Path

from mcp import Client

sys.path.insert(0, str(Path(__file__).resolve().parent))
from portrait_sheets import prompt, sheets  # noqa: E402


async def main(out: Path, url: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    async with Client(url, read_timeout_seconds=300) as c:
        for i, g in enumerate(sheets()):
            target = out / f"sheet-{i + 1:02d}.png"
            if target.exists():
                continue
            for attempt in range(3):
                try:
                    r = await c.call_tool("generate_image", {"prompt": prompt(g), "style": "flat vector illustration",
                                                             "width": 1024, "height": 1024, "output_path": str(target)})
                    print(target.name, "ok" if target.exists() else r.content[0].text[:200], flush=True)
                    if target.exists():
                        break
                except Exception as err:
                    print(target.name, "try", attempt + 1, type(err).__name__, str(err)[:150], flush=True)


asyncio.run(main(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8101/mcp"))
