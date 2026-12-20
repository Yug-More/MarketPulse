"""Render the README from the saved study. No training, network or manuscript writes."""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib as mpl
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OUTPUT = ROOT / "docs/assets/readme"
MARKETS = ("NASDAQ-100", "S&P 500")
HORIZONS = (1, 5, 20)

# Use a self-contained palette so that the SVG is readable as a standalone document too.
PAPER, INK, MUTED, RULE, AXIS = "#f6f8fa", "#182333", "#48596b", "#d4dce4", "#788798"
BLUE, OCHRE, TEAL = "#394db4", "#a64612", "#007269"
DARK = {
    PAPER: "#151b23",
    INK: "#edf2f8",
    MUTED: "#b9c7d7",
    RULE: "#364353",
    AXIS: "#92a0af",
    BLUE: "#a6b5ff",
    OCHRE: "#ffab78",
    TEAL: "#5edbc6",
}


def canvas(width, height):
    fig = Figure(figsize=(width / 72, height / 72), dpi=72, facecolor=PAPER)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, width), ylim=(height, 0))
    ax.set_axis_off()
    return ax


def label(ax, x, y, value, size=14, color=INK, align="left", bold=False):
    ax.text(
        x,
        y,
        str(value),
        fontsize=size,
        color=color,
        ha=align,
        va="center",
        weight="bold" if bold else "normal",
    )


def line(ax, x, y, end, bottom, color=RULE, width=1):
    ax.plot([x, end], [y, bottom], color=color, lw=width, solid_capstyle="butt")


def dot(ax, x, y, color, shape="o"):
    ax.plot(x, y, marker=shape, ms=8, color=color, mec=PAPER, mew=0.8)


def interval(ax, scale, y, low, point, high, color, shape="o"):
    if high < low:
        raise ValueError("Reversed bounds")
    line(ax, scale(low), y, scale(high), y, color, 2)
    for value in (low, high):
        line(ax, scale(value), y - 4, scale(value), y + 4, color, 1.5)
    dot(ax, scale(point), y, color, shape)


def axis(ax, left, right, top, bottom, ticks):
    def scale(v):
        if not ticks[0] <= v <= ticks[-1]:
            raise ValueError(f"Value {v} outside plotted range")
        return left + (v - ticks[0]) / (ticks[-1] - ticks[0]) * (right - left)

    for tick in ticks:
        x = scale(tick)
        line(ax, x, top, x, bottom, AXIS if tick == 0 else RULE, 1.5 if tick == 0 else 1)
        label(ax, x, bottom + 16, str(tick).replace("-", "−"), 13, MUTED, "center")
    return scale


def paired_skill(mobile):
    data = pd.read_csv(RESULTS / "statistical_reliability/comparisons.csv")
    primary = data[data.primary_family].set_index(["dataset", "horizon", "second"])
    if len(primary) != 18 or not primary.index.is_unique or not primary.block_length.eq(20).all():
        raise ValueError("Expected the original 18 primary comparisons")
    ax = canvas(400 if mobile else 820, 750 if mobile else 392)
    legend = [
        ("zero_return", "Zero return", BLUE, "o"),
        ("historical_mean", "Historical mean", OCHRE, "D"),
        ("lstm", "LSTM", TEAL, "s"),
    ]
    for x, (_, name, color, shape) in zip(
        (30, 160, 319) if mobile else (208, 373, 574), legend, strict=True
    ):
        dot(ax, x, 23, color, shape)
        label(ax, x + 12, 23, name, 14, INK, bold=True)

    for i, market in enumerate(MARKETS):
        x = 0 if mobile else 420 * i
        y = 53 + (358 * i if mobile else 0)
        label(ax, x + 17, y, market, 16, bold=True)
        label(ax, x + 384, y, "Holm p", 13, MUTED, "right", True)
        scale = axis(ax, x + 75, x + 315, y + 18, y + 258, range(-15, 16, 5))
        for row, h in enumerate(HORIZONS):
            center = y + 58 + 80 * row
            if row:
                line(ax, x + 17, center - 40, x + 384, center - 40)
            label(ax, x + 34, center - 8, h, 16, INK, "center", True)
            label(ax, x + 34, center + 10, "session" if h == 1 else "sessions", 12, MUTED, "center")
            for j, (key, _, color, shape) in enumerate(legend):
                r = primary.loc[(market, h, key)]
                cy = center + (j - 1) * 23
                interval(
                    ax,
                    scale,
                    cy,
                    100 * r.skill_ci_lower,
                    100 * r.skill_vs_comparator,
                    100 * r.skill_ci_upper,
                    color,
                    shape,
                )
                p = r.holm_p_value
                value = "<0.001" if p < 0.001 else f"{p:.3f}"
                label(ax, x + 384, cy, value, 13, INK if p < 0.05 else MUTED, "right", p < 0.05)
        label(ax, x + 195, y + 309, "MSE reduction by random forest (%)", 14, INK, "center", True)
    return ax


