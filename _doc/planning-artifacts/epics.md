---
stepsCompleted: [1, 2, 3, 4]
inputDocuments:
  - _doc/planning-artifacts/prds/prd-review-consortium-2026-12-05/prd.md
  - _doc/planning-artifacts/prds/prd-review-consortium-2026-12-05/addendum.md
  - _doc/planning-artifacts/architecture/architecture-review-consortium-2026-12-05/ARCHITECTURE-SPINE.md
---

# review-consortium - Epic Breakdown

## Overview

This document breaks the PRD of 2026-12-05 (the MCP server) and its architecture spine into epics and stories. The repository is a clean slate: Story 1.1 creates the project. The earlier command-line version is on branch `archive/cli-v1` and may be read for reference (PRD addendum A1), never copied wholesale.

Written in one pass on 2026-12-05 after Kamal said to proceed; the epic list was not reviewed separately before the stories were written.

## Requirements Inventory

### Functional Requirements

FR-1: One command starts the application; it reports the MCP address and the Board view address; with no API key it works with the Fake model only.
FR-2: MCP tools cover the Pool, the Reviewer list, Sessions, Boards and Tests; every refusal has a stable reason code and a fix.
FR-2a: Agents only. Every operation is an MCP tool; the default Pool is built on first launch; the Board view changes nothing.
FR-3: One Test at a time per Session; starting returns at once; an interrupted Test resumes without repeating completed Trials.
FR-4: The Pool is generated from a seed and a quota plan: 512 Personas, 8 per Big Five × NARS combination, four age bands of 128.
FR-5: Each Reviewer has one fixed Model, assigned automatically and evenly: four families, 128 each.
FR-6: Pool versions are immutable; every Session, Record and Dataset row carries the version.
FR-7: Removed.
FR-8: Display names and portraits appear only in the Board view.
FR-9: The agent gets the Reviewer list as a text file and adds or removes Reviewers by ID until the first Test; a ready-made balanced 64 is marked; calibration never blocks adding.
FR-10: Opening a Session takes the Output folder, a project label and a purpose (`study` or `poll`).
FR-11: A Test carries a name, a description, one or two Clip locations, a question, two answer labels, and optionally repeats and cues; name and description never reach a Model.
FR-12: Clips are re-encoded, stripped of metadata, stored under a random Clip ID and copied into the Record.
FR-13: No cost limit; actual cost is reported per Test, per Model, in progress and per Session; an optional estimate spends nothing.
FR-14: Every Trial is fresh and independent; two Clips are shown in both orders.
FR-15: Every Trial asks for a Description, a Vote and a Comment in one fixed format.
FR-15a: Reviewers cannot tell a Calibration test from any other Test.
FR-16: Any failed try is retried up to 2 more times (3 in all), then the Trial closes with the reason of its last try.
FR-17: The result gives tallies, every Reviewer's Description, Vote, Comment and calibration status, failure counts, cost, duration, Pool version and the Record path.
FR-18: Each Test has a Record folder: Clips, Trial table, votes text, timeline, raw log, summary, replay page.
FR-19: The Output folder holds a cumulative Dataset: votes, tests, reviewers, codebook.
FR-20: The Output folder has a reporting manifest.
FR-21: The Board view shows a running Test live.
FR-22: Any finished Test can be replayed, with or without the server.
FR-23: For a Calibration test the Board view shows the correct answer and who was right.
FR-24: A Test may declare its correct answer and cue to the server; only known-answer Votes decide pass or fail; calibration Clips are refused in `study` Tests.
FR-25: Calibration status per Model and cue is kept per Pool version and reported.
FR-26: A Test can be repeated; the result reports each Reviewer's consistency and position bias.
FR-27: An agent can benchmark any list of candidate Models, paid or free-tier, on the calibration Clips and get one comparison table of accuracy, consistency, failures, cost and time.

### NonFunctional Requirements

