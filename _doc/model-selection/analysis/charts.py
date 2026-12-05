"""Draw the model-selection figures from the measures tables.

    uv run --with matplotlib python analysis/charts.py        (run from _doc/model-selection)
"""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

INK, MUTED, GRID, BLUE, FLAG = "#191919", "#666666", "#e4e4e4", "#257de0", "#fbe3d6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.edgecolor": GRID,
                     "svg.fonttype": "none"})


def short(model: str) -> str:
    return model.split("/")[1].replace("-30b-a3b-reasoning", "").replace(":free", " (free)")


def num(v: str):
    return float(v) if v not in ("", None) else None


def grid(path: str, columns: list, title: str, note: str, out: str, order_key) -> None:
    """A table of numbers, one row per model. A cell is tinted when it misses the stage 2 pass mark."""
    rows = sorted(csv.DictReader(open(path)), key=order_key)
    w = [3.1] + [1.15] * len(columns)
    fig_w, fig_h = sum(w) * 0.95, 0.30 * len(rows) + 1.9
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.set_xlim(0, sum(w)); ax.set_ylim(len(rows) + 0.2, -1.9); ax.axis("off")
    x0 = [sum(w[:i]) for i in range(len(w))]
    for j, (head, _, _, _) in enumerate(columns):
        ax.text(x0[j + 1] + w[j + 1] / 2, -0.25, head, ha="center", va="bottom", fontsize=8, color=MUTED, linespacing=1.15)
    for i, r in enumerate(rows):
        ax.text(0.05, i + 0.5, short(r["model"]), va="center", fontsize=9)
        ax.plot([0, sum(w)], [i, i], color=GRID, lw=0.6)
        for j, (_, key, fails, fmt) in enumerate(columns):
            v = num(r.get(key, ""))
            if v is None:
                ax.text(x0[j + 1] + w[j + 1] / 2, i + 0.5, "none", ha="center", va="center", color=MUTED, fontsize=8)
                continue
            if fails and fails(v):
                ax.add_patch(Rectangle((x0[j + 1] + 0.04, i + 0.06), w[j + 1] - 0.08, 0.88, color=FLAG, lw=0))
            ax.text(x0[j + 1] + w[j + 1] / 2, i + 0.5, fmt(v), ha="center", va="center", fontsize=9)
    ax.plot([0, sum(w)], [len(rows), len(rows)], color=GRID, lw=0.6)
    fig.text(0.02, 0.985, title, fontsize=11, fontweight="bold", va="top")
    fig.text(0.02, 0.012, note, fontsize=7.5, color=MUTED, va="bottom", linespacing=1.3)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.93, bottom=0.11 if len(rows) > 12 else 0.2)
    for ext in ("png", "svg"):
        fig.savefig(f"charts/{out}.{ext}", dpi=200, facecolor="white")
    plt.close(fig)


def pct(v): return f"{v:.0f}%"
def pts(v): return f"{v:.1f}"
def cents(v): return "free" if v == 0 else f"{v:.2f}"


