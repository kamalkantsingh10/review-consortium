---
name: 'Review Consortium'
type: architecture-spine
purpose: build-substrate
altitude: initiative
paradigm: 'hexagonal-lite (pure domain core + one Model port) behind one local server; append-only logs as the source of truth, everything else derived'
scope: 'Whole system: the consortium server package, the application home and the Output folder contract'
status: final
created: '2026-12-05'
updated: '2026-12-05'
binds: [FR-1..FR-27, FR-2a, FR-15a, NFR-1..NFR-9]
sources:
  - _doc/planning-artifacts/prds/prd-review-consortium-2026-12-05/prd.md
  - _doc/planning-artifacts/prds/prd-review-consortium-2026-12-05/addendum.md
companions: []
---

# Architecture Spine — Review Consortium

Clean slate. Nothing on `archive/cli-v1` is assumed; it is reference only.

## Design Paradigm

**Hexagonal-lite behind one local server, with event logs as truth.**

- **Core** (`consortium/core/`): pure Python, no I/O. Entities (Pool, Reviewer, Board, Session, Test, Trial) and rules: the Reviewer list, Board balance, rendering, response validation, cost, seeds, tallies, calibration scoring.
- **Engine** (`consortium/engine/`): the one path for every Model call.
- **Services** (`consortium/services/`): the use cases: `pool`, `boards`, `sessions`, `tests`, `calibration`, `records`.
- **One port: `Model`.** Adapters: `fake`, `openrouter`.
- **Two faces over the same services:** `mcp_api/` (tools for agents) and `web/` (the Board view, read-only).
- **Infrastructure:** `home/` (application home), `outdir/` (Output folder files), `media/` (ffmpeg).

```mermaid
graph TD
  mcp[mcp_api] --> services
  web[web - read only] --> services
  services --> engine
  services --> core
  services --> home
  services --> outdir
  services --> media
  engine --> core
  engine --> outdir
  engine --> home
  engine --> models[models/* adapters]
  models --> core
  home --> core
  outdir --> core
  display[core.display: names, portraits, Test name and description, correct answer, cue, purpose] -.never imported by.- render[core.render]
```

## Invariants & Rules

### AD-1 — Dependency direction
- **Binds:** all
- **Prevents:** provider, storage or protocol code leaking into rules; faces reaching past services.
- **Rule:**
  - `core` imports only stdlib and pydantic.
  - Adapters import `core` only.
  - `engine` imports core, outdir, home and models.
  - Services import core, engine and infrastructure, never another service's internals.
  - `mcp_api` and `web` import services only. `web` calls no function that writes.
  - Enforced by import-linter contracts run as a pytest test.

### AD-2 — One process, one port, two faces
- **Binds:** FR-1, FR-2, FR-2a, FR-21, FR-22, NFR-6
- **Prevents:** a second process with its own state; a Board view that drifts from what agents see; exposure beyond the machine.
- **Rule:**
  - `consortium serve` starts one process bound to the loopback address only.
  - MCP is served over streamable HTTP at `/mcp`; the Board view at `/`; live events over server-sent events.
  - Both faces go through the same service functions. There is no stdio mode.
  - `serve` is the only command. Every operation, including Pool build and publish, is an MCP tool; the Board view has no control that writes or starts work.
  - The API key is read from the environment at launch and cannot be changed through MCP.
  - On first launch with no Pool, the default Pool is built from the built-in seed and plan.