NFR-1: No shared context between Trials or Reviewers.
NFR-2: Blind by design: no condition, Test name, description or file name reaches a Model.
NFR-3: Pool version, settings, prompts and seeds are pinned and recorded; all randomness derives from recorded seeds.
NFR-4: Cost is reported, never limited.
NFR-5: A stopped server resumes an unfinished Test from the Output folder.
NFR-6: Local-first, no telemetry; Clips leave the machine only for the Model providers, named at Test start.
NFR-7: A Board of 64 with two Clips finishes within 10 minutes.
NFR-8: The codebook states the unit of analysis; the tool does no statistics beyond tallies.
NFR-9: Everything runs end to end with the Fake model and no network.

### Additional Requirements

From the architecture spine:

- AD-1: dependency direction enforced by import-linter contracts run in pytest.
- AD-2: one process on the loopback address; MCP at `/mcp`, Board view at `/`, live events by server-sent events; `serve` is the only command.
- AD-3: application home and Output folder are separate; the Output folder is self-contained.
- AD-4: per Test, `requests.jsonl`, `responses.jsonl` and `timeline.jsonl` are the truth; every other file is derived and rebuildable byte-identically; one writer per Session.
- AD-5: Trial states `planned → sent → valid | invalid | refused | failed`; at most 3 attempts.
- AD-6: log before state.
- AD-7: one engine and one `Model` port (`fake`, `openrouter`).
- AD-8: `core.render` works from an allow-list; `core.display` is never imported by render, engine or models.
- AD-9: Pool version named by content hash.
- AD-10: the Board is an explicit list; one renderer for the Reviewer list.
- AD-11: derived seeds.
- AD-12: Clip ID from a per-Session secret; calibration Clip registry.
- AD-13: one cost record in the timeline; offline estimate function.
- AD-14: Tests are background jobs; one live Session per Output folder.
- AD-15: the Board view only reads; `replay.html` opens from disk.
- Stack: Python ≥ 3.12, uv, `mcp` SDK 2.3, Starlette, uvicorn, Pydantic, `openai` client, stdlib sqlite3, ffmpeg, pytest, ruff, import-linter. No starter template: Story 1.1 creates the package layout in the spine.

### UX Design Requirements

No UX document exists. The Board view follows Kamal's sketch and the mock-up at https://claude.ai/artifact/BBHqL4s95vPgfexZM8vgN8 :

UX-1: Tests listed in a left column; the Clip or Clips playing; a bar showing how many voted and how; Reviewers as seats in pairs with aisles. White background.
UX-2: A seat shows the Reviewer's portrait or ID, the Model that plays it, and its current state at all times: waiting, processing, retrying (2 of 3, 3 of 3), voted (with the Vote), or no answer (with the reason).
UX-5: A log panel at the bottom of the page lists the Test's events as lines, live and in replay.
UX-3: Two Clips are labelled A and B and play together; a Vote counts for the Clip, not the side.
UX-4: Selecting a seat shows attributes, Description and Comment.

### FR Coverage Map

FR-1: Epic 1 - launch
FR-2: Epics 1, 2, 3, 4 - tools arrive with the capability they serve
FR-2a: Epic 1 - agents only, first-launch Pool
FR-3: Epic 2 - one Test at a time, resume
FR-4: Epic 1 - Pool generation
FR-5: Epic 1 (assignment), Epic 4 (real Models)
FR-6: Epic 1 - Pool versions
FR-8: Epic 5 - names and portraits
FR-9: Epic 1 (list), Epic 2 (Board)
FR-10: Epic 2 - Sessions
FR-11: Epic 2 - submit a Test
FR-12: Epic 2 - Clip handling
FR-13: Epic 4 - cost reporting
FR-14: Epic 2 - independent, counterbalanced Trials
FR-15: Epic 2 - Description, Vote, Comment
FR-15a: Epic 2 (one request shape), Epic 6 (proved for calibration)
FR-16: Epic 2 (three tries), Epic 4 (provider failures)
FR-17: Epic 2 - result
FR-18: Epic 2 - Record
FR-19: Epic 3 - Dataset
FR-20: Epic 3 - manifest
FR-21: Epic 5 - live view
FR-22: Epic 5 - replay
FR-23: Epic 6 - known-answer display
FR-24: Epic 6 - Calibration tests
FR-25: Epic 6 - calibration status
FR-26: Epic 6 - stability check
FR-27: Epic 6 - Model benchmark