def scatter(path: str, out: str) -> None:
    rows = list(csv.DictReader(open(path)))
    fig, ax = plt.subplots(figsize=(7.2, 4.3))
    for r in rows:
        x, y = float(r["cents_per_trial"]), float(r["right_pct"])
        ok = (float(r["answered_pct"]) >= 95 and float(r["invented_sound_pct"]) <= 5 and float(r["stable_pct"]) >= 90
              and all(float(v) >= 90 for k, v in r.items() if k.startswith("right_pct: ") and v))
        ax.scatter([x], [y], s=70, facecolor=BLUE if ok else "white", edgecolor=BLUE, linewidth=1.8, zorder=3)
        dy = {"muse-ember": 9, "qwen4-35b-a3b": -13, "kimi-k3.1-pro": -13, "muse-wonder": 9, "gemini-3.8-flash": 9}.get(short(r["model"]), 9)
        ax.annotate(short(r["model"]), (x, y), xytext=(0, dy), textcoords="offset points", ha="center", fontsize=8.5)
    ax.set_xscale("log"); ax.set_xticks([0.05, 0.1, 0.2, 0.5, 1, 2]); ax.set_xticklabels(["0.05", "0.1", "0.2", "0.5", "1", "2"])
    ax.set_xlim(0.04, 3.6); ax.set_ylim(55, 104); ax.set_yticks([60, 70, 80, 90, 100]); ax.set_yticklabels(["60%", "70%", "80%", "90%", "100%"])
    ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.minorticks_off(); ax.tick_params(length=0, colors=MUTED)
    ax.set_xlabel("Cost per trial, US cents (log scale)", color=MUTED); ax.set_ylabel("Right answers, all four tests", color=MUTED)
    ax.scatter([], [], s=70, facecolor=BLUE, edgecolor=BLUE, label="meets the pass marks for answering, scene, sound and stability")
    ax.scatter([], [], s=70, facecolor="white", edgecolor=BLUE, linewidth=1.8, label="misses at least one of them")
    ax.legend(loc="center left", bbox_to_anchor=(0.0, 0.42), frameon=False, fontsize=8)
    fig.suptitle("Stage 2: accuracy against cost", x=0.02, ha="left", fontsize=11, fontweight="bold")
    fig.text(0.02, 0.01, "8 models, 16 personas, 2 viewings, 160 trials per model. A trial with no answer counts as not right.", fontsize=7.5, color=MUTED)
    fig.subplots_adjust(left=0.1, right=0.97, top=0.9, bottom=0.17)
    for ext in ("png", "svg"):
        fig.savefig(f"charts/{out}.{ext}", dpi=200, facecolor="white")
    plt.close(fig)


low = lambda t: (lambda v: v < t)
NOTE = ("Tinted cells miss the pass mark fixed for stage 2: answered 95%, right 90%, invented sound at most 5%, stable 90%, persona 40 points.\n"
        "Invented sound and persona are keyword counts over the reviewers' own text. Persona = uneasy reviewers who express unease minus at-ease reviewers who do.")
grid("stage1-screening/metrics-wide-round.csv", [
    ("Answered", "answered_pct", low(95), pct), ("Drone clip\nright", "right_pct: Drone clip", low(90), pct),
    ("Fixed clip\nright", "right_pct: Fixed clip", low(90), pct), ("OLAF blink\nright", "right_pct: OLAF blink", low(90), pct),
    ("Invented\nsound", "invented_sound_pct", lambda v: v > 5, pct), ("Stable", "stable_pct", low(90), pct),
    ("Persona\n(points)", "persona_gap_points", low(40), pts), ("Cents per\ntrial", "cents_per_trial", None, cents)],
    "Stage 1 screening: 22 models, 8 personas, 48 trials each",
    NOTE + "\nThe OLAF clip was sent at 272×480 in this round. A trial with no answer counts as not right.",
    "stage1-grid", lambda r: (-float(r["right_pct"] or 0), -float(r["persona_gap_points"] or 0)))
grid("stage2-confirmation/metrics.csv", [
    ("Answered", "answered_pct", low(95), pct), ("Drone clip\nright", "right_pct: Drone clip", low(90), pct),
    ("Fixed clip\nright", "right_pct: Fixed clip", low(90), pct), ("Two clips\nright", "right_pct: Which is the drone shot", low(90), pct),
    ("OLAF eyes\nclose right", "right_pct: OLAF eyes close", low(90), pct),
    ("Invented\nsound", "invented_sound_pct", lambda v: v > 5, pct), ("Stable", "stable_pct", low(90), pct),
    ("Persona\n(points)", "persona_gap_points", low(40), pts), ("Cents per\ntrial", "cents_per_trial", None, cents)],
    "Stage 2 confirmation: 8 models, 16 fresh personas, 160 trials each",
    NOTE + "\nA trial with no answer counts as not right.", "stage2-grid",
    lambda r: (-float(r["persona_gap_points"] or 0),))
scatter("stage2-confirmation/metrics.csv", "stage2-accuracy-cost")