def seed_ranks(mobile):
    """Show every seed, preserving gaps in the set of observed ranks."""
    data = pd.read_csv(RESULTS / "phase10/seed_metrics.csv")
    seeds = json.loads((ROOT / "configs/phase10.json").read_text())["seeds"]
    groups = ["dataset", "horizon", "seed"]
    ranks = data.groupby(groups)["rmse"].rank()
    if not ranks.eq(data["rank"]).all() or not data.n.eq(1260).all():
        raise ValueError("Unexpected selected-fold ranks or sample")
    position = data.set_index([*groups, "model"])["rank"]
    ax = canvas(400 if mobile else 820, 540 if mobile else 275)
    for i, (model, title) in enumerate([("random_forest", "Random forest"), ("lstm", "LSTM")]):
        x = 0 if mobile else 420 * i
        y = 25 + (265 * i if mobile else 0)
        label(ax, x + 17, y, title, 16, bold=True)
        label(ax, x + 386, y, "RMSE rank by seed", 14, MUTED, "right")
        label(ax, x + 107, y + 32, "Sessions", 13, MUTED, "right")
        for j, seed in enumerate(seeds):
            col = x + 145 + j * 54
            label(ax, col, y + 32, seed, 14, MUTED, "center", True)
            for k, market in enumerate(MARKETS):
                for n, h in enumerate(HORIZONS):
                    row = y + 61 + 28 * n + k * 94
                    if j == 0:
                        if n == 1:
                            label(ax, x + 12, row, market, 12, bold=True)
                        label(ax, x + 106, row, h, 14, INK, "right")
                    rank = int(position.loc[(market, h, seed, model)])
                    ax.add_patch(
                        Rectangle(
                            (col - 26, row - 13),
                            52,
                            26,
                            lw=0,
                            color=TEAL,
                            alpha={1: 1, 2: 0.30, 3: 0.21, 4: 0.13, 5: 0.055}[rank],
                        )
                    )
                    label(ax, col, row, rank, 15, PAPER if rank == 1 else INK, "center", True)
    return ax


def calibration(mobile):
    base = RESULTS / "phase11"
    design = json.loads((ROOT / "configs/phase11.json").read_text())
    coverage = pd.read_csv(base / "coverage_uncertainty.csv")
    scores = pd.read_csv(base / "score_comparisons.csv")
    columns = [
        (
            "Coverage minus 90% target",
            "Percentage points",
            coverage,
            "coverage",
            0.9,
            100,
            range(-5, 3),
            BLUE,
        ),
        (
            "Score minus trailing score",
            "Thousandths of a log return",
            scores[scores.primary],
            "mean_loss_difference",
            0,
            1000,
            range(-25, 6, 5),
            TEAL,
        ),
    ]
    ax = canvas(400 if mobile else 820, 690 if mobile else 345)
    for i, (name, unit, table, field, ref, factor, ticks, color) in enumerate(columns):
        selected = table[
            (table.variant == design["primary_variant"])
            & (table.model == "zero_return")
            & (table.nominal == 0.9)
        ]
        data = selected.set_index(["dataset", "horizon"])
        if not data.index.is_unique or len(data) != 6:
            raise ValueError("Expected one record per index and horizon")
        x = 0 if mobile else 420 * i
        y = 25 + (348 * i if mobile else 0)
        label(ax, x + 18, y, name, 16, bold=True)
        label(ax, x + 18, y + 22, unit, 14, MUTED)
        scale = axis(ax, x + 117, x + 372, y + 47, y + 273, ticks)
        for j, market in enumerate(MARKETS):
            cy = y + 55 + j * 120
            label(ax, x + 18, cy, market, 14, bold=True)
            for k, h in enumerate(HORIZONS):
                r = data.loc[(market, h)]
                row = cy + 27 + k * 30
                label(ax, x + 86, row, h, 14, MUTED, "right")
                values = [(r[col] - ref) * factor for col in ("ci_lower", field, "ci_upper")]
                interval(ax, scale, row, *values, color, "D" if i else "o")
        label(ax, x + 86, y + 289, "Sessions", 13, MUTED, "right", True)
    return ax


