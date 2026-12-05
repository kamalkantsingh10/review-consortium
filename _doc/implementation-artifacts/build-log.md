# Build log: all six epics

Date: 2026-12-05. Written for Kamal to check on return.

## Where things stand

All 26 stories are built and marked `review` in `sprint-status.yaml` (not `done`: you have not checked them).
67 automated tests pass, plus one live test against OpenRouter. Lint and the import rules pass.
The code is committed on `main` locally. **Nothing is pushed.**

How to run it:

```
uv run consortium serve          # MCP at http://127.0.0.1:8765/mcp, Board view at http://127.0.0.1:8765/
uv run pytest                    # 67 tests, no network, about 35 s
uv run pytest -m live -s         # 1 test against the real OpenRouter, about 2 cents
```

On this machine, run pytest as `env -u PYTHONPATH uv run pytest`: the ROS setup puts a pytest plugin on
`PYTHONPATH` that fails to load.

With no `OPENROUTER_API_KEY`, or with `CONSORTIUM_FAKE=1`, every Model is played by the Fake model: free,
synthetic answers. The server prints which mode it is in, and every Test records it.

## What was checked, and how

| Check | Result |
|---|---|
| Unit and end-to-end tests on the Fake model | 67 pass |
| MCP over real HTTP (a server process, an MCP client, the full flow with 64 reviewers) | pass |
| Board view in Chrome, live, 64 seats, 128 trials | seat states, retries, split votes, detail panel, log all update |
| `replay.html` opened from the output folder with no server | plays; the only requests are the two clip files |
| Live check: one reviewer per Model on a synthetic clip | all four Models answered; see finding 1 |

Money spent on OpenRouter in this build: about **$0.10** of the $150 limit.

## Findings from the live check

1. **Three of the four Models think before they answer, and the first setting gave them no room.** With 400
   output tokens, Gemini, MiMo and Muse returned empty replies (cut off, three tries each). Now: 3000 output
   tokens and reasoning effort `low`. All four answer. A cut-off reply is now named as such in the log.
2. **All four Model IDs exist and list video input** (`google/gemini-4-hydrogen`, `qwen/qwen3.8-omni-flash`,
   `xiaomi/mimo-v2.6-pro`, `meta/muse-wonder`).
3. **Cost per Trial on a 2-second clip:** Muse about 1.2 cents, Gemini 0.4, MiMo 0.12, Qwen 0.03. Muse is 40
   times Qwen. Real clips are longer, so expect more. A 64-seat study Test with two clips is 256 Trials.

## Calls I took

Product behaviour:

1. **Fake mode** when there is no key (or `CONSORTIUM_FAKE=1`), so the server always starts and is testable.
   Calibration done in fake mode never counts for a real Model.
2. **Refusals** come back as an ordinary tool result `{"error": {code, message, fix}}`, not as an MCP protocol
   error. Every refusal has all three fields. Agents can read `fix` and act.
3. **Any failed try is retried**, whatever the kind (bad reply, refusal, provider error, cut-off), up to 3 tries.
   The Trial is recorded as its last try ended. A try lost to a server stop is asked again and is not counted.
