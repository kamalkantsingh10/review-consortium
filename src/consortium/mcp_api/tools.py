"""The MCP tools: the only way to operate the application (FR-2, FR-2a).

Every tool returns a JSON object. A refusal is `{"error": {code, message, fix}}`.
"""

from __future__ import annotations

import functools
import inspect
import logging

from mcp.server.mcpserver import MCPServer

from consortium.core.errors import ConsortiumError
from consortium.services.app import App

log = logging.getLogger(__name__)

INSTRUCTIONS = """Review Consortium gives you a board of AI reviewers for video clips.

Typical use:
1. get_reviewer_list: read who is in the pool (512 reviewers, one line each).
2. open_session(output_folder, project, purpose): everything is written to that folder.
3. add_reviewers(session_id, reviewer_ids): build your board. The list marks a ready-made balanced 64.
4. start_test(session_id, name, question, clips): one clip with a two-answer question, or two clips to choose
   between. It returns at once. Follow it with test_status, collect it with test_result.
5. Send the next test when the last one has finished. A session runs one test at a time.

Things to know: clips are re-encoded and sent to the models' providers; reviewers never see a test's name or
description, only the question, the two answers and the clips; there is no cost limit, and every result reports
what it cost. To check what the reviewers can perceive, send a test with correct_answer and cues: the reviewers
cannot tell it from any other test."""


def _safe(fn):
    """Turn a ConsortiumError into the stable {code, message, fix} shape."""
    if inspect.iscoroutinefunction(fn):
        @functools.wraps(fn)
        async def wrapper(*a, **k):
            try:
                return await fn(*a, **k)
            except ConsortiumError as err:
                return {"error": err.as_dict()}
            except Exception as err:
                log.exception("tool failed")
                return {"error": {"code": "internal_error", "message": type(err).__name__, "fix": "see the server log"}}
    else:
        @functools.wraps(fn)
        def wrapper(*a, **k):
            try:
                return fn(*a, **k)
            except ConsortiumError as err:
                return {"error": err.as_dict()}
            except Exception as err:
                log.exception("tool failed")
                return {"error": {"code": "internal_error", "message": type(err).__name__, "fix": "see the server log"}}
    return wrapper


