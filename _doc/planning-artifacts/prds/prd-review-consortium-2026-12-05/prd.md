---
title: "PRD: Review Consortium (MCP server)"
status: final
created: 2026-12-05
updated: 2026-12-05
supersedes: _doc/planning-artifacts/prds/prd-review-consortium-2026-10-02/prd.md
---

# PRD: Review Consortium

## 0. Document Purpose

This PRD restarts Review Consortium from a clean slate. It replaces the PRD of 2026-10-02, which described a command-line tool driven by Study files. That code is kept on the branch `archive/cli-v1`; none of it is assumed here.

It is written for Kamal, the builder and sole operator, and for the architecture and epics work that follows. Decisions are logged in `.memlog.md`. Technical detail that belongs to architecture is in `addendum.md`.

Terms in §3 are used exactly as defined. FRs are numbered globally and restart at FR-1; they do not match the old PRD's numbers. Every inference Kamal has not confirmed is tagged `[ASSUMPTION]` and indexed in §11.

## 1. Vision

Review Consortium is a local application that gives any AI agent a review board to consult. The agent hands over one or two video Clips and a question with two answers. A Board of persona-conditioned AI Reviewers watches the Clips and votes. The agent gets back every vote with its comment, and the full record is written to a folder the agent chose.

The application is launched once and then driven entirely by the calling agent through MCP (Model Context Protocol). Only agents operate it. Kamal does nothing beyond starting the application: every action, including building the Pool and running its checks, is an MCP tool. A person watches: a Board view shows the Clips playing and each Reviewer voting, live and as a replay.

The Reviewers come from one standing Pool of 512, each a fixed pairing of a Persona and a Model. The calling agent reads the list of all 512 and adds the ones it wants to its Board, to suit its context: children only, for example, or a balanced cross-section.

Reviewers are never told why they are being asked. A Test that checks their perception against a known answer looks exactly like a Test that asks for their judgement.

Two uses share the same application:

- **Research.** The first is the OLAF "aliveness" study (an HRI robot paper). A fixed study-runner script calls the server; the records it produces are the paper's dataset.
- **Design feedback.** Agents in other projects ask the Board quick questions while they build.

The tool contains no OLAF code. The value it must protect is that a methods reviewer can check what was asked, who answered, with which Model, and what came back.

## 2. Target User

### 2.1 Jobs To Be Done

- **Calling agent:** get a judgement on Clips from a defined group of Reviewers, with cost known before spending, without learning the tool's internals.
- **Kamal, watching:** see a Test happen, replay it later, and trust that the folder holds everything, without operating anything.
- **Kamal, writing the paper:** take figures and supplementary data from one dataset, and show evidence that the Reviewers can perceive what they are asked about.

### 2.2 Non-Users (v1)

- Teams that need a hosted, multi-user service.
- Anyone collecting human ratings with this tool.
- People who want to run a Test by hand without an agent.

### 2.3 Key User Journeys

- **UJ-1. The OLAF study-runner compares two Clips.** Kamal starts the application. His study-runner agent opens a Session with the folder `olaf/rest-pilot/`. It fetches the Reviewer list, a text file describing all 512, and adds 64 Reviewers to the Board by ID. It sends a Test: name "blink vs no blink", two Clip paths, question "Which robot seems more alive?". Kamal watches the Board view: both Clips play, seats turn to A or B one by one. Four minutes later the agent collects the result. The folder now holds the Clips, a vote table, each Reviewer's comment, the raw log and a replay page.
  - **Edge case:** a Clip file is missing. The server refuses the Test and sends nothing.
- **UJ-2. An agent calibrates the Board before it is trusted.** Calibration Clips exist in a folder: a blink and a matched no-blink Clip, and so on per cue. An agent sends them as ordinary-looking Tests and tells the server, not the Reviewers, the correct answers. The Reviewers get the same request they always get: describe the Clip, vote, give a reason. The Board view shows what each said it saw and marks each right or wrong. One Model reports a blink in the no-blink Clip and is marked as failing that cue.
- **UJ-3. A design agent in another project asks a quick question.** While tuning a robot's idle motion, an agent opens a Session, adds 16 adult Reviewers from the list, sends one Clip and asks "Does the robot look switched on?". It reads the tally and the comments, and continues its work. The result is marked as a design poll.