def walk_forward(mobile):
    # Omit a common training prefix. Remaining spans have equal width per observed session.
    with (ROOT / "data/nasdaq100.csv").open() as source:
        dates = [date.fromisoformat(r[0]) for r in list(csv.reader(source))[3:]]
    plan = json.loads((RESULTS / "walkforward/full/fold_plan.json").read_text())
    folds = [r["sample"] for r in plan if r["dataset"] == "NASDAQ-100" and r["horizon"] == 5][:3]
    h = folds[0]["horizon"]
    start = dates.index(date.fromisoformat(folds[0]["train"]["end_date"])) - 251
    stop = dates.index(date.fromisoformat(folds[-1]["test"]["end_date"])) + 1
    w = 400 if mobile else 820
    ax = canvas(w, 338 if mobile else 326)
    left = 59 if mobile else 90
    unit = (w - 18 - left) / (stop - start)
    for x, (name, color) in zip(
        (22, 117, 220, 318) if mobile else (101, 282, 472, 653),
        [("Train", BLUE), ("Purge", OCHRE), ("Validate", AXIS), ("Test", TEAL)],
        strict=True,
    ):
        ax.add_patch(Rectangle((x, 19), 12, 12, color=color, lw=0))
        label(ax, x + 19, 25, name, 14, bold=True)
    for i, fold in enumerate(folds):
        y = 64 + 38 * i
        label(ax, left - 10, y, f"Fold {i + 1}", 13, MUTED, "right")
        previous_end = None
        for part, color in [("train", BLUE), ("validation", AXIS), ("test", TEAL)]:
            d = fold[part]
            a = dates.index(date.fromisoformat(d["start_date"]))
            b = dates.index(date.fromisoformat(d["end_date"])) + 1
            if b - a != d["n"]:
                raise ValueError("The illustration requires contiguous blocks")
            if part != "train":
                gap = fold[f"purged_before_{part}"]
                if gap != h or a - gap != previous_end:
                    raise ValueError("Unexpected label boundary")
                ax.add_patch(
                    Rectangle(
                        (left + (a - gap - start) * unit, y - 11), gap * unit, 22, color=OCHRE, lw=0
                    )
                )
            ax.add_patch(
                Rectangle(
                    (left + (max(a, start) - start) * unit, y - 11),
                    (b - max(a, start)) * unit,
                    22,
                    color=color,
                    lw=0,
                )
            )
            previous_end = b
        for offset in (5, 10):
            line(ax, left + offset, y + 12, left + offset + 5, y - 12, PAPER, 2)
    line(ax, 18, 171, w - 18, 171)
    test = date.fromisoformat(folds[0]["test"]["start_date"])
    label(ax, 18, 196, f"Fold 1   /   December {test.year}", 15, bold=True)
    label(ax, w - 18, 196, "Session dates", 13, MUTED, "right")
    s = dates.index(test)
    dx = (w - 60) / (2 * h + 1)

    def pos(j):
        return 30 + (j + h + 1) * dx

    y = 255
    for j in range(-h - 1, h + 1):
        x = pos(j)
        color = AXIS if j < -h else OCHRE if j < 0 else TEAL
        if j < h:
            line(ax, x, y, x + dx, y, AXIS)
        dot(ax, x, y, color, "s" if j < 0 else "o")
        label(ax, x, y + 22, dates[s + j].day, 14, INK, "center", j in (0, h))
    for a, b, caption, color in [
        (-h, -1, "5 purged origins", OCHRE),
        (0, h, "5-session return", TEAL),
    ]:
        line(ax, pos(a), 240, pos(a), 233, color, 1.5)
        line(ax, pos(a), 233, pos(b), 233, color, 1.5)
        line(ax, pos(b), 233, pos(b), 240, color, 1.5)
        label(ax, (pos(a) + pos(b)) / 2, 220, caption, 13, color, "center", True)
    for j, caption, align in [
        (-h - 1, "Last validation", "left"),
        (0, "First test", "center"),
        (h, "Target", "right"),
    ]:
        label(ax, pos(j), 307, caption, 13, INK, align, True)
    return ax