## Epic List

### Epic 1: A server with a Pool to choose from
An agent can connect to the running server, read what the Pool is, and get the list of all 512 Reviewers.
**FRs covered:** FR-1, FR-2, FR-2a, FR-4, FR-5, FR-6, FR-9 (list)

### Epic 2: Run a Test and get the record
An agent can open a Session, build a Board, send a Test on one or two Clips, and get back every Vote with its record on disk, using the Fake model, at no cost.
**FRs covered:** FR-3, FR-9 (Board), FR-10, FR-11, FR-12, FR-14, FR-15, FR-15a, FR-16, FR-17, FR-18

### Epic 3: A dataset a paper can use
An Output folder holds one cumulative dataset and a manifest across all its Tests.
**FRs covered:** FR-19, FR-20

### Epic 4: Real Models
The same Tests run on real video Models through OpenRouter, and every result says what it cost.
**FRs covered:** FR-5 (real Models), FR-13, FR-16 (provider failures)

### Epic 5: Watch the Board
Kamal can watch a Test live and replay any finished Test, without operating anything.
**FRs covered:** FR-8, FR-21, FR-22

### Epic 6: Calibration
An agent can check what each Model perceives, without the Reviewers knowing, and every result carries that evidence.
**FRs covered:** FR-15a, FR-23, FR-24, FR-25, FR-26, FR-27

Running the OLAF study itself is not an epic here: it is a calling agent's work and the tool holds no OLAF code.

## Epic 1: A server with a Pool to choose from

An agent can connect to the running server, read what the Pool is, and get the list of all 512 Reviewers.

### Story 1.1: Launch the server

As a calling agent,
I want a running server I can connect to over MCP,
So that I have somewhere to send work.

**Acceptance Criteria:**

**Given** a clean machine with Python, uv and ffmpeg
**When** I install the package and run `consortium serve`
**Then** one process starts on the loopback address, prints the MCP address (`/mcp`) and the Board view address (`/`), and the Board view shows a placeholder page

**Given** the running server
**When** an MCP client connects and lists tools
**Then** it finds `describe_pool`, which answers that no Pool exists yet or describes the one that does

**Given** any tool call that is refused
**When** the error is returned
**Then** it has the shape `{code, message, fix}` with a snake_case code

**Given** the repository
**When** the tests run
**Then** import-linter contracts for AD-1 and the `core.display` ban of AD-8 run as a pytest test and pass, and ruff is clean

**Given** no `OPENROUTER_API_KEY`
**When** the server starts
**Then** it starts normally and says only the Fake model is available

**Given** a `.env` file in the working directory
**When** the server starts
**Then** it loads `OPENROUTER_API_KEY` from it unless the variable is already set, and never prints or stores the key

### Story 1.2: Generate the Personas

As a calling agent,
I want the 512 Personas generated the same way every time,
So that everyone works from the same Reviewers.

**Acceptance Criteria:**

**Given** the built-in seed and quota plan
**When** the Personas are generated
**Then** there are 512: 8 for each of the 32 Big Five profiles × 2 NARS bands
**And** each of the four age bands (8 to 12, 13 to 17, 18 to 35, 36 to 60) has 128, and gender, cultural region and robot experience are balanced to the plan

**Given** the same seed and plan
**When** generation runs twice
**Then** the Persona cards are byte-identical

**Given** a Persona aged 8 to 12
**When** its card is rendered
**Then** it uses the child wording, and every other band uses the adult wording
**And** the wording file is part of the package and marked as needing Kamal's approval before the first real Pool is published