## 3. Glossary

- **Pool:** the standing, versioned set of 512 Reviewers.
- **Reviewer list:** a text file describing every Reviewer in the Pool, for the calling agent to choose from.
- **Reviewer:** one Persona bound to one Model. The binding is fixed when the Pool is built.
- **Persona:** a synthetic rater profile: Big Five profile, attitude-to-robots band (NARS), age band, gender, cultural region, robot experience.
- **Persona card:** the short text description of a Persona given to the Model. Cards for Reviewers aged 8 to 12 are worded for a child.
- **Model:** a pinned vision-language model that accepts video with audio, reached through OpenRouter, with its settings.
- **Board:** the Reviewers a calling agent has added to its Session, by ID.
- **Session:** one working period of one calling agent: one Board, one output folder, and a sequence of Tests.
- **Output folder:** the directory the calling agent names. Everything a Session produces is written there.
- **Clip:** a video file with audio, re-encoded and stored under an anonymized Clip ID.
- **Test:** one question put to the Board about one or two Clips. It has a name, a description, the Clips, the question and exactly two answers.
- **Calibration test:** a Test whose correct answer the caller declares to the server, used to check what Models and Reviewers can perceive. Reviewers cannot tell it from any other Test.
- **Trial:** one fresh, independent request to a Model for one Reviewer: Persona card, briefing, the Clip or ordered pair, and the question.
- **Vote:** a Reviewer's answer to a Test, one of the two answers.
- **Description:** what the Reviewer says it saw and heard, one or two sentences, given before its Vote in every Trial.
- **Comment:** the Reviewer's reason for its Vote, one or two sentences.
- **Record:** the folder written for one Test: Clips, Votes, Comments, timeline, raw log, summary and replay page.
- **Dataset:** the cumulative tables across all Tests in an Output folder.
- **Board view:** the local web page showing a Test live or as a replay.
- **Fake model:** a built-in Model that returns synthetic answers at no cost.

## 4. Features

### 4.1 The server

**Description:** The application is one local process. It exposes MCP tools to calling agents and serves the Board view. There is no other way to run a Test. Realizes UJ-1, UJ-3.

#### FR-1: Launch
One command starts the application. It reports the address agents connect to and the address of the Board view.

**Consequences (testable):**
- With no API key set, the server starts and works with the Fake model only.
- The API key is read from an environment variable and never written to any file.

#### FR-2: MCP tools
The server offers tools to: describe the Pool; get the Reviewer list; open and close a Session; add Reviewers to its Board and remove them; estimate, start, follow and collect a Test; and list past Tests in a Session.

**Consequences (testable):**
- An agent that has never seen the tool can run a Test using only the tool descriptions.
- Every refusal returns a stable reason code and a sentence saying what to change.

#### FR-2a: Agents only
Every operation the application supports is an MCP tool. There is no command, file to edit or button for a person, apart from starting the application with its API key.

**Consequences (testable):**
- Building the Pool and publishing a Pool version are MCP tools.
- On first launch with no Pool, the server builds the default Pool from its built-in seed and plan, so an agent can start at once.
- The Board view has no control that changes data or starts work.
- The API key is set only at launch.

#### FR-3: One Test at a time
A Session runs one Test at a time. Starting a Test returns at once with a Test ID; the agent follows progress and collects the result later.

**Consequences (testable):**
- A second Test in the same Session is refused while one is running.
- If the server stops mid-Test, restarting it finishes that Test without repeating completed Trials.

### 4.2 The Pool

**Description:** The Reviewers exist before any agent calls. They are generated once from a seeded plan, checked, and published as a version. Realizes UJ-1, UJ-2.

#### FR-4: Generate the Pool
The Pool is generated from a seed and a quota plan: 512 Personas: 8 for each of the 64 combinations of Big Five profile and NARS band, with age band (8 to 12, 13 to 17, 18 to 35, 36 to 60; 128 Reviewers each), gender, cultural region and robot experience balanced across the Pool.

**Consequences (testable):**
- The same seed and plan produce byte-identical Persona cards.
- Counts per attribute level match the plan.

