"""Figures of the single-stage run.

    uv run --with matplotlib python analysis/charts.py        (run from _doc/model-selection/single-stage)
"""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

INK, MUTED, GRID, BLUE, FLAG = "#191919", "#666666", "#e4e4e4", "#257de0", "#fbe3d6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.edgecolor": GRID,
                     "svg.fonttype": "none"})
SEATS = (8, 16, 32, 64, 128, 256)
PROBES = [("Expression:\npresent", "Happy face"), ("Expression:\nabsent", "Angry face"), ("Expression:\npaired", "Which looks happier"),
          ("Event\ncount", "Cars at the junction"), ("Temporal:\npaired", "Which is the time-lapse")]


def short(model: str) -> str:
    return model.split("/")[1].replace("-30b-a3b-reasoning", "").replace(":free", " (free)")


def save(fig, out):
    for ext in ("png", "svg"):
        fig.savefig(f"charts/{out}.{ext}", dpi=200, facecolor="white")
    plt.close(fig)


def grid() -> None:
    rows = sorted(csv.DictReader(open("metrics.csv")), key=lambda r: (-float(r["right_pct"]), float(r["cents_per_trial"])))
    pct = lambda v: f"{v:.0f}%"  # noqa: E731
    cols = [("Response\nrate", "answered_pct", lambda v: v < 90, pct)]
    cols += [(h, f"right_pct: {k}", lambda v: v < 90, pct) for h, k in PROBES]
    cols += [("Probe accuracy,\nall five", "right_pct", lambda v: v < 90, pct),
             ("Confabulated\nsound", "did_not_invent_pct", lambda v: v > 5, pct),
             ("Cents per\ntrial", "cents_per_trial", None, lambda v: "free" if v == 0 else f"{v:.2f}")]
    w = [3.1] + [1.2] * len(cols)
    fig, ax = plt.subplots(figsize=(sum(w) * 0.95, 0.30 * len(rows) + 1.9))
    ax.set_xlim(0, sum(w)); ax.set_ylim(len(rows) + 0.2, -1.9); ax.axis("off")
    x0 = [sum(w[:i]) for i in range(len(w))]
    for j, (head, *_) in enumerate(cols):
        ax.text(x0[j + 1] + w[j + 1] / 2, -0.25, head, ha="center", va="bottom", fontsize=8, color=MUTED, linespacing=1.15)
    for i, r in enumerate(rows):
        ax.text(0.05, i + 0.5, short(r["model"]), va="center", fontsize=9)
        ax.plot([0, sum(w)], [i, i], color=GRID, lw=0.6)
        for j, (_, key, fails, fmt) in enumerate(cols):
            v = float(r[key] or 0)
            if key == "did_not_invent_pct":
                if float(r["answered_pct"]) == 0:
                    ax.text(x0[j + 1] + w[j + 1] / 2, i + 0.5, "none", ha="center", va="center", color=MUTED, fontsize=8)
                    continue
                v = 100 - v
            if fails and fails(v):
                ax.add_patch(Rectangle((x0[j + 1] + 0.04, i + 0.06), w[j + 1] - 0.08, 0.88, color=FLAG, lw=0))
            ax.text(x0[j + 1] + w[j + 1] / 2, i + 0.5, fmt(v), ha="center", va="center", fontsize=9)
    ax.plot([0, sum(w)], [len(rows)] * 2, color=GRID, lw=0.6)
    fig.text(0.02, 0.985, "Perceptual calibration battery: 22 models, 5 probes, 80 trials each", fontsize=11, fontweight="bold", va="top")
    fig.text(0.02, 0.012, "Tinted cells miss the pass mark: 90% for response rate and accuracy, at most 5% for confabulated sound. "
             "A trial with no answer counts as not right.\nConfabulated sound: answers that report a sound on the three silent probes (keyword count). "
             "16 answers per model per probe, so one answer is 6 points.", fontsize=7.5, color=MUTED, va="bottom", linespacing=1.3)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.93, bottom=0.11)
    save(fig, "battery-grid")


