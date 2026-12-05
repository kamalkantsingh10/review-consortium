"""Trial planning, the Trial lifecycle (AD-5) and what a viewer sees of it. Pure.

`TestState` is rebuilt by replaying `timeline.jsonl`; it is the only place that
turns events into Trial states, seat states and log lines, so the result, the
status tool, the live Board view and the replay cannot disagree.
"""

from __future__ import annotations

from typing import Any

from consortium.core.cost import MAX_ATTEMPTS
from consortium.core.util import rng

TERMINAL = ("valid", "invalid", "refused", "failed")


def plan(board: list[tuple[str, str]], clips: list[str], repeats: int) -> list[dict]:
    """One Trial per Reviewer per order per repeat. A pair is shown in both orders.

    `board` is (reviewer id, model id) pairs."""
    orders = [("a", [clips[0]])] if len(clips) == 1 else [("ab", [clips[0], clips[1]]), ("ba", [clips[1], clips[0]])]
    return [{"key": f"{rid}/{order}/{rep}", "reviewer": rid, "model_id": mid, "order": order, "repeat": rep,
             "clips": shown}
            for rid, mid in board for rep in range(1, repeats + 1) for order, shown in orders]


def dispatch_order(trials: list[dict], session_seed: int, test_id: str) -> list[str]:
    keys = [t["key"] for t in trials]
    rng(session_seed, "order", test_id).shuffle(keys)
    return keys


def choice_of(order: str, answer: str | None) -> tuple[str | None, int | None]:
    """(choice, position). For a pair the choice is the Clip, 'A' or 'B', whatever side it was on."""
    if answer is None:
        return None, None
    if order == "a" or answer not in ("Clip 1", "Clip 2"):  # one Clip, or "Could not tell"
        return answer, None
    pos = 1 if answer == "Clip 1" else 2
    return order[pos - 1].upper(), pos