#### FR-5: One fixed Model per Reviewer
Each Persona is assigned one Model when the Pool is built, balanced so that each Model plays every personality profile and attitude band equally often. The assignment is automatic. The Pool starts from four candidate Model families (Gemini, Qwen, Xiaomi MiMo, Meta Muse; 128 Reviewers each); a family that fails calibration is replaced or dropped in a new Pool version.

**Consequences (testable):**
- A Reviewer's Model never changes within a Pool version.
- The Pool description reports, per Model, the count of Reviewers and their spread across attributes.

#### FR-6: Pool versions
The Pool is published under a version covering its Persona cards, card wording, Models and pinned settings. Any change produces a new version.

**Consequences (testable):**
- Every Session, Record and Dataset row carries the Pool version.
- When a Model is no longer served, a Test that needs it is refused and names the Model, until a new version is published.

#### FR-7: (removed)
The persona check by questionnaire was removed on 2026-12-05. A Reviewer's attitude and personality are set by its Persona card; whether they matter shows in the Votes.

#### FR-8: Names and portraits for display
A Reviewer may have a display name and a portrait, shown only in the Board view.

**Consequences (testable):**
- No request to a Model and no Dataset file contains a name or portrait.
- A Reviewer without a portrait is shown with its ID.

### 4.3 Boards and Sessions

**Description:** The calling agent decides who reviews and where the results go. Realizes UJ-1, UJ-3.

#### FR-9: Reviewer list and Board
An agent can get the Reviewer list: one text file with every Reviewer's ID, Persona attributes, Model and calibration status. It then adds Reviewers to its Session's Board by ID, and may remove them, until the first Test.

**Consequences (testable):**
- The list is plain text an agent can read in one pass, and is the same for the same Pool version.
- Every Reviewer is a separate person. There are no matched pairs (decided 2026-12-05): attitude to robots is balanced across the Pool and within each Big Five profile, not by pairing.
- Adding an unknown ID or the same Reviewer twice is refused.
- After each change the server reports the Board's size and its balance across Models and Persona attributes. An unbalanced Board is allowed.
- The Reviewer list marks a ready-made balanced set of 64, so an agent with no preference can add that set and stay comparable with others.
- A Reviewer whose Model failed calibration can still be added; it is reported, never refused.
- The Board is fixed from the Session's first Test onwards `[ASSUMPTION]`.

#### FR-10: Open a Session
Opening a Session takes: the Output folder, a label for the calling project, and a purpose (`study` or `poll`).

**Consequences (testable):**
- The Board's membership, the Pool version and every Model setting are written to the Output folder at the first Test and do not change after it.
- An Output folder that already holds a Session with a different Board or Pool version is refused; the same Board continues it.

### 4.4 Tests

**Description:** A Test is what the agent sends. The server turns it into independent Trials, one per Reviewer per presentation. Realizes UJ-1, UJ-3.

#### FR-11: Submit a Test
A Test carries: a name, a description, the location of one or two Clip files, the question, two answer labels, and optionally the number of repeats and the cues the question depends on. Repeats default to 1 in a `poll` Session and 2 in a `study` Session.

**Consequences (testable):**
- One Clip: the answers default to Yes and No. Two Clips: the answers are the two Clips.
- A question without exactly two answers, a missing file or a Clip beyond a Model's limits is refused before anything is sent.
- The name and description are stored in the Record and never sent to a Model. Only the question, the answer labels and the Clips are.

#### FR-12: Clip handling
Each Clip is re-encoded to one standard format with all metadata stripped, stored under a random Clip ID, and copied into the Record.

**Consequences (testable):**
- No source file name or path appears in any request to a Model.
- The same source file sent twice in a Session gets the same Clip ID.

#### FR-13: Cost is reported, not limited
There is no cost limit. Every Test reports what it cost, and an agent can ask for an estimate first if it wants one.

**Consequences (testable):**
- The result of every Test gives its actual cost in USD, in total and per Model, taken from what the provider charged for each try, retries included.
- Progress on a running Test includes the cost so far.
- Closing a Session, and listing its Tests, gives the Session's total cost.
- An optional estimate returns the number of Trials, the expected and worst-case cost and the expected time, and spends nothing.
- Starting a Test returns the providers that will receive the Clips and, when cues are named, which of the Board's Models passed calibration for them.
- A try whose cost the provider did not report is counted at its estimated cost and flagged.

