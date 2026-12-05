# Review Consortium

A board of AI reviewers for video clips, operated only by agents over MCP.

```
uv sync
cp .env.example .env             # put the OpenRouter key in .env (never commit it)
uv run consortium serve
```

- MCP for agents: `http://127.0.0.1:8765/mcp`
- Board view to watch: `http://127.0.0.1:8765/`

Without a key (or with `CONSORTIUM_FAKE=1`) the Models are played by a Fake model: free and synthetic.

An agent's usual order: `get_reviewer_list`, `open_session`, `add_reviewers`, `start_test`, `test_status`,
`test_result`. Everything a Session produces is written to the output folder the agent names.

Tests: `uv run pytest` (no network). `uv run pytest -m live -s` calls OpenRouter and costs about 2 cents.

Planning: `_doc/planning-artifacts/`. Build notes and open questions: `_doc/implementation-artifacts/build-log.md`.