**Given** the 16 Personas of one Big Five profile
**When** I compare them
**Then** each is a separate person with its own age, gender, region and experience; 8 are at ease with robots and 8 uneasy; there are no matched pairs (changed 2026-12-05)

### Story 1.3: Assign Models and publish a Pool version

As a calling agent,
I want every Reviewer bound to one Model under a fixed version,
So that results can always be tied to who answered.

**Acceptance Criteria:**

**Given** a Model list of four entries (for now four Fake models standing in for the four families)
**When** the Pool is built
**Then** each Model gets 128 Reviewers: 2 for every Big Five × NARS combination
**And** Reviewers are numbered `r001` to `r512`

**Given** a built Pool
**When** it is published
**Then** it is stored in the application home under a version named by the first 12 hex digits of the SHA-256 of its canonical content, including the marked ready-made balanced set of 64
**And** a published version's files are never changed

**Given** the `build_pool` tool
**When** an agent calls it with the same inputs as an existing version
**Then** it returns that version and changes nothing; with different inputs it publishes a new version and logs the build

**Given** a first launch with an empty application home
**When** the server starts
**Then** the default Pool is built and published before the server accepts calls

**Given** a Model ID that is an alias (`~…` or `openrouter/…`)
**When** a Pool is published with it
**Then** it is refused

### Story 1.4: Describe the Pool and get the Reviewer list

As a calling agent,
I want the whole Pool as one text file,
So that I can choose Reviewers for my context.

**Acceptance Criteria:**

**Given** a published Pool
**When** I call `get_reviewer_list`
**Then** I get the path of a text file and its content: one line per Reviewer with ID, age band, gender, region, robot experience, Big Five profile, NARS band, Model, and a mark for the ready-made 64
**And** the file is identical for the same Pool version

**Given** a published Pool
**When** I call `describe_pool`
**Then** I get the version, the size, the attributes and their levels, and per Model the count of Reviewers and their spread across attributes

**Given** the list
**When** I read it
**Then** it contains no display name and no portrait reference

## Epic 2: Run a Test and get the record

An agent can open a Session, build a Board, send a Test on one or two Clips, and get back every Vote with its record on disk, using the Fake model, at no cost.

### Story 2.1: Open a Session and build a Board

As a calling agent,
I want to open a Session on a folder and add Reviewers to its Board,
So that I decide who reviews and where results go.

**Acceptance Criteria:**

**Given** an empty or new folder
**When** I call `open_session` with the folder, a project label and a purpose (`study` or `poll`)
**Then** I get a Session ID, `session.json` is written, and the folder is locked to this Session

**Given** an open Session
**When** I call `add_reviewers` or `remove_reviewers` with IDs
**Then** the Board changes and the response gives its size and its balance across Models and Persona attributes
**And** an unknown ID or a duplicate is refused, naming it

**Given** a folder that already holds a Session
**When** I open it again
**Then** it continues with its existing Board and Pool version; if a live Session holds it, or the Pool version differs, the call is refused

**Given** `close_session`
**When** I call it
**Then** the lock is released and nothing else changes

### Story 2.2: Take in Clips

As a calling agent,
I want my Clip files taken in safely,
So that nothing about their origin reaches a Reviewer.

**Acceptance Criteria:**

**Given** a path to a video file
**When** it is taken in for a Test
**Then** it is re-encoded with ffmpeg to the one standard profile with all metadata stripped and stored as `clips/<clip_id>.mp4` in the Output folder

**Given** the same source file sent twice in a Session
**When** it is taken in
**Then** it gets the same Clip ID; in another Session it gets a different one

**Given** a missing file, a file that is not a video, or a Clip beyond a Model's declared limits
**When** it is submitted
**Then** the Test is refused with the reason and nothing is sent

### Story 2.3: Plan and render the Trials of a Test