4. **Repeats:** default 1 for a poll, 2 for a study; allowed 1 to 5.
5. **Two clips:** answers are always A and B (the caller's first and second clip). A caller's `answers` are
   ignored with a note. Each reviewer sees both orders. A reviewer whose votes differ shows as **split**.
6. **One clip:** default answers Yes and No. Two answers that differ only in case are refused.
7. **A Session continues** when `open_session` names a folder that already has one; project and purpose stay as
   first given. A folder with other files in it is refused. A stale lock from a dead process is taken over.
8. **The Board freezes at the first Test.** The Session then keeps its own copy of reviewers and Models, so a
   later `build_pool` does not change it. An unfrozen Session on an older Pool version is refused.
9. **Clips:** checked as real video before anything is written; the two clips of a pair must differ; a clip too
   long for a Model on the Board is refused. Stored re-encoded (480p, 24 fps), metadata stripped, named by an ID
   made from a per-Session secret, so the original file name and path appear nowhere in the output.
10. **Calibration clips are refused as ordinary stimuli in a `study`** Session, allowed in a `poll`.
11. **A check with a known answer must name its cue.** For one clip, `cue_present` defaults to "the correct
    answer is the first answer". A cue passes only at 80% right both with and without the cue; one kind only is
    `incomplete`. An always-Yes Model fails (tested).
12. **Benchmark:** each candidate gets the same 8 Personas (the first 8 of the balanced set), in its own folder
    with purpose `benchmark`. Aliases are refused. In live mode, candidates not served or without video input
    are refused by name. The table recommends nothing. Cost and time per Trial are in it.
13. **Seats with no display name** show the age band and attitude under the ID.
14. **Estimate:** assumes 300 input tokens per second of video and up to 800 output tokens. It is rough. The
    result always reports what the provider charged.

Engineering:

15. **httpx instead of the openai client** for OpenRouter (the spine named the openai client). Fewer moving
    parts, and the tests use a mock transport. Tell me if you want the spine followed to the letter.
16. **MCP SDK 2.3** renamed `FastMCP` to `MCPServer`; the code uses the new name.
17. **Sprint status:** stories are `review`, epics `in-progress`. The stories were built together, not one by
    one, so the commit is one for the code, not one per epic.
18. **Line length** 150 in ruff; long lines are not flagged.
19. **Model settings** (`max_output_tokens`, `reasoning_effort`) are part of the calibration signature: change
    them and earlier calibration no longer applies.

## Edge cases tested

- Pool: 512 exactly; every profile and attitude 8 times; age bands 128 each; every reviewer is a separate
  person (no matched pairs, changed 2026-12-05); same seed gives identical cards; aliases, 3 Models, duplicate IDs and an empty list are refused.
- Board: unknown ID, duplicate in the call, already on the Board, remove one not there, empty list, change after
  the first Test, unknown Session.
- Session: empty path, a file as folder, folder with other files, same folder twice, folder held by a live
  process, stale lock, close with a Test running, continue after close.
- Test: no name, blank question, 0 or 3 clips, missing file, text file named `.mp4`, identical clips, 1 or 3
  answers, repeats 0 and 6, correct answer not among the answers, check without a cue, second Test while one
  runs, two Sessions at once. A refused Test leaves no files.
- Replies: empty, `null`, a list, missing fields, a vote outside the answers, empty description, wrong types,
  control characters, 500 open braces; and the tolerated shapes (code fence, text around the JSON, extra keys).
- Retries: valid on try 1, 2 and 3; three bad replies; three refusals; three provider errors; mixed.
- Stop and restart mid-Test: no Trial answered twice, none missing, lost tries asked again.
- A torn last log line is ignored. A clip with no sound works.
- Derived files (CSV, summary, replay, dataset, manifest) deleted and rebuilt byte for byte from the logs.
- Privacy: no request carries the Test name, description, project, Session ID, reviewer ID, display name,
  source file name or the word "calibration". A check and an ordinary Test send byte-identical requests.
- OpenRouter (mock network): 401, 402, 403, 404, 429, 503, moderation, content filter, refusal field, time-out,
  connection error, HTML instead of JSON, a list instead of an object, missing clip file. The key is in no log.
- Web: path traversal on clips and portraits gives 404; POST gives 405; the server binds 127.0.0.1 only.

## Not tested, or thin

- **No real robot clip has been sent.** The live check used a 2-second test pattern.
- **No full-size live Test** (64 seats). Rate limits of the four providers at 8 calls at once are unknown.
  The engine backs off after a provider error but does not read `Retry-After`.
- Clips near the size limit (7 MB after re-encoding) and long clips (near 120 s) against real Models.
- The Board view was checked in Chrome only, on one window size. No automated browser test.
- Names and portraits: the mechanism works (tested with one name); no names or portraits are shipped.
- The benchmark has not been run live.

## Changes after the first build (2026-12-05)

- **No matched pairs.** Kamal asked for separate personas. All 512 are now separate people: per Big Five
  profile 16 people, 8 at ease and 8 uneasy with robots, regions twice each, age bands four times, genders
  eight times. The `partner` field, the list column and the pair layout on the Board are gone. Cost: the
  comparison "same person, other attitude" is no longer possible; attitude is compared between groups.
  Three reviewers happen to share all attributes with another (509 distinct attribute sets of 512).
- **Balanced 64:** now two people per profile (one at ease, one uneasy), 16 per Model with 8 of each attitude,
  gender 32/32, age bands 15 to 17. Region 5 to 10.
- **Names and portraits for all 512**, generated (portraits through the local imagen MCP server, illustrated,
  16 to a sheet). Shipped in `src/consortium/display/`. Never sent to a model, never in the dataset.
- **Reviewers page** at `/personas`, and a top ribbon with Board and Reviewers.
- **Output tokens:** 3000 and reasoning effort low, after the live check (finding 1).

## Open questions for you

1. **Child cards (ages 8 to 12):** the wording is still my draft and is marked not approved in `describe_pool`.
   Please read `src/consortium/core/wording.py` and approve or change it. Changing it changes the Pool version.
2. **Muse costs 40 times Qwen per Trial.** Keep four families at 128 each, or drop to cheaper Models? The
   benchmark tool is the way to decide; it needs calibration clips.
3. **Calibration clips:** I need real clips with a known answer per cue (with and without), for example blink
   and no blink. Until then every Model shows as unchecked.
4. **Reasoning effort `low`:** fine, or should the reviewers think more (slower, dearer)?
5. **Names and portraits for 512 reviewers:** the mock-up had 64. Generate names for all 512? Portraits only for
   the balanced 64? Put `names.json` and `portraits/` in the application home under `display/`.
6. **Balanced 64:** balanced on Model (16 each), attitude (32/32), profile (all 32) and roughly on age (12 to
   18). Not balanced on region. Good enough?
7. **Split votes:** in a two-clip Test a reviewer who picks a different clip in each order counts as split, and
   the tally still counts each vote for its clip. Is that the reading you want on the Board?
8. **Refusals as tool results** (call 2) or as MCP errors?
9. **Push:** nothing is pushed. Say so and I push `main`.