def workflow(mobile):
    """Show the saved forecast boundary and the distinct inputs to follow-up studies."""
    w = 400 if mobile else 820
    ax = canvas(w, 504 if mobile else 315)
    mid = w / 2

    def node(x, y, width, title, note, color):
        ax.add_patch(
            Rectangle((x - width / 2, y - 30), width, 60, facecolor=PAPER, edgecolor=RULE, lw=1)
        )
        line(ax, x - width / 2, y - 30, x - width / 2, y + 30, color, 3)
        label(ax, x, y - 10, title, 15, INK, "center", True)
        label(ax, x, y + 12, note, 13, MUTED, "center")

    def down(x, y, end):
        line(ax, x, y, x, end - 4, AXIS, 1.5)
        ax.plot(x, end - 5, marker="v", color=AXIS, ms=5)

    if mobile:
        for i, (title, note, color) in enumerate(
            [
                ("Validate closes", "Data catalog + CSVs", BLUE),
                ("Align origins", "Features + targets", BLUE),
                ("Fit and select per fold", "Purged splits + model grids", TEAL),
                ("Save test forecasts", "Fold CSVs + JSON reports", TEAL),
            ]
        ):
            y = 47 + 77 * i
            if i:
                down(mid, y - 47, y - 31)
            node(mid, y, 288, title, note, color)
        branch = 308
    else:
        for i, (title, note, color) in enumerate(
            [
                ("Validate closes", "Data catalog + CSVs", BLUE),
                ("Align origins", "Features + targets", BLUE),
                ("Fit and select", "Per fold · purged splits", TEAL),
                ("Save forecasts", "Fold CSVs + JSON", TEAL),
            ]
        ):
            x = 110 + 200 * i
            node(x, 55, 177, title, note, color)
            if i:
                line(ax, x - 111, 55, x - 94, 55, AXIS, 1.5)
                ax.plot(x - 95, 55, marker=">", color=AXIS, ms=5)
        line(ax, 710, 85, 710, 109, AXIS, 1.5)
        line(ax, 710, 109, mid, 109, AXIS, 1.5)
        branch = 109
    down(mid, branch, branch + 21)
    node(mid, branch + 52, 310, "Pooled test predictions", "predictions.csv.gz", TEAL)
    line(ax, mid, branch + 82, mid, branch + 105, AXIS, 1.5)
    delta = 91 if mobile else 188
    line(ax, mid - delta, branch + 105, mid + delta, branch + 105, AXIS, 1.5)
    for i, (title, note) in enumerate(
        [("Paired errors", "HAC + bootstrap"), ("Interval scores", "Mature residuals")]
    ):
        x = mid + delta * (2 * i - 1)
        down(x, branch + 105, branch + 125)
        node(x, branch + 156, 171 if mobile else 296, title, note, BLUE)
    return ax


PLOTS = {
    "paired-skill": (paired_skill, "Random forest MSE reduction against each comparator"),
    "walk-forward": (walk_forward, "NASDAQ-100 five-session folds and first test boundary"),
    "seed-ranks": (seed_ranks, "Selected-fold RMSE ranks for five fixed seeds"),
    "intervals": (calibration, "Adaptive coverage and score for zero-return 90% intervals"),
    "workflow": (workflow, "From the two stored histories to paired and interval analyses"),
}


def svg(ax, title):
    # Use unitless CSS pixels, selectable labels and fixed IDs. Keep no local or build metadata.
    buf = io.StringIO()
    ax.figure.savefig(buf, format="svg", metadata={"Creator": None, "Date": None})
    raw = buf.getvalue()
    raw = raw[raw.index("<svg ") :]
    raw = re.sub(r'(width|height)="([.0-9]+)pt"', r'\1="\2"', raw)
    rules = [
        f'[style*="{attr}: {light}"] {{{attr}: {dark} !important}}'
        for light, dark in DARK.items()
        for attr in ("fill", "stroke")
    ]
    head = (
        "<title>"
        + escape(title)
        + "</title>\n<style>\ntext{font-family:Arial,sans-serif!important}\n"
    )
    head += "@media (prefers-color-scheme: dark) {\n" + "\n".join(rules) + "\n}\n</style>"
    raw = "\n".join(s.rstrip() for s in raw.splitlines()) + "\n"
    return re.sub(r"<metadata>.*?</metadata>", head, raw, flags=re.S).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with mpl.rc_context(
        {
            "svg.fonttype": "none",
            "svg.hashsalt": "marketpulse-readme",
            "font.family": "DejaVu Sans",
            "text.usetex": False,
        }
    ):
        for name, (plot, title) in PLOTS.items():
            for mobile in (False, True):
                path = args.output / (name + ("-mobile" if mobile else "") + ".svg")
                path.write_bytes(svg(plot(mobile), title))
                print(path.name)


if __name__ == "__main__":
    main()
