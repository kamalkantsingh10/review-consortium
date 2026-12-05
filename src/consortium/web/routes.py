"""The Board view (AD-15): read-only pages and a live event stream. Nothing here writes."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from starlette.requests import Request
from starlette.responses import FileResponse, HTMLResponse, JSONResponse, Response, StreamingResponse
from starlette.routing import Route

from consortium.core.errors import ConsortiumError
from consortium.services.app import App
from consortium.services.records import TEMPLATE


def routes(app: App) -> list[Route]:
    async def page(_: Request) -> Response:
        return HTMLResponse(TEMPLATE.read_text(encoding="utf-8"), headers={"Cache-Control": "no-store"})

    async def personas_page(_: Request) -> Response:
        return HTMLResponse(TEMPLATE.with_name("personas.html").read_text(encoding="utf-8"),
                            headers={"Cache-Control": "no-store"})

    async def personas(_: Request) -> Response:
        return JSONResponse(app.personas())

    async def overview(_: Request) -> Response:
        return JSONResponse(app.overview())

    async def view(request: Request) -> Response:
        try:
            return JSONResponse(app.view(request.query_params.get("session", ""), request.query_params.get("test", "")))
        except ConsortiumError as err:
            return JSONResponse({"error": err.as_dict()}, status_code=404)

    async def events(request: Request) -> Response:
        try:
            run, queue = app.subscribe(request.query_params.get("session", ""), request.query_params.get("test", ""))
        except ConsortiumError as err:
            return JSONResponse({"error": err.as_dict()}, status_code=404)
        start = int(request.query_params.get("from", "0") or 0)

        async def stream():
            try:
                for a in run.annotated[start:]:
                    yield f"data: {json.dumps(a)}\n\n"
                sent = len(run.annotated)
                while True:
                    if run.state.finished and queue.empty():
                        yield 'data: {"finished": true}\n\n'
                        return
                    try:
                        await asyncio.wait_for(queue.get(), timeout=15)
                    except TimeoutError:
                        yield ": keep-alive\n\n"
                        continue
                    while sent < len(run.annotated):
                        yield f"data: {json.dumps(run.annotated[sent])}\n\n"
                        sent += 1
            finally:
                run.subscribers.discard(queue)

        return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"})

    async def clip(request: Request) -> Response:
        p = app.clip_path(request.path_params["session"], request.path_params["name"])
        return FileResponse(p, media_type="video/mp4") if p else Response(status_code=404)

    async def portrait(request: Request) -> Response:
        rid = request.path_params["rid"]
        p: Path | None = app.home.portrait(rid) if rid.replace("-", "").isalnum() else None
        return FileResponse(p) if p else Response(status_code=404)

    return [Route("/", page), Route("/personas", personas_page), Route("/api/personas", personas), Route("/api/overview", overview), Route("/api/view", view),
            Route("/api/events", events), Route("/clips/{session}/{name}", clip),
            Route("/portraits/{rid}", portrait)]