As a calling agent,
I want my Test turned into independent requests,
So that every Reviewer answers alone and unprompted.

**Acceptance Criteria:**

**Given** a Test with a name, a description, one or two Clips, a question and two answer labels
**When** `start_test` is called
**Then** the Board is snapshotted into `board/` and frozen, `test.json` is written under `tests/<nnn>-<slug>/`, and a Test ID is returned at once

**Given** one Clip
**When** Trials are planned
**Then** there is one Trial per Reviewer per repeat, and the answers default to Yes and No

**Given** two Clips
**When** Trials are planned
**Then** each Reviewer gets both orders as separate Trials per repeat

**Given** no repeat count
**When** Trials are planned
**Then** repeats are 1 in a `poll` Session and 2 in a `study` Session

**Given** any Trial
**When** its request is rendered
**Then** it is built from exactly the Persona card, the one briefing, the question, the two answer labels and the Clip IDs in order, and asks for a Description, a Vote and a Comment in the one response format
**And** the Test name, the description, source paths and the Session purpose appear nowhere in it

**Given** a Test without exactly two answers, or a second Test while one is running
**When** it is submitted
**Then** it is refused

### Story 2.4: Dispatch with the Fake model

As a calling agent,
I want the Trials actually asked and logged,
So that a Test produces Votes.

**Acceptance Criteria:**

**Given** planned Trials on a Board of Fake-model Reviewers
**When** the engine dispatches
**Then** every attempt's start and end are events in `timeline.jsonl` with the attempt number and, on failure, the reason
**And** each request is appended to `requests.jsonl` before its `sent` event, and each response to `responses.jsonl` before its terminal event, with all writes done by the Session's one writer

**Given** a response
**When** it is validated
**Then** a well-formed one makes the Trial `valid`; a malformed, refused or errored one leads to another attempt

**Given** a Trial whose attempts keep failing
**When** the third attempt fails
**Then** the Trial closes as `invalid`, `refused` or `failed` by its last attempt, and no fourth is sent
**And** each retry is a fresh identical request with a new recorded seed

**Given** the Fake model
**When** it is configured for tests
**Then** it can be told to answer, to answer badly, to refuse or to error, per attempt, with no network

### Story 2.5: Follow a Test and collect the result

As a calling agent,
I want to follow progress and collect the result,
So that I can use the Board's judgement.

**Acceptance Criteria:**

**Given** a running Test
**When** I call `test_status`
**Then** I get counts by Trial state and the number retried, at once, and each Reviewer's current state (waiting, processing, retrying n of 3, voted, no answer)

**Given** a finished Test
**When** I call `test_result`
**Then** I get the tally overall and by Model, attitude band and age band; every Reviewer's Description, Vote and Comment; counts of invalid, refused and failed Trials per Model and per Persona attribute; duration; Pool version; and the Record path
**And** for two Clips the tally counts Votes for the Clip, with position reported separately

**Given** a `poll` Session
**When** the result is returned
**Then** it states that it is not research evidence

**Given** `list_tests`
**When** I call it
**Then** I get each Test's name, state and Record path

### Story 2.6: Write the Record

As Kamal,
I want each Test's folder to hold everything in plain files,
So that I can read it without the tool.

**Acceptance Criteria:**