#### FR-14: Independent, counterbalanced Trials
Every Trial is a fresh request with no memory of any other. With two Clips, each Reviewer sees the pair in both orders as separate Trials.

**Consequences (testable):**
- No request contains content from another Trial or another Reviewer.
- A Vote is recorded for the Clip chosen and the position it was shown in.

#### FR-15: Description, Vote and Comment
Every Trial asks for the same three things in a fixed response format: a one- or two-sentence Description of the Clip or Clips, a Vote, and a one- or two-sentence Comment.

**Consequences (testable):**
- An answer outside the format counts as a failed try (FR-16).
- Every Trial ends as exactly one of: valid, invalid, refused, failed.

#### FR-15a: Reviewers cannot tell a check from a review
A Reviewer's request is built the same way for every Test. Whether a Test is a Calibration test, what the correct answer is, the cue it checks, and whether the Session is a `study` or a `poll` are known to the server only.

**Consequences (testable):**
- Two Tests with the same Clips, question and answers produce byte-identical requests whether or not one declares a correct answer.
- No request contains the correct answer, the cue, the Session purpose, or any wording about being tested, screened or calibrated.

#### FR-16: Failure handling
When a Reviewer's try fails for any reason, the same Reviewer tries again, up to 2 more times: 3 tries in all. Only after the third failure is the Trial closed without a Vote.

**Consequences (testable):**
- A failed try is any of: an answer outside the format, a refusal by the Model, a rate limit, a timeout or another provider error.
- Each retry is a fresh, identical request with a new recorded seed; it does not mention the earlier try.
- Waiting on a rate limit backs off before the next try and uses one of the 3 tries `[ASSUMPTION: rate limits count as tries]`.
- A Trial that fails 3 times is closed with the reason of its last try: invalid, refused or failed.
- Every try is kept in the raw log with its reason, and the result reports how many Trials needed a retry.
- Retries are charged and counted in the Test's cost.
- Counts of invalid, refused and failed Trials are reported per Model and per Persona attribute in every result.

#### FR-17: Result
The result of a Test contains: the tally overall and by Model, attitude band and age band; every Reviewer's Description, Vote, Comment and calibration status for the Test's cues; counts of invalid, refused and failed Trials; cost and duration; the Pool version; and the path of the Record.

**Consequences (testable):**
- Every number in the result can be recomputed from the Record's files.
- A `poll` result states that it is not research evidence.

### 4.5 Records and the Dataset

**Description:** Everything is written to the Output folder as the Test runs, in plain files a person or script can read. Realizes UJ-1.

