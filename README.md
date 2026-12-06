# Review Consortium

Review Consortium gives an AI agent a board of AI reviewers for short video clips. The agent sends a
clip and a question ("Did the robot blink?") or two clips and a choice ("Which one looks more alive?").
Each reviewer on the board watches the video, describes what it saw, votes and says why. The agent gets
the tally, every individual answer and the cost.

**Why a board and not one model.** A single model is sometimes wrong. A board takes the majority of
many answers, so individual mistakes are outvoted, and the larger the board, the more accurate its
answer. On the hardest question in our selection test, one reviewer was right 92% of the time, a board
of 8 was right 99.7% of the time, and a board of 16 or more was right every time. See
[Why a larger board is more accurate](#why-a-larger-board-is-more-accurate).

It runs on your own machine as an MCP server. There is no command line to learn and no web form to fill
in: an agent does everything through MCP tools, and a web page lets you watch.

![The Board page replaying a test: 64 reviewers vote one by one](_doc/readme/board-replay.gif)

*A board of 64 answering "Which clip is a time-lapse?". All 64 chose clip A; the test cost 16 cents.*

## Where it is used

It was built for the OLAF paper, a study of what makes a low-cost robot feel alive. That study compares
many short clips of the robot with one behaviour switched on or off. Asking people to rate every pair is
slow, so the Consortium does the first pass: a large board of vision models answers the same question
about every pair, cheaply and repeatably.

It suits any job with the same shape:

- **Checking a design quickly.** "Is the blink visible at this speed?" before you film the real study.
- **Comparing two versions.** Each reviewer sees the pair in both orders, so the side a clip is shown on
  does not decide the vote.
- **Collecting research data.** Every request, answer, cost and model version is written to a folder
  you name, with a codebook.

What it is not: a replacement for human raters. The reviewers are language models. A selection test
shows they see simple things correctly (see [How the models were chosen](#how-the-models-were-chosen));
nothing here shows they *judge* the way people do. Treat a board result as a measurement of the models,
and confirm what matters with people.

## Install

You need Python 3.12 or later, [uv](https://docs.astral.sh/uv/), `ffmpeg` on your path, and an
[OpenRouter](https://openrouter.ai) API key.

```bash
git clone https://github.com/kamalkantsingh10/review-consortium.git
cd review-consortium
uv sync
cp .env.example .env        # then put your key in .env: OPENROUTER_API_KEY=...
uv run consortium serve
```

The server prints two addresses:

| Address | For |
|---|---|
| `http://127.0.0.1:8765/mcp` | agents (the MCP endpoint) |
| `http://127.0.0.1:8765/` | you (the Board page, watch only) |

It listens on your own machine only. `.env` is ignored by git; never commit the key.

**To try it without a key or any cost**, start it with no key set, or with `CONSORTIUM_FAKE=1`. The
reviewers are then played by a built-in fake model: the answers are invented, but every tool, file and
page works.

## Connect your agent

Any MCP client that speaks streamable HTTP can use it.

Claude Code:

```bash
claude mcp add --transport http review-consortium http://127.0.0.1:8765/mcp
```

Or in a project's `.mcp.json`:

```json
{
  "mcpServers": {
    "review-consortium": { "type": "http", "url": "http://127.0.0.1:8765/mcp" }
  }
}
```

## Use it

Ask your agent in plain words. For example:

> Open a Review Consortium session in `~/runs/blink-check`. Seat the balanced board of 64. Ask
> "Did the robot blink?" about `~/clips/olaf-blink.mp4`, then show me the tally, what it cost, and
> three typical explanations.

The agent then makes these calls, in this order:

| Step | Tool | What it does |
|---|---|---|
| 1 | `get_reviewer_list` | Reads the pool: 512 reviewers, one line each, with a ready-made balanced set of 64 |
| 2 | `open_session` | Opens a session on an output folder. Everything is written there |
| 3 | `add_reviewers` | Seats reviewers on the board by ID. The board is fixed from the first test |
| 4 | `start_test` | Sends one test and returns at once |
| 5 | `test_status` | Reports progress while the test runs |
| 6 | `test_result` | Returns the tally, every reviewer's description, vote and reason, failures and cost |

A session runs one test at a time. Send the next when the last has finished.

### The two kinds of test

- **One clip, two answers.** `clips` has one path. The answers default to Yes and No.
- **Two clips, choose one.** `clips` has two paths. Votes come back as A (your first clip) or B. Each
  reviewer sees both orders.

Reviewers may also answer "Could not tell", which is counted separately. Set `could_not_tell` to false
to force a choice.

### Checking what the reviewers can see

Give a test a `correct_answer` and it becomes a check: the result says how many reviewers got it right.
The reviewers receive exactly the same request as for any other test, so they cannot tell a check from
a real question. Use checks to find out whether the board can see the thing your real question depends
on, before you trust its answer.

### Other tools

| Tool | What it does |
|---|---|
| `describe_pool` | The pool's version, size and the models behind it |
| `estimate_test` | Trials, expected cost and time for a test, without sending anything |
| `list_tests` | A session's tests and its total cost |
| `remove_reviewers` | Takes reviewers off the board, before the first test |
| `close_session` | Closes a session. Nothing is deleted; opening the same folder continues it |
| `build_pool` | Publishes a new pool version with a different list of models (1 to 8) |
| `benchmark_models`, `benchmark_result` | Compare candidate models on clips with known answers |

## Watch it

Open `http://127.0.0.1:8765/` while a test runs. Each seat turns from waiting to processing to its vote.
A finished test can be replayed. Select a seat to read what that reviewer saw and why it voted:

![A finished test with one reviewer selected, showing its description and reason](_doc/readme/board-seat.png)

The Reviewers page lists all 512:

![The Reviewers page](_doc/readme/reviewers.png)

Each reviewer has a name, a portrait and a persona card. **By default none of that is sent to the
model**: the selection test found that the persona did not change the vote, so names, portraits and
cards are there for people looking at the board. To send the persona card with every request, open the
session with `send_persona` set to true. Names and portraits are never sent in either case.

## What you get

Everything a session produces is written to the output folder the agent named:

| Path | Contents |
|---|---|
| `dataset/votes.csv` | One row per answer: reviewer, model, vote, description, reason, cost |
| `dataset/tests.csv`, `dataset/reviewers.csv` | The tests and the board |
| `dataset/codebook.md` | What every column means, and the exact wording sent to the models |
| `tests/<test>/summary.md` | The result of one test, written for a person |
| `tests/<test>/requests.jsonl`, `responses.jsonl` | Every request sent and every reply received |
| `tests/<test>/replay.html` | The Board page for that test. It opens from the folder with no server |
| `clips/` | The clips exactly as they were sent |
| `manifest.json` | Pool version, models, settings and checksums |

## What it costs

You pay OpenRouter for the model calls. There is no spending limit in the Consortium; every result
reports what it cost, and `estimate_test` tells you before you send.

With the current pool and a board of 64, one viewing each:

| Test | Cost |
|---|---|
| One clip, 4 seconds | about 3 cents |
| One clip, about 14 seconds | about 6 cents |
| Two clips, 4 seconds each | about 9 cents |
| Two clips, about 15 seconds each | about 16 cents |

A session opened with purpose `study` shows each test twice to every reviewer, which doubles the cost.
A `poll` shows it once.

## How the models were chosen

The 512 reviewers are played by seven vision models. They were picked from 22 candidates with a battery
of five questions that have undisputed answers: two on facial expression, one comparing two
expressions, one counting cars, and one telling a time-lapse from normal video.

- 12 of the 22 models answered at least 90% correctly.
- The pool is the 7 of those that cost under half a cent per answer.
- A board drawn from those 7 gave the right majority answer in every simulated board of 32 seats or
  more. Above 32 seats, a larger board changed nothing; the default stays at 64.
- Paying more did not buy accuracy: the three most expensive accurate models added nothing to the
  board's answer.

### Why a larger board is more accurate

The board's answer is the majority vote. When each reviewer is right more often than wrong, the wrong
answers are scattered and the right ones add up, so adding seats raises the chance that the majority is
right. The figures below are for the car-counting question, the hardest of the five. Member accuracy was
measured; board accuracy was simulated by drawing 5,000 random boards of each size from the measured
answers.

| Pool | One reviewer | Board of 8 | Board of 16 | Board of 32 or more |
|---|---|---|---|---|
| All 22 candidate models | 70.2% | 92.4% | 98.7% | 100% |
| The 7 models in the pool | 92.0% | 99.7% | 100% | 100% |

Two things follow. A board is far more accurate than any one of its members, even when the members are
mediocre. And the gain levels off: above 32 seats the outcome did not change, which is why the default
board is 64 and not larger.

This holds for questions with a right answer that the models can see. Votes from seats played by the
same model tend to agree, so a board cannot outvote a mistake that a whole model makes every time; that
is why the pool mixes seven models.

![Member accuracy and board accuracy for the three pools tested](_doc/model-selection/single-stage/charts/members-to-board.png)

The full report, the data and the clips are in
[`_doc/model-selection/single-stage/`](_doc/model-selection/single-stage/report.md).

## Privacy

- Your clips are re-encoded and sent to OpenRouter and on to the model providers. Do not send footage
  you may not share with them.
- A test's name, description, correct answer and the session's purpose stay on your machine. The models
  receive only the question, the allowed answers and the clips.
- Reviewer names and portraits are never sent to a model and are not in the dataset.
- The API key is read from the environment or `.env` and is never written to a log or an output folder.

## Development

```bash
uv run pytest               # 74 tests, no network, no cost
uv run pytest -m live -s    # calls OpenRouter; costs about 2 cents
uv run ruff check src tests tools
uv run lint-imports
```

Planning documents are in `_doc/planning-artifacts/`; build notes are in
`_doc/implementation-artifacts/build-log.md`.

## Credits

The expression clips in the selection battery are from RAVDESS (Livingstone & Russo, 2018), licensed
CC BY-NC-SA 4.0. Sources and licences for every clip are in
[`dataset/manifest.csv`](_doc/model-selection/single-stage/dataset/manifest.csv).