**Given** a finished Test
**When** its Record is written
**Then** the folder holds `trials.csv` (one row per Trial: Reviewer, attributes, Model, Vote, position, status, time), `votes.txt` (every Reviewer's Description, Vote and Comment) and `summary.md`

**Given** the three logs and the Board snapshot
**When** the derived files are deleted and rebuilt
**Then** they are byte-identical

**Given** every number in `test_result`
**When** it is recomputed from the Record's files
**Then** it matches

### Story 2.7: Resume after a stop

As a calling agent,
I want an interrupted Test to finish,
So that a crash does not lose work.

**Acceptance Criteria:**

**Given** a server stopped mid-Test
**When** it starts again
**Then** it rebuilds the Test's state from `timeline.jsonl` and continues without repeating any Trial that reached a terminal state

**Given** an attempt that was `sent` with no response when the server stopped
**When** the Test resumes
**Then** the Trial is asked again as a new attempt, and the lost attempt does not count towards the 3

## Epic 3: A dataset a paper can use

An Output folder holds one cumulative dataset and a manifest across all its Tests.

### Story 3.1: Cumulative Dataset

As Kamal,
I want one set of tables across all Tests in a folder,
So that figures and supplementary data come from one place.

**Acceptance Criteria:**

**Given** an Output folder with finished Tests
**When** a Test ends
**Then** `dataset/votes.csv`, `dataset/tests.csv`, `dataset/reviewers.csv` and `dataset/codebook.md` are updated

**Given** the Records
**When** the Dataset is rebuilt from them
**Then** it is byte-identical

**Given** the Dataset
**When** it is searched
**Then** it contains no API key, display name, portrait or source file path

**Given** the codebook
**When** I read it
**Then** every column is explained, and it states that Reviewers sharing a Model are not independent and names Reviewer, Model and Clip as crossed factors

### Story 3.2: Reporting manifest

As Kamal,
I want a manifest of how the data was produced,
So that the methods section can be written from it.

**Acceptance Criteria:**

**Given** an Output folder
**When** a Test ends
**Then** `manifest.json` lists the Models with versions and settings, the provider that served each call, dates, the exact briefing and response format, the Pool version, the Board, and counts per Test

**Given** the manifest
**When** it is rebuilt from the logs
**Then** it is byte-identical

## Epic 4: Real Models

The same Tests run on real video Models through OpenRouter, and every result says what it cost.

### Story 4.1: OpenRouter adapter

As a calling agent,
I want Reviewers played by real video Models,
So that the Votes mean something.

**Acceptance Criteria:**

**Given** a Model with provider `openrouter`
**When** a Trial is asked
**Then** the Clips go inline as base64 `video_url` parts, the pinned settings are sent, and the request text is unchanged from what `core.render` produced

**Given** a pinned upstream provider
**When** the request is sent
**Then** it carries `provider: {order: [upstream], allow_fallbacks: false}`

**Given** a response
**When** it is returned
**Then** the result holds the raw text, usage, cost, and the provider and model that actually served it

**Given** an OpenRouter error
**When** it is categorised
**Then** moderation blocks and refusals are `refused`; 408, 429 and 5xx are `transient`; other errors are `fatal`, before or inside the stream

**Given** recorded responses
**When** the adapter's tests run
**Then** they need no network; a separate test marked `live` makes one real call when a key is present

### Story 4.2: Report what it cost

As a calling agent,
I want to know what each Test cost,
So that I can account for my spending.

**Acceptance Criteria:**

**Given** an attempt answered by a provider
**When** its terminal event is written
**Then** the event carries the cost the provider reported

**Given** a finished Test
**When** I call `test_result`
**Then** it gives the actual cost in USD, in total and per Model, retries included

**Given** a running Test
**When** I call `test_status`
**Then** it includes the cost so far

**Given** `list_tests` or `close_session`
**When** I call it
**Then** it gives the Session's total cost

**Given** an attempt with no reported cost
**When** costs are summed
**Then** it is counted at its offline estimate and flagged `estimated`

**Given** `estimate_test`
**When** I call it with a Test
**Then** I get the number of Trials, expected and worst-case cost (3 attempts per Trial) and expected time, and nothing is sent or stored

**Given** `trials.csv`, the Dataset and the manifest
**When** they are rebuilt
**Then** they carry cost per Trial, per Test and per Session, and no ceiling exists anywhere in the code

### Story 4.3: Concurrency and rate limits

As a calling agent,
I want a Test to finish quickly without tripping provider limits,
So that I get results in minutes.

**Acceptance Criteria:**

**Given** many Trials
**When** they are dispatched
**Then** concurrency is capped per upstream provider by a semaphore shared across Sessions

**Given** a rate limit or transient error
**When** the next attempt is made
**Then** it waits with backoff first, and counts as one of the 3 attempts

**Given** a Board of 64 and two Clips on the Fake model with realistic delays
**When** the Test runs
**Then** it finishes within 10 minutes

### Story 4.4: Publish the Pool with real Models

As a calling agent,
I want the Pool's four Model families to be real,
So that the standing Board is usable.

**Acceptance Criteria:**

**Given** the four candidate families (Gemini, Qwen, Xiaomi MiMo, Meta Muse)
**When** the Pool is built
**Then** each has an exact, non-alias Model ID, a pinned upstream provider, pinned settings and declared media limits, and a new Pool version is published

**Given** the standard ffmpeg profile
**When** two Clips of the longest supported length are encoded
**Then** together they fit the smallest inline limit among the four Models

**Given** `start_test`
**When** it returns
**Then** it names the providers that will receive the Clips

**Given** a Model that is no longer served
**When** a Test needs it
**Then** the Test is refused and names the Model

**Given** a key and one short Clip
**When** the live smoke test runs
**Then** one Reviewer per family returns a valid Description, Vote and Comment, and the cost is recorded

## Epic 5: Watch the Board

Kamal can watch a Test live and replay any finished Test, without operating anything.

### Story 5.1: Live view

As Kamal,
I want to watch a Test as it happens,
So that I can see the Board at work.

**Acceptance Criteria:**

**Given** the Board view at `/`
**When** I open it
**Then** I see the open Sessions' Tests in a left column, on a white background, with the running Test selected

**Given** a running Test
**When** I watch
**Then** its Clip plays, or its two Clips play together labelled A and B, with the question above
**And** a bar shows how many have voted and how many chose each answer
**And** each Reviewer is a seat showing its Model and its current state: waiting (grey), processing, retrying with the try number (2 of 3, 3 of 3), voted with its Vote, or no answer with the reason (invalid, refused, failed)
**And** when a Reviewer has several Trials (two orders, repeats), the seat shows how many are done and the state of the one in progress

**Given** the timeline
**When** an event is written
**Then** the page receives the same event by server-sent events within a second

**Given** the log panel at the bottom of the page
**When** events arrive
**Then** each appears as one line, newest last: time, Reviewer, Model, what happened (asked, voted, retry with the reason, no answer with the reason) and time taken
**And** the panel scrolls with new lines unless I have scrolled up, and never shows the API key

**Given** the page
**When** I inspect it
**Then** it has no control that changes data or starts work

### Story 5.2: Seat details, filter and grouping

As Kamal,
I want to look closer at who voted what,
So that I can understand a result.

**Acceptance Criteria:**

**Given** a seat
**When** I select it
**Then** I see the Reviewer's attributes, Model, Description and Comment

**Given** a selected seat
**When** I look at the log panel
**Then** it shows only that Reviewer's lines until I clear the selection

**Given** the seats
**When** I filter by Model or group by a Persona attribute
**Then** the seats and the bar follow the filter

### Story 5.3: Replay

As Kamal,
I want to replay any finished Test,
So that I can show it later.

**Acceptance Criteria:**

**Given** a finished Test
**When** I choose it in the Board view
**Then** it replays from its `timeline.jsonl` in the original order and timing, with pause and restart

**Given** a Record folder and no running server
**When** I open its `replay.html` from disk
**Then** the same replay plays, with the timeline embedded and Clips loaded by relative path, including the log panel

### Story 5.4: Names and portraits

As Kamal,
I want Reviewers shown with a face and a name where they have one,
So that the Board is easier to follow.

**Acceptance Criteria:**

**Given** display names and portraits in the application home
**When** a seat is drawn
**Then** it shows them; a Reviewer without them shows its ID

**Given** any request to a Model and any Dataset file
**When** they are searched
**Then** no display name or portrait appears

**Given** a Record's `replay.html`
**When** names and portraits are wanted offline
**Then** they are copied under the Output folder's `display/` only, which the Dataset builder never reads

## Epic 6: Calibration

An agent can check what each Model perceives, without the Reviewers knowing, and every result carries that evidence.

### Story 6.1: Calibration tests

As a calling agent,
I want to send a Test whose right answer I know,
So that I can check what Reviewers perceive.

**Acceptance Criteria:**

**Given** a Test that declares a correct answer and a cue
**When** its requests are rendered
**Then** they are byte-identical to those of the same Test without the declaration

**Given** a finished Calibration test
**When** `test_result` is returned
**Then** each Reviewer is marked right or wrong, with totals per Model

**Given** a Calibration test
**When** it starts
**Then** the source SHA-256 of each of its Clips is registered in the application home

**Given** a `study` Session
**When** an ordinary Test uses a registered calibration Clip
**Then** it is refused

### Story 6.2: Calibration status

As a calling agent,
I want to know which Models perceive which cues,
So that I can weigh or exclude Votes.

**Acceptance Criteria:**

**Given** Calibration tests for a cue on Clips with the cue and matched Clips without it
**When** status is computed
**Then** a Model passes that cue only if it is right on both kinds at or above the threshold; Descriptions are stored but not scored

**Given** the status
**When** I call `describe_pool` or `get_reviewer_list`
**Then** it is shown per Model and cue

**Given** a Test that names cues
**When** it starts
**Then** the response says which of the Board's Models passed, failed or were never checked, and no Reviewer is refused

**Given** a Test that names cues
**When** its Record and the Dataset are written
**Then** every Trial row carries its Reviewer's calibration status for those cues

**Given** a change of Model settings or Pool version
**When** status is read
**Then** earlier results are shown as out of date

### Story 6.3: Known-answer display

As Kamal,
I want to see who got a check right,
So that I can judge the Board by eye.

**Acceptance Criteria:**

**Given** a Calibration test in the Board view, live or replayed
**When** I watch it
**Then** the correct answer is shown, each seat is marked right or wrong, and selecting a seat shows its Description

### Story 6.4: Stability check

As a calling agent,
I want to know how consistent Reviewers are,
So that I can judge how much one Vote is worth.

**Acceptance Criteria:**

**Given** a Test with repeats, or the same Test run again in a Session
**When** the result is returned
**Then** it reports, per Reviewer and per Model, how often the same Vote was given

**Given** a two-Clip Test
**When** the result is returned
**Then** it reports how often a Reviewer's Vote followed the position instead of the Clip

### Story 6.5: Model benchmark

As a calling agent,
I want to compare candidate Models, paid and free-tier, on the same calibration Clips,
So that the Pool's Models are chosen on evidence and cost.

**Acceptance Criteria:**

**Given** a list of candidate Model IDs with optional pinned upstream providers, and a set of calibration Clips with their correct answers and cues
**When** I call `benchmark_models`
**Then** each candidate is asked through the ordinary request, with the same small fixed set of Personas for every candidate, as a background job that returns at once

**Given** a finished benchmark
**When** I collect it
**Then** I get one table with a row per candidate: share right per cue on Clips with the cue and on matched Clips without it, consistency across repeats, share of failed tries, cost per Trial and time per Trial
**And** the table and each Test's Record are written to the Output folder

**Given** a candidate that is not in the Pool, is free-tier, or is rate limited
**When** the benchmark runs
**Then** it is still asked; rate limits follow the 3-tries rule and show up in its failed share, and its cost is reported as charged, zero included

**Given** a candidate ID that is an alias or does not accept video
**When** the benchmark is requested
**Then** that candidate is refused by name and the others run

**Given** the benchmark result
**When** I read it
**Then** it recommends nothing: choosing Models and publishing a new Pool version is a separate call

**Note:** run this before Story 4.4 pins the Pool's four Models. It needs Stories 4.1, 4.2 and 6.1.