#### FR-18: Test record
Each Test gets its own folder holding: the Clips as shown; a table with one row per Trial (Reviewer, attributes, Model, Vote, position, status, time, cost, and whether the Reviewer's Model passed calibration for each cue the Test names); a text file with every Reviewer's Description, Vote and Comment; a timeline of events; the raw requests and responses; a summary; and a replay page.

**Consequences (testable):**
- The raw log is written before the state it describes, and is append-only.
- The Record alone is enough to replay the Test in the Board view without the server's own state.

#### FR-19: Dataset
The Output folder holds cumulative tables across its Tests: votes, tests, reviewers, and a codebook explaining every column. Every vote row carries the Reviewer's calibration status for the Test's cues, so the caller can exclude by its own rule.

**Consequences (testable):**
- The tables are updated when each Test ends and are identical if rebuilt from the Records.
- The Dataset contains no API key, no display name, no portrait and no source file path.

#### FR-20: Reporting manifest
Each Output folder has a manifest with what a methods section needs: Models, versions, the provider that actually served each call, settings, dates, exact prompts, Pool version, Board definition, counts and cost.

### 4.6 The Board view

**Description:** A local web page for watching. It never changes data. Layout follows Kamal's sketch: Tests listed on the left, the Clip or Clips playing, a bar showing how many have voted and how, the Reviewers as seats in pairs, and a log at the bottom. White background. Realizes UJ-1, UJ-2.

#### FR-21: Live view
While a Test runs, the page plays its Clips and shows each Reviewer's seat change from waiting to its Vote, with the Model that plays it.

**Consequences (testable):**
- Every seat shows the Reviewer's current state at all times: waiting, processing, retrying (with the try number, 2 of 3 or 3 of 3), voted (with the Vote), or no answer (with the reason: invalid, refused or failed).
- With two Clips or repeats, a Reviewer has several Trials; the seat shows how many are done and the state of the one in progress.
- A log panel at the bottom of the page lists the Test's events as they happen, newest last: time, Reviewer, Model, what happened (asked, voted, retry and why, no answer and why), and time taken.
- The log can be filtered to one Reviewer by selecting its seat, and shows the same lines in a replay.
- The log never shows the API key; it shows the Test's name and description, which are for people only.
- Selecting a seat shows the Reviewer's attributes and Comment.
- The view can be filtered by Model and grouped by Persona attribute.

#### FR-22: Replay
Any finished Test can be replayed from its Record, in the order and timing the Votes arrived, from the server or from the Record's own replay page with no server running.

#### FR-23: Known-answer display
For a Calibration test the page shows the correct answer and marks each Reviewer right or wrong, and shows each Reviewer's Description of the Clip.

### 4.7 Calibration

**Description:** Evidence that the Board can perceive what it is asked about. Realizes UJ-2.

#### FR-24: Calibration tests
A Test may declare to the server its correct answer and the cue it checks (for example blink, ear tremble, movement before speech, speech present). Nothing about the request to the Reviewers changes (FR-15a).

**Consequences (testable):**
- Only the known-answer Votes decide pass or fail; the Description is stored and shown, not scored.
- A cue passes for a Model only when it is right on Clips with the cue and on matched Clips without it, at or above a set threshold.
- Clips used in Calibration tests are refused in a `study` Session's ordinary Tests.

#### FR-25: Calibration status
The server keeps, per Pool version, which Model passed which cue, and reports it in the Pool description, in the Reviewer list and whenever a Test that names cues is started.

**Consequences (testable):**
- A change of Model setting or Pool version marks earlier calibration as out of date.

#### FR-26: Stability check
The same Test can be repeated; the result reports how often each Reviewer gave the same Vote, and how often Votes followed position instead of Clip.

#### FR-27: Model benchmark
An agent can run the calibration Clips against any list of candidate Models, paid or free-tier, whether or not they are in the Pool, and get one comparison table.

**Consequences (testable):**
- For each candidate the table gives: the share of known-answer Votes it got right per cue, on Clips with the cue and matched Clips without it; how consistent it was across repeats; the share of tries that failed; cost per Trial; and time per Trial.
- Each candidate is asked through the same request as any Reviewer, using the same small fixed set of Personas for every candidate, so the comparison is like for like.
- The benchmark's Record and table are written to the Output folder like any Test.
- The benchmark recommends nothing; choosing the Pool's Models from it is the caller's decision, and the chosen Models go into a new Pool version.

**Notes:** this answers the co-author suggestion (2026-12-05) to benchmark commercial against free-tier Models and see whether the quality gain justifies the cost.

## 5. Cross-Cutting NFRs

- **NFR-1 Independence:** no shared context between Trials or Reviewers.
- **NFR-2 Blind by design:** the server never receives a Clip's experimental condition. Test names, Test descriptions and file names never reach a Model. Reviewers cannot tell a Calibration test from any other (FR-15a).
- **NFR-3 Reproducibility:** Pool version, Model settings, prompts and seeds are pinned and recorded. All randomness derives from recorded seeds. Identical Model output is not promised.
- **NFR-4 Cost reporting:** no limit is enforced; every Test, Session and Dataset reports actual cost.
- **NFR-5 Resumability:** a stopped server resumes an unfinished Test from the Output folder.
- **NFR-6 Local-first:** no telemetry. Clips leave the machine only for the Model providers, which every Test start names.
- **NFR-7 Throughput:** a Test on a Board of 64 with two Clips finishes within 10 minutes `[ASSUMPTION]`.
- **NFR-8 Unit of analysis:** Reviewers that share a Model are not independent participants. The codebook says so and names Reviewer, Model and Clip as crossed factors. The tool performs no statistics beyond tallies.
- **NFR-9 Testable offline:** everything runs end to end with the Fake model and no network.

## 6. Non-Goals

- No hosted service, accounts or remote access.
- No operator workflow of any kind: no commands beyond launch, no Study or Test definition files, no controls in the Board view.
- No scales, rankings or open questions in v1: two answers only.
- No experimental design: which Clips to compare, how many per condition and the analysis belong to the caller.
- No questionnaire-based check of Personas (personality or attitude to robots).
- No pre-registration or planning of a study: declaring hypotheses, Tests and analysis in advance is the calling agent's job. The tool only records what was asked and when.
- No collecting human ratings. A human panel is run elsewhere and compared with the Dataset outside the tool.
- No claim that AI Reviewers stand in for people.
- No OLAF-specific code.

## 7. MVP Scope

Build order, each step usable on its own:

1. Server, Session, Test with the Fake model, Record and Dataset, on a small generated Pool.
2. OpenRouter Models, cost reporting, retries, resume.
3. The full Pool with fixed Models, the Reviewer list, Pool versions.
4. Board view: live, then replay.
5. Calibration tests and status, stability check.
6. OLAF: calibrate, then run the study through a fixed study-runner script.

Out of scope for MVP: portraits beyond the 64 that exist; graded (more than two) answers; importing human answers.

## 8. Success Metrics

- **SM-1 Agent-ready:** an agent with no prior instructions runs a Test from the tool descriptions alone.
- **SM-2 Complete record:** every number in every result can be recomputed from the Output folder.
- **SM-3 Cost accuracy:** the cost reported for a Session matches the provider's own account of it to within 2% `[ASSUMPTION]`.
- **SM-4 Data quality:** fewer than 5% of Trials end invalid after retries.
- **SM-5 Perception evidence:** every cue the OLAF study depends on has a calibration result per Model before the study runs.

**Counter-metrics (do not optimize)**
- **SM-C1 Agreement:** never tune card wording, prompts or thresholds after seeing study results to raise agreement with expectations.
- **SM-C2 Unanimity:** a Board that always agrees signals Reviewers that are too alike, not quality.

## 9. Risks

| Risk | Mitigation |
|---|---|
| An agent polls, edits its Clip and polls again, tuning to the Board | `poll` results are labelled as not evidence; calibration Clips are kept out of study Tests. |
| With no person operating, an agent could rebuild the Pool or rerun checks until they suit it | Pool versions are immutable and every result names its version; every Pool build and check run is logged in the application home and listed in the Pool description. |
| Rigour now depends on the calling agent | The OLAF study uses a fixed, published study-runner script; the manifest records exactly what was asked. |
| With no limit, an agent in a loop can empty the credit | Accepted by Kamal (2026-12-05). Every result and progress report shows cost; the spending limit set on the OpenRouter key itself is the only hard stop. |
| Models miss brief cues; OpenRouter gives no control of frame rate | Calibration per cue per Model, with matched cue-absent Clips; failing Models reported when a Test starts. |
| OpenRouter routes a Model to different providers | Pin the upstream provider per Model; record who served each call. |
| A Model is withdrawn | Pool versions; refusal that names the Model. |
| 512 Personas played by four Models are not 512 independent raters | NFR-8; results always split by Model. |
| A Model cannot credibly play a young child | The 4-to-7 band is dropped; cards for ages 8 to 12 are written in child terms; results can always be split by age band. |
| Clips sent to third parties | Every Test start names the providers; consent for Clip content is the caller's responsibility. |

## 10. Open Questions

None open. Settled on 2026-12-05:

- **Model families:** four candidates (Gemini, Qwen, Xiaomi MiMo, Meta Muse); the Model benchmark (FR-27), which also includes free-tier Models, decides which stay. Exact Model IDs are pinned when the Pool is built.
- **Age bands:** 4 to 7 dropped; 8 to 12 kept with child-worded cards.
- **Failed calibration:** reported per Reviewer in every result and Dataset row, never refused. A ready-made balanced set of 64 is offered.
- **Repeats:** 1 for `poll`, 2 for `study`, unless the Test says otherwise.

## 11. Assumptions Index

- FR-9: the Board is fixed from the first Test.
- FR-15: every Trial asks for a Description first, so that Calibration tests need no special request.
- FR-16: 3 tries in all for any kind of failure, refusals included; rate limits count as tries.
- NFR-7: 10 minutes for a Board of 64 with two Clips.
- This PRD was written from the 2026-12-05 conversation and accepted by Kamal the same day; the formal reviewer pass was not run.