def board() -> None:
    rows = list(csv.DictReader(open("board-analysis.csv")))
    sets = list(dict.fromkeys(r["set"] for r in rows))
    style = {sets[0]: (MUTED, "o", "Case 1: all 22 models"), sets[1]: (BLUE, "s", "Case 2: the 12 accurate models"),
             sets[2]: (INK, "^", "Case 3: the 7 of them at or below 0.5 cents")}
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.2, 4.2), gridspec_kw={"width_ratios": [1.25, 1]})
    for k, s in enumerate(sets):
        col, mk, lab = style[s]
        ys = [float(next(r for r in rows if r["set"] == s and r["probe"] == p)["members_right_pct"]) for _, p in PROBES]
        a.scatter([i + (k - 1) * 0.2 for i in range(5)], ys, s=46, color=col, marker=mk, zorder=3, label=lab,
                  edgecolor="white", linewidth=1)
        r = next(r for r in rows if r["set"] == s and r["probe"] == "Cars at the junction")
        b.plot(SEATS, [float(r[f"boards_right_pct_{n}"]) for n in SEATS], color=col, marker=mk, lw=2, ms=7,
               markeredgecolor="white")
    a.axhline(50, color=MUTED, lw=0.8, ls=(0, (3, 3)))
    a.text(4.45, 51.5, "majority line", ha="right", fontsize=7.5, color=MUTED)
    a.set_xticks(range(5)); a.set_xticklabels([h for h, _ in PROBES], fontsize=8)
    a.set_ylim(26, 104); a.set_yticks([50, 60, 70, 80, 90, 100]); a.set_yticklabels([f"{v}%" for v in (50, 60, 70, 80, 90, 100)])
    a.set_title("Members that gave the right answer", loc="left", fontsize=9.5, color=INK)
    a.legend(loc="lower left", frameon=False, fontsize=8)
    b.set_xscale("log", base=2); b.set_xticks(SEATS); b.set_xticklabels([str(n) for n in SEATS]); b.minorticks_off()
    b.set_ylim(90, 100.6); b.set_yticks([90, 92, 94, 96, 98, 100]); b.set_yticklabels([f"{v}%" for v in (90, 92, 94, 96, 98, 100)])
    b.set_xlabel("Seats on the board", color=MUTED)
    b.set_title("Boards that reach the right answer, event-count probe", loc="left", fontsize=9.5, color=INK)
    low = float(next(r for r in rows if r["set"] == sets[0] and r["probe"] == "Cars at the junction")["boards_right_pct_8"])
    b.annotate(f"all 22: {low}% at 8 seats", (8, low), xytext=(10, -2), textcoords="offset points", fontsize=8, color=MUTED, va="center")
    for ax in (a, b):
        ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True); ax.tick_params(length=0, colors=MUTED)
        for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    fig.suptitle("From members to the board: above 32 seats every board reaches the same answer", x=0.02, ha="left",
                 fontsize=11, fontweight="bold")
    fig.text(0.02, 0.01, "Left: share of all trials answered correctly (no answer counts as not right). Right: 5,000 random boards per size, seats drawn "
             "from the same trials, simple majority of valid votes.\nOn the other four probes every simulated board of every size was right. "
             "The right panel's axis starts at 90%.", fontsize=7.5, color=MUTED, linespacing=1.3)
    fig.subplots_adjust(left=0.06, right=0.98, top=0.84, bottom=0.2, wspace=0.16)
    save(fig, "members-to-board")


def cost() -> None:
    rows = [r for r in csv.DictReader(open("metrics.csv")) if float(r["answered_pct"]) > 0]
    fig, ax = plt.subplots(figsize=(8.2, 5.2))
    top = sorted((r for r in rows if float(r["right_pct"]) >= 90), key=lambda r: float(r["cents_per_trial"]))
    cycle = [(0, 9), (0, -14), (0, 21), (0, -26)]
    off = {short(r["model"]): cycle[i % 4] for i, r in enumerate(top)}
    off.update({"glimpse": (0, -14), "nemotron-3.5-super-vl (free)": (40, -14), "nemotron-3-nano-omni (free)": (40, 9),
                "ling-3.0-flash-vl": (0, -14), "perceptron-mk1.5": (0, -14), "nemotron-3.5-super-vl": (0, -14)})
    for r in rows:
        x, y = max(float(r["cents_per_trial"]), 0.012), float(r["right_pct"])
        ok = y >= 90
        ax.scatter([x], [y], s=64, facecolor=BLUE if ok else "white", edgecolor=BLUE, linewidth=1.8, zorder=3)
        if ok:
            ax.annotate(short(r["model"]), (x, y), xytext=(1, 7), textcoords="offset points", ha="left", va="bottom", fontsize=8,
                        rotation=62, rotation_mode="anchor")
        else:
            ax.annotate(short(r["model"]), (x, y), xytext=off.get(short(r["model"]), (0, 9)), textcoords="offset points", ha="center", fontsize=8)
    ax.axhline(90, color=MUTED, lw=0.8, ls=(0, (3, 3))); ax.text(0.0085, 87.6, "90% pass mark", ha="left", fontsize=7.5, color=MUTED)
    ax.set_xscale("log"); ax.set_xticks([0.012, 0.05, 0.1, 0.2, 0.5, 1, 2]); ax.set_xticklabels(["free", "0.05", "0.1", "0.2", "0.5", "1", "2"])
    ax.minorticks_off(); ax.set_xlim(0.008, 3.2); ax.set_ylim(36, 128)
    ax.set_yticks([40, 50, 60, 70, 80, 90, 100]); ax.set_yticklabels([f"{v}%" for v in (40, 50, 60, 70, 80, 90, 100)])
    ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True); ax.tick_params(length=0, colors=MUTED)
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.set_xlabel("Cost per trial, US cents (log scale)", color=MUTED); ax.set_ylabel("Probe accuracy, all five probes", color=MUTED)
    fig.suptitle("Accuracy against cost: paying more does not buy accuracy", x=0.02, ha="left", fontsize=11, fontweight="bold")
    fig.text(0.02, 0.01, "20 models that answered (Nova and Reka gave no answer). Filled: at or above the 90% pass mark. 80 trials per model.",
             fontsize=7.5, color=MUTED)
    fig.subplots_adjust(left=0.09, right=0.97, top=0.9, bottom=0.16)
    save(fig, "accuracy-cost")


grid(); board(); cost()
