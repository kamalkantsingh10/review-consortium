# Addendum: Review Consortium PRD (MCP server)

Detail that informs the PRD but belongs to architecture or the paper.

## A1. What carries over from the archived CLI version

The code is on branch `archive/cli-v1` (tag `cli-v1-final`). It is reference only. Worth reading before rebuilding the same thing:

- `src/consortium/raters/openrouter.py` and `raters/qwen.py`: the OpenRouter adapter (streaming, error mapping, provider pinning). Not verified against the live service.
- `src/consortium/engine/`: dispatch with a single writer, attempts, retries, cost reservation, resume.
- `src/consortium/media/`: ffmpeg re-encode and metadata strip.
- `src/consortium/core/personas.py` and `templates/persona_card/wording.yaml`: seeded Persona generation and the approved card wording (`_doc/archive/cli-v1/implementation-artifacts/persona-card-wording-draft.md`).
- The old PRD's research digest (`prd-review-consortium-2026-10-02/addendum.md` A1) still applies.

## A2. OpenRouter facts (checked 2026-12-05)

- OpenAI-compatible; base URL `https://openrouter.ai/api/v1`; key in `OPENROUTER_API_KEY`.
- Video goes inline as a `video_url` part holding a base64 data URI.
- There is no setting for frame rate or media resolution. The upstream Model's default sampling applies.
- One Model may be served by several upstream providers. `provider: {"order": [x], "allow_fallbacks": false}` pins one.
- Responses carry the provider and model that served the call, and usage with cost.
- Model IDs that are aliases (`~...`, `openrouter/...`) are not pinned and should be refused.
- Candidate Models with video and audio input (listing prices per million tokens, input/output): `google/gemini-4-hydrogen` (1.50/7.50), `google/gemini-4-carbon` (4/20), `qwen/qwen3.8-omni-flash` (0.15/0.47), `xiaomi/mimo-v2.6-pro` (0.43/0.87), `meta/muse-wonder` (4/20). Which are good enough is a calibration result, not a listing fact.
- Rough cost per Trial, unverified: 0.02 USD (cheapest) to 0.42 USD (frontier) for long Clips. Budget: 500 USD, plus 500 USD for testing.

## A3. Co-author review (Dr. Alaa) and how it lands here

The tool cannot satisfy these; the caller's design does. Listed so the study-runner covers them:

- Full factorial design, at least 10 Clips per condition, separated confounds, graded levels for some factors.
- A human validation panel, measured on attitude to robots as well.
- Higher frame rate for blinks and tremor: not controllable through OpenRouter, so answered with calibration evidence (FR-24).
- Cost and latency reported: from the manifest (FR-20).

Kamal rejected publishing the AI Board's predicted ranking before running people.

## A4. Design notes for architecture

- **Transport.** "The application launches, then an agent connects" suggests one long-running local process speaking MCP over HTTP and serving the Board view from the same port. A stdio mode would tie the server's life to one agent.
- **Where state lives.** The Output folder must be self-contained (FR-18, FR-22, NFR-5). The Pool, its versions, calibration status and the daily spend are the application's own and live in an application home folder.
- **Board by hand.** The agent adds Reviewers by ID from the Reviewer list. The list must be small enough to read whole: about one line per Reviewer, 512 lines.
- **Calibration scope.** Perception depends on the Model, not the Persona. Pass or fail is per Model and cue. Running a Calibration test on a whole Board also shows whether a Persona card changes what a Model reports.
- **Indistinguishable checks.** Because Reviewers must not know whether they are being checked, the describe-first step is part of every Trial, and the correct answer never enters the code that builds requests.
- **Board view mock-up.** https://claude.ai/artifact/BBHqL4s95vPgfexZM8vgN8 . The 64 named Personas with portraits are in the artifact "Review Consortium Panel"; they match the old generator's seed 1 and will not match a newly generated Pool unless carried over deliberately.