### AD-3 — Two homes of state
- **Binds:** FR-6, FR-10, FR-18–FR-20, FR-25, NFR-5
- **Prevents:** Records that cannot be read without the machine that made them; cross-Session facts hidden in one Session's folder.
- **Rule:**
  - **Application home** (`CONSORTIUM_HOME`, default the platform's user-data directory) holds what belongs to the application: Pool versions, calibration status, the Session index, display assets.
  - **Output folder** holds everything about its Session and is self-contained: it embeds a snapshot of its Board (Persona cards, Models, settings, Pool version). Reading, replaying or rebuilding it never needs the application home.
  - Stored paths are relative to the folder they are stored in.

### AD-4 — Logs are the truth, files are derived
- **Binds:** FR-17–FR-20, FR-22, NFR-5
- **Prevents:** a table, summary or dataset disagreeing with what happened; two sources of truth.
- **Rule:**
  - Per Test, three append-only files are authoritative: `requests.jsonl`, `responses.jsonl`, `timeline.jsonl` (every state change as an event).
  - Everything else in an Output folder (`trials.csv`, `votes.txt`, `summary.md`, `replay.html`, `dataset/*`, `manifest.json`) is produced by pure functions in `core` over those logs and the Session snapshot, and can be deleted and rebuilt byte-identically.
  - There is no database in an Output folder.
  - Resume rebuilds in-memory state by replaying `timeline.jsonl`.
  - One writer task per Session performs every write.

### AD-5 — Trial lifecycle and attempts
- **Binds:** FR-3, FR-14–FR-16
- **Prevents:** invented states; double dispatch; counting an unanswered request as answered.
- **Rule:**
  - States: `planned → sent → valid | invalid | refused | failed`. The last four are terminal and never change.
  - Before every dispatch, including a retry or resume, the writer logs a new `attempt`. Any `(trial, attempt)` is dispatched at most once.
  - A Trial gets at most 3 attempts. Any non-valid outcome of an attempt (malformed, refused, transient or fatal error) leads to the next attempt; after the third, the Trial takes the terminal state of its last attempt. The limit is one constant in `core`.
  - An attempt lost to a server stop does not count towards the 3.
  - On resume, a `sent` attempt with no response is treated as lost: its cost is recorded as estimated, and the Trial is dispatched again as a new attempt.

### AD-6 — Log before state
- **Binds:** FR-18, NFR-3
- **Prevents:** the Record missing a request or response the timeline claims.
- **Rule:**
  - The rendered request is appended to `requests.jsonl` before the `sent` event.
  - The raw response is appended to `responses.jsonl` before the terminal event.
  - Log lines are keyed by `(trial, attempt)` and reference media by Clip ID and SHA-256, never by inline bytes.

### AD-7 — One engine, one Model port
- **Binds:** FR-13–FR-16, FR-24, FR-26, FR-27
- **Prevents:** a second runner for calibration that skips the logs or the cost record.
- **Rule:**
  - Every Model call goes through `engine.dispatch(trials)`. Every Trial has one or two Clips. A Calibration test's Trials are ordinary Trials.
  - The `Model` port has one operation, `ask(request) -> result`, returning raw text, usage, cost, the provider and model that served it, and an error category (`transient`, `refused`, `fatal`).
  - Concurrency is capped per upstream provider by a semaphore shared across Sessions.
  - A Model benchmark is ordinary Calibration tests run on a temporary Board: the same fixed Personas bound to each candidate Model. It adds no second request path; only the comparison table is new, a pure function in `core` over the Records.

### AD-8 — Core renders from an allow-list; adapters transmit
- **Binds:** FR-8, FR-11, FR-12, FR-14, FR-15, FR-15a, FR-24, NFR-1, NFR-2
- **Prevents:** a Test's name or description, a file name, a display name or a portrait reaching a Model; a Reviewer learning it is being checked; prompts drifting per provider.
- **Rule:**
  - `core.render` builds a provider-neutral request from exactly: the Persona card, the briefing, the question, the two answer labels, and one or two Clip IDs in order.
  - Every request asks for a Description, a Vote and a Comment. There is one briefing and one response format for all Tests with Clips.
  - Test name and description, display names and portraits, and a Test's correct answer, cue and the Session purpose live in `core.display` (everything a Model must never see). `core.render`, `engine` and `models` may not import it (import-linter forbidden contract).
  - Adapters add only pinned settings and never change text. Parsing and validation happen in `core`.
  - A test asserts that no request in a Record contains any string from `core.display` values or any source path, and that declaring a correct answer leaves the requests byte-identical.

### AD-9 — Pool versions are immutable
- **Binds:** FR-4–FR-6, FR-25
- **Prevents:** a Reviewer changing under a running study; results that cannot be tied to who answered.
- **Rule:**
  - A Pool version is a directory in the application home named by the first 12 hex digits of the SHA-256 over its canonical content: Persona cards, card wording, Model list with pinned settings and upstream, the Persona-to-Model assignment, and the ready-made balanced set of 64.
  - A published version is never edited. Calibration results are stored beside it, stamped with the version and a Model-settings hash; they are not part of the hash.
  - Model IDs that are aliases are refused at publish.

### AD-10 — The Board is an explicit list
- **Binds:** FR-9, FR-10
- **Prevents:** hidden selection logic; a Board changing under a running study; two renderings of the Reviewer list.
- **Rule:**
  - A Board is an ordered list of Reviewer IDs held by its Session. The server never chooses Reviewers.
  - `core.reviewer_list(pool_version, calibration)` renders the Reviewer list as text, one line per Reviewer; it is a pure function and the only renderer.
  - `core.boards.balance(ids)` reports counts per Model and attribute after every change.
  - The ready-made balanced set of 64 is part of the Pool version's content and is marked in the list. Calibration status never blocks adding a Reviewer; it is written on every Trial row.
  - The Board is snapshotted into the Output folder and frozen when the Session's first Test starts.

### AD-11 — Derived seeds
- **Binds:** FR-4, FR-14, NFR-3
- **Prevents:** randomness that cannot be reproduced.
- **Rule:**
  - Every seed is `sha256("<root seed>:<purpose>:<natural key>")`, first 8 hex digits as an int, masked to 31 bits.
  - Root seeds: the Pool's for generation and assignment; the Session's for order and Model seeds.
  - Nothing uses unseeded randomness except the Session secret (AD-12).

### AD-12 — Clip ingest
- **Binds:** FR-12, FR-24, NFR-2
- **Prevents:** file-name or metadata leaks; Clips linkable across Sessions; calibration Clips reused as study Clips.
- **Rule:**
  - Every Clip passes through `media.canonicalize`: an ffmpeg re-encode to one profile with all metadata stripped, stored as `clips/<clip_id>.mp4`.
  - Clip ID is `c_` plus 8 base32 characters of an HMAC of the source file's SHA-256 under a random per-Session secret.
  - The source SHA-256 of every calibration Clip is kept in the application home; a `study` Session refuses a Test that uses one.

### AD-13 — One cost record, no limit
- **Binds:** FR-13, NFR-4
- **Prevents:** results, progress, Session totals and the Dataset reporting different costs; cost that disappears with a lost response.
- **Rule:**
  - No ceiling exists anywhere; the engine never withholds a dispatch for cost.
  - The cost of an attempt is what the provider reports in its response. It is written in the attempt's terminal event in `timeline.jsonl`; every reported cost is a sum over those events by a function in `core`.
  - `core.cost(request)` gives an offline estimate from Clip duration and a versioned price table. It is used for the optional `estimate_test` and for an attempt with no reported cost, which is flagged `estimated`.
  - `start_test` takes the Test itself; no prior estimate is needed.

### AD-14 — Tests are background jobs
- **Binds:** FR-3, NFR-5, NFR-7
- **Prevents:** tool calls that block for minutes; two Tests interleaving in one Record.
- **Rule:**
  - `start_test` returns at once. `test_status` and `test_result` read state; they never wait.
  - A Session holds at most one running Test. An Output folder is owned by at most one live Session, held by a lock file.
  - At start-up the server resumes any Test its Session index shows unfinished.

### AD-15 — The Board view only reads
- **Binds:** FR-21–FR-23
- **Prevents:** a viewer changing data; a replay that needs the server.
- **Rule:**
  - Live view: the page receives the same events that are written to `timeline.jsonl`.
  - A seat's state (waiting, processing, retrying n of 3, voted, no answer) is computed from those events by one function in `core`, used by the live page, the replay and `test_status`. The log panel is the same events rendered as lines by one function in `core`; it has no source of its own. The timeline therefore logs every attempt's start and end with its reason.
  - Replay: the page plays a finished `timeline.jsonl` with its original timing.
  - `replay.html` embeds its timeline and loads Clips by relative path, so it opens from disk.
  - Display names and portraits are joined in the page from `core.display` data; they are copied into an Output folder only under `display/`, which the Dataset builder never reads.

## Consistency Conventions

| Concern | Convention |
| --- | --- |
| IDs | Reviewer `r001`–`r512`. Model = its declared `id` (`m1`…). Session `s_<8 base32>`. Test folder `tests/<nnn>-<slug>`. Clip `c_<8 base32>`. Trial natural key `<test>/<reviewer>/<order>/<repeat>`. |
| Time | UTC ISO 8601 with `Z`. |
| Hashes | SHA-256, lowercase hex, over raw bytes or canonical JSON (sorted keys, UTF-8, no whitespace). |
| Errors | One `ConsortiumError(code, message, fix)`. Tools return `{code, message, fix}`; codes are snake_case and stable. |
| Tool names | `describe_pool`, `build_pool`, `get_reviewer_list`, `open_session`, `add_reviewers`, `remove_reviewers`, `close_session`, `estimate_test`, `start_test`, `test_status`, `test_result`, `list_tests`, `benchmark_models`. |
| Config | Built-in defaults in one module, overridable only by environment variables at launch. No file a person edits. |
| Secrets | `OPENROUTER_API_KEY` from the environment; at launch `serve` also loads a git-ignored `.env` file in the working directory, without overriding a variable already set. The application never logs the key or writes it anywhere. |
| Money | USD as a decimal string. |
| Logging | stdlib `logging` to stderr and a file in the application home. No telemetry. |
| Purpose | A Session is `study` or `poll`; every result, Record and Dataset row carries it. |

## Stack

| Name | Version |
| --- | --- |
| Python | >= 3.12 |
| uv | current |
| mcp (official Python SDK, streamable HTTP) `[ASSUMPTION: mountable on Starlette in 2.x; confirm at scaffold]` | 2.3 |
| Starlette + uvicorn | 1.10 / 0.55 |
| Pydantic | 2.14 |
| openai (OpenAI-compatible client for OpenRouter) | 3.65 |
| sqlite3 (application home only) | stdlib |
| ffmpeg (system dependency) | >= 6 |
| Board view: plain HTML and JavaScript, no build step `[ASSUMPTION]` | — |
| pytest / ruff / import-linter | 9.2 / 0.17 / 2.17 |

## Structural Seed

```mermaid
graph LR
  agent[Calling agent] -- MCP over HTTP --> srv[consortium serve]
  kamal[Kamal's browser] -- Board view --> srv
  srv --> home[(Application home)]
  srv --> out[(Output folder)]
  srv --> ff[ffmpeg]
  srv --> orr[OpenRouter] --> up[Pinned upstream providers]
  out -. dataset .-> analysis[Analysis scripts, paper]
```

```text
consortium/
  serve.py       # entry point: builds services, mounts mcp_api and web
  core/          # entities, boards, render, display, validate, cost, seeds, tally, calibration (pure)
  engine/        # dispatch: attempts, retries, semaphores, single writer
  services/      # pool boards sessions tests calibration records
  models/        # base.py (Model port), fake.py, openrouter.py
  home/          # application home: pool versions, calibration, session index (sqlite)
  outdir/        # Output folder: logs, derived files, lock
  media/         # ffmpeg canonicalize, probe
  mcp_api/       # tool definitions
  web/           # Board view pages, event stream
tests/           # incl. import-linter contract test
```

```text
<application home>/
  prices.yaml
  pools/<version>/   personas.jsonl  models.json  assignment.json
  display/           names.json  portraits/
  state.db           # calibration status, session index

<output folder>/
  session.json       # purpose, project label, Pool version
  board/             # snapshot: reviewers.jsonl (cards, attributes, Model), models.json, reviewer-list.txt
  clips/<clip_id>.mp4
  tests/<nnn>-<slug>/
    test.json        # name, description, question, answers, Clip IDs, known answer
    requests.jsonl  responses.jsonl  timeline.jsonl      # truth
    trials.csv  votes.txt  summary.md  replay.html       # derived
  dataset/           votes.csv  tests.csv  reviewers.csv  codebook.md   # derived
  manifest.json      # derived
  display/           # optional names and portraits for replay; never read by the Dataset builder
```

```mermaid
erDiagram
  POOL_VERSION ||--o{ REVIEWER : contains
  MODEL ||--o{ REVIEWER : plays
  BOARD }o--o{ REVIEWER : lists
  SESSION ||--|| BOARD : uses
  SESSION ||--o{ TEST : runs
  TEST }o--o{ CLIP : "shows 1..2"
  TEST ||--o{ TRIAL : plans
  REVIEWER ||--o{ TRIAL : answers
  TRIAL ||--o{ ATTEMPT : "dispatched as"
```

## Capability → Architecture Map

| Capability / Area | Lives in | Governed by |
| --- | --- | --- |
| Launch, tools, one Test at a time (FR-1–3) | `serve`, `mcp_api`, `services/tests` | AD-2, AD-14 |
| Pool, fixed Models, versions (FR-4–6) | `core`, `services/pool`, `home` | AD-9, AD-11 |
| Names and portraits (FR-8) | `core/display`, `web` | AD-8, AD-15 |
| Reviewer list, Boards and Sessions (FR-9, 10) | `core/boards`, `services/boards`, `services/sessions` | AD-3, AD-10 |
| Indistinguishable checks (FR-15a) | `core/render`, `core/display` | AD-8 |
| Submit, Clips (FR-11, 12) | `services/tests`, `media` | AD-8, AD-12 |
| Cost reporting (FR-13) | `core/cost`, `core/tally`, `engine` | AD-13 |
| Trials, Votes, failures (FR-14–16) | `core/render`, `core/validate`, `engine`, `models` | AD-5–AD-8 |
| Result, Record, Dataset, manifest (FR-17–20) | `core/tally`, `services/records`, `outdir` | AD-4, AD-6 |
| Board view (FR-21–23) | `web` | AD-15 |
| Calibration, stability, Model benchmark (FR-24–27) | `core/calibration`, `services/calibration` | AD-7, AD-9, AD-12 |

## Deferred

- **The canonical ffmpeg profile and per-Model media limits:** set when Models are onboarded; must keep a Clip pair under the inline size limit and still pass calibration.
- **Exact tool argument and result schemas:** owned by `mcp_api`; bound by the tool names and error convention above.
- **Layout of `state.db`:** owned by `home`.
- **Exact Model IDs and upstream pins for the four families:** set when the Pool is built; changed only by a new Pool version.
- **Batch or cheaper asynchronous provider modes:** the port allows them; build when cost demands.
- **Direct provider adapters (for frame-rate control):** a new adapter behind the same port if calibration shows OpenRouter's default sampling misses cues.
- **Authentication on the local port:** loopback only for now; revisit if the server is ever reached from another machine.
- **Packaging, licence, CI:** decided at release.