def build(app: App) -> MCPServer:
    mcp = MCPServer("review-consortium", instructions=INSTRUCTIONS)

    @mcp.tool()
    @_safe
    def describe_pool() -> dict:
        """Describe the reviewer pool: its version, size, attributes, the models that play the reviewers,
        and which models passed calibration for which cue."""
        return app.describe_pool()

    @mcp.tool()
    @_safe
    def get_reviewer_list() -> dict:
        """Get every reviewer in the pool as text, one line each: ID, persona attributes, model,
        whether it is in the ready-made balanced set of 64, and calibration status. Also returns the
        path of the same text as a file, and the IDs of the balanced set."""
        return app.get_reviewer_list()

    @mcp.tool()
    @_safe
    def build_pool(seed: int | None = None, models: list[dict] | None = None) -> dict:
        """Build and publish a pool version, and make it current. With the same inputs as an existing version
        nothing changes. `models` replaces the model list: 1 to 8 objects (1, 2, 4 or 8 share the pool exactly;
        other counts differ by one reviewer at most) with id, family, provider
        ('openrouter' or 'fake'), model (exact ID, not an alias) and optionally upstream, temperature,
        max_output_tokens, reasoning_effort, usd_per_mtok_in, usd_per_mtok_out. Open sessions keep the version they started on."""
        return app.build_pool(seed, models)

    @mcp.tool()
    @_safe
    def open_session(output_folder: str, project: str = "", purpose: str = "poll", send_persona: bool = False) -> dict:
        """Open a session on an output folder (new or empty), or continue the session already in it.
        purpose is 'study' (research data) or 'poll' (quick design feedback, not research evidence).
        send_persona: by default a reviewer's persona is NOT sent to its model (name, portrait and attributes
        are for display only); true sends each reviewer's persona card with every request. Fixed when the
        session is first opened. Everything the session produces is written to that folder."""
        return app.open_session(output_folder, project, purpose, send_persona)

    @mcp.tool()
    @_safe
    def add_reviewers(session_id: str, reviewer_ids: list[str]) -> dict:
        """Add reviewers to the session's board by ID (r001 to r512). Returns the board and its balance.
        The board is fixed from the session's first test."""
        return app.add_reviewers(session_id, reviewer_ids)

    @mcp.tool()
    @_safe
    def remove_reviewers(session_id: str, reviewer_ids: list[str]) -> dict:
        """Remove reviewers from the session's board, before its first test."""
        return app.remove_reviewers(session_id, reviewer_ids)

    @mcp.tool()
    @_safe
    def close_session(session_id: str) -> dict:
        """Close a session and release its folder. Returns its tests and total cost. Nothing is deleted;
        open_session on the same folder continues it."""
        return app.close_session(session_id)

    @mcp.tool()
    @_safe
    def estimate_test(session_id: str, name: str, question: str, clips: list[str],
                      answers: list[str] | None = None, repeats: int | None = None,
                      cues: list[str] | None = None, correct_answer: str | None = None,
                      could_not_tell: bool = True) -> dict:
        """Optional. Estimate a test without running it: number of trials, expected and worst-case cost,
        expected time. Sends nothing and stores nothing."""
        return app.estimate_test(session_id, name, question, clips, answers, repeats, cues, correct_answer, could_not_tell)

    @mcp.tool()
    @_safe
    async def start_test(session_id: str, name: str, question: str, clips: list[str], description: str = "",
                         answers: list[str] | None = None, repeats: int | None = None,
                         cues: list[str] | None = None, correct_answer: str | None = None,
                         cue_present: bool | None = None, could_not_tell: bool = True) -> dict:
        """Start a test and return at once. `clips` is one or two paths of video files on this machine.
        One clip: `answers` are the two allowed answers (default Yes and No). Two clips: reviewers choose
        between them, each sees both orders, and votes are reported as A (your first clip) or B.
        `name` and `description` are for the record only; reviewers never see them.
        `repeats` defaults to 1 for a poll and 2 for a study.
        Reviewers may also answer "Could not tell" (counted separately, and as not right on a check);
        set `could_not_tell` to false to force a choice between the two answers.
        `cues` names what the question depends on (for example 'blink'), so results can carry each
        reviewer's calibration status. To check perception, also give `correct_answer` (one of the answers,
        or A or B): reviewers cannot tell such a test from any other. For a one-clip check, `cue_present`
        says whether the clip has the cue (default: yes when the correct answer is the first answer)."""
        return await app.start_test(session_id, name, question, clips, description, answers, repeats, cues,
                                    correct_answer, cue_present, could_not_tell)

    @mcp.tool()
    @_safe
    def test_status(session_id: str, test_id: str) -> dict:
        """Progress of a test: trial counts, cost so far, and each reviewer's current state
        (waiting, processing, retrying, voted, no_answer)."""
        return app.test_status(session_id, test_id)

    @mcp.tool()
    @_safe
    def test_result(session_id: str, test_id: str) -> dict:
        """The result of a test: tallies overall and by model, attitude band and age band; every reviewer's
        description, vote and comment; failures; cost; duration; and the folder holding the full record."""
        return app.test_result(session_id, test_id)

    @mcp.tool()
    @_safe
    def list_tests(session_id: str) -> dict:
        """The tests of a session with their state, cost and record folder, and the session's total cost."""
        return app.list_tests(session_id)

    @mcp.tool()
    @_safe
    async def benchmark_models(output_folder: str, candidates: list[dict], tests: list[dict], project: str = "",
                               repeats: int = 2, personas: list[str] | None = None, send_persona: bool = False) -> dict:
        """Compare candidate models, paid or free-tier, on calibration clips. Returns at once.
        `candidates`: objects with model (exact ID) and optionally upstream, usd_per_mtok_in, usd_per_mtok_out.
        `tests`: objects with name, clip (path) or clips (two paths; correct_answer is then A or B),
        question, correct_answer, cue, and optionally answers and cue_present.
        Each candidate is asked through the ordinary request with the same personas: the reviewer IDs
        in `personas` (up to 64), or the first 8 of the balanced 64. The persona cards are sent only with
        send_persona true; otherwise the IDs just set how many times each candidate is asked.
        Collect the comparison table with benchmark_result."""
        return await app.benchmark_models(output_folder, candidates, tests, project, repeats, personas, send_persona)

    @mcp.tool()
    @_safe
    def benchmark_result(benchmark_id: str) -> dict:
        """State of a benchmark and, when finished, one table: per candidate and cue, how often it was right
        with and without the cue, consistency, failed tries, cost and time per trial. It recommends nothing."""
        return app.benchmark_result(benchmark_id)

    return mcp