class TestState:
    __test__ = False

    def __init__(self) -> None:
        self.trials: dict[str, dict[str, Any]] = {}
        self.order: list[str] = []
        self.by_reviewer: dict[str, list[str]] = {}
        self.calibration: dict[str, dict[str, str]] = {}
        self.mode = ""
        self.started: str | None = None
        self.finished: str | None = None
        self.events = 0

    # ---- replay -------------------------------------------------------------
    def apply(self, ev: dict) -> dict | None:
        """Apply one event. Returns {"line": ..., "seat": ...} for events a viewer sees."""
        self.events += 1
        e = ev["e"]
        if e == "test_started":
            self.started, self.mode = ev["t"], ev.get("mode", "")
            self.calibration = ev.get("calibration", {})
            self.order = ev["dispatch_order"]
            for t in ev["trials"]:
                self.trials[t["key"]] = {**t, "state": "planned", "ended": 0, "lost": 0, "in_flight": None,
                                         "reason": "", "answer": None, "description": "", "comment": "",
                                         "cost": 0.0, "cost_estimated": False, "seconds": 0.0, "served_by": "",
                                         "first_start": None, "end": None, "model_id": t.get("model_id", "")}
                self.by_reviewer.setdefault(t["reviewer"], []).append(t["key"])
            return None
        if e == "test_finished":
            self.finished = ev["t"]
            return None
        if e not in ("attempt_started", "attempt_ended", "attempt_lost", "trial_closed"):
            return None
        tr = self.trials[ev["trial"]]
        line = None
        if e == "attempt_started":
            tr["state"], tr["in_flight"] = "sent", ev["attempt"]
            tr["first_start"] = tr["first_start"] or ev["t"]
            n = tr["ended"] + 1
            text = f"asked (try 1 of {MAX_ATTEMPTS})" if n == 1 else f"retry {n} of {MAX_ATTEMPTS}: {tr['reason']}"
            line = {"text": text, "level": "info" if n == 1 else "retry"}
        elif e == "attempt_lost":
            tr["in_flight"], tr["lost"] = None, tr["lost"] + 1
            tr["cost"] += ev.get("cost", 0.0)
            tr["cost_estimated"] = True
            line = {"text": "try lost when the server stopped; asking again", "level": "retry"}
        elif e == "attempt_ended":
            tr["in_flight"], tr["ended"] = None, tr["ended"] + 1
            tr["cost"] += ev.get("cost", 0.0)
            tr["cost_estimated"] = tr["cost_estimated"] or bool(ev.get("cost_estimated"))
            tr["seconds"] += ev.get("seconds", 0.0)
            tr["served_by"] = ev.get("served_by", "") or tr["served_by"]
            tr["last_outcome"], tr["reason"] = ev["outcome"], ev.get("reason", "")
            if ev["outcome"] == "valid":
                tr["answer"], tr["description"], tr["comment"] = ev["answer"], ev["description"], ev["comment"]
        elif e == "trial_closed":
            tr["state"], tr["end"] = ev["state"], ev["t"]
            if ev["state"] == "valid":
                choice, _ = choice_of(tr["order"], tr["answer"])
                more = f", on try {tr['ended']}" if tr["ended"] > 1 else ""
                line = {"text": f"voted {choice} in {tr['seconds']:.0f} s{more}", "level": "vote"}
            else:
                choice = None
                line = {"text": f"no answer after {tr['ended']} tries ({ev['state']}: {tr['reason']})", "level": "fail"}
            detail = {"order": tr["order"], "repeat": tr["repeat"], "status": ev["state"], "choice": choice or "",
                      "description": tr["description"], "comment": tr["comment"]}
        if line is None:
            return None
        if tr["order"] != "a":
            line["text"] += f"  [order {tr['order'].upper()}, repeat {tr['repeat']}]"
        elif tr["repeat"] > 1 or len(self.by_reviewer[tr["reviewer"]]) > 1:
            line["text"] += f"  [repeat {tr['repeat']}]"
        line.update(t=ev["t"], reviewer=tr["reviewer"], model=tr["model_id"])
        out = {"line": line, "seat": self.seat(tr["reviewer"]), "cost": round(self.cost(), 6)}
        if e == "trial_closed":
            out["detail"] = detail
        return out

    # ---- questions ----------------------------------------------------------
    def attempts_left(self, key: str) -> int:
        return MAX_ATTEMPTS - self.trials[key]["ended"]

    def open_trials(self) -> list[str]:
        """Trials still to finish, in dispatch order."""
        return [k for k in self.order if self.trials[k]["state"] not in TERMINAL]

    def seat(self, rid: str) -> dict:
        """A Reviewer's current state: waiting, processing, retrying, voted or no_answer."""
        trs = [self.trials[k] for k in self.by_reviewer.get(rid, [])]
        done = [t for t in trs if t["state"] in TERMINAL]
        seat = {"reviewer": rid, "done": len(done), "total": len(trs), "try": 0, "label": "", "reason": ""}
        flying = [t for t in trs if t["in_flight"] is not None]
        if flying:
            n = max(t["ended"] + 1 for t in flying)
            seat.update(state="processing" if n == 1 else "retrying", **{"try": n},
                        reason="" if n == 1 else next(t["reason"] for t in flying if t["ended"] + 1 == n))
        elif trs and len(done) == len(trs):
            choices = [choice_of(t["order"], t["answer"])[0] for t in trs if t["state"] == "valid"]
            if choices:
                seat.update(state="voted", label=choices[0] if len(set(choices)) == 1 else "split")
            else:
                seat.update(state="no_answer", reason=f"{trs[-1]['state']}: {trs[-1]['reason']}")
        else:
            seat["state"] = "waiting"
        return seat

    def counts(self) -> dict[str, int]:
        c = dict.fromkeys(("planned", "sent", *TERMINAL), 0)
        for t in self.trials.values():
            c[t["state"]] += 1
        c["retried"] = sum(1 for t in self.trials.values() if t["ended"] + (t["in_flight"] is not None) > 1)
        return c

    def cost(self) -> float:
        return sum(t["cost"] for t in self.trials.values())


def replay(events: list[dict]) -> TestState:
    st = TestState()
    for ev in events:
        st.apply(ev)
    return st


def annotate(events: list[dict]) -> list[dict]:
    """Events a viewer sees, each with its log line and the seat it changed (for replay)."""
    st, out = TestState(), []
    for ev in events:
        a = st.apply(ev)
        if a:
            out.append(a)
    return out
