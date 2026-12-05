"""`consortium serve`: the only command (AD-2). One process, one loopback port, two faces."""

from __future__ import annotations

import argparse
import contextlib
import logging
import os
import sys
from pathlib import Path

import uvicorn

from consortium.home.store import Home
from consortium.mcp_api import tools
from consortium.models.fake import FakeModel
from consortium.models.openrouter import OpenRouterModel
from consortium.services.app import App, env_flag
from consortium.web.routes import routes

log = logging.getLogger("consortium")


def load_dotenv(path: Path) -> None:
    """Load KEY=VALUE lines from .env without overriding variables already set."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and v and k not in os.environ:
            os.environ[k] = v


def _float_env(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return default


def make_app(home: Home | None = None):
    """Build the App and the ASGI application (MCP at /mcp, the Board view at /)."""
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    live = bool(key) and not env_flag("CONSORTIUM_FAKE")
    fake = FakeModel(delay=(_float_env("CONSORTIUM_FAKE_DELAY_MIN", 0.5), _float_env("CONSORTIUM_FAKE_DELAY_MAX", 6.0)),
                     fail_rate=_float_env("CONSORTIUM_FAKE_FAIL_RATE", 0.08))
    adapters = {"fake": fake}
    if live:
        adapters["openrouter"] = OpenRouterModel(key)
    app = App(home or Home(), adapters, live=live, concurrency=int(_float_env("CONSORTIUM_CONCURRENCY", 8)),
              backoff_base=_float_env("CONSORTIUM_BACKOFF", 2.0))
    mcp = tools.build(app)
    asgi = mcp.streamable_http_app()
    asgi.router.routes.extend(routes(app))
    inner = asgi.router.lifespan_context

    @contextlib.asynccontextmanager
    async def lifespan(a):
        async with inner(a):
            resumed = await app.resume_unfinished()
            if resumed:
                log.info("resumed unfinished tests: %s", ", ".join(resumed))
            try:
                yield
            finally:
                app.shutdown()

    asgi.router.lifespan_context = lifespan
    return app, asgi


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="consortium", description="Review Consortium: a board of AI reviewers, over MCP.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve", help="start the server (the only command; agents do everything else over MCP)")
    s.add_argument("--port", type=int, default=int(_float_env("CONSORTIUM_PORT", 8765)))
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    load_dotenv(Path.cwd() / ".env")
    app, asgi = make_app()
    host = "127.0.0.1"  # loopback only
    print(f"Review Consortium is running. Pool {app.pool.version}, {len(app.pool.reviewers)} reviewers.", file=sys.stderr)
    print(f"  MCP (for agents):   http://{host}:{args.port}/mcp", file=sys.stderr)
    print(f"  Board view (watch): http://{host}:{args.port}/", file=sys.stderr)
    print("  Models: " + ("live through OpenRouter" if app.live else
                          "FAKE (no OPENROUTER_API_KEY, or CONSORTIUM_FAKE=1): answers are synthetic and free"), file=sys.stderr)
    uvicorn.run(asgi, host=host, port=args.port, log_level="warning")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
