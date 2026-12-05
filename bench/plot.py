import csv
import logging
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter

BENCH = Path(__file__).parent
RESULTS = BENCH / "results.csv"
IMAGES = BENCH.parent / "docs" / "img"
TIMEOUT = 5.0

FONT = ["Arial", "Liberation Sans", "DejaVu Sans"]
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

# The plot area fades from dark grey at the top to light grey at the bottom.
BACKGROUND = LinearSegmentedColormap.from_list("", ["#8C8C8C", "#F2F2F2"])

# name in the CSV: (label, colour, marker)
ENGINES = {
    "re": ("Python re", "#000080", "s"),
    "naive": ("naive backtracker", "#FF0000", "D"),
    "backtrack": ("tutorial backtracker", "#800080", "^"),
    "nfa": ("NFA", "#008000", "o"),
    "dfa": ("lazy DFA", "#0099CC", "v"),
}


def load():
    with RESULTS.open() as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["n"] = int(row["n"])
        row["seconds"] = float(row["seconds"]) if row["seconds"] else None
    return rows


def runs(rows, pattern, engine):
    return [r for r in rows if r["pattern"] == pattern and r["engine"] == engine]


def describe(run):
    if run is None:
        return "-"
    if run["status"] != "ok":
        return run["status"]
    if run["seconds"] < 0.001:
        return "< 1 ms"
    return f"{run['seconds'] * 1000:,.0f} ms"


def run_at(rows, pattern, engine, n):
    for run in runs(rows, pattern, engine):
        if run["n"] == n or run["status"] != "ok":
            return run
    return None


def last_re_success(rows, pattern):
    finished = [r for r in runs(rows, pattern, "re") if r["status"] == "ok"]
    return finished[-1]


def human_time(seconds, _position):
    if seconds >= 1:
        return f"{seconds:g} s"
    return f"{seconds * 1000:g} ms"


def plot(rows, pattern):
    regex = runs(rows, pattern, "re")[0]["regex"]
    plt.rcParams["font.family"] = FONT
    fig, ax = plt.subplots(figsize=(6.4, 4.8), dpi=150)

    ax.imshow(
        [[0], [1]],
        cmap=BACKGROUND,
        extent=(0, 1, 0, 1),
        transform=ax.transAxes,
        aspect="auto",
        interpolation="bicubic",
        zorder=0,
    )

    for engine, (label, colour, marker) in ENGINES.items():
        engine_runs = runs(rows, pattern, engine)
        ok = [r for r in engine_runs if r["status"] == "ok"]
        ax.plot(
            [r["n"] for r in ok],
            [r["seconds"] for r in ok],
            color=colour,
            marker=marker,
            markersize=4,
            linewidth=1.5,
            label=label,
            zorder=3,
        )
        failed = engine_runs[-1]
        if failed["status"] != "ok":
            y = failed["seconds"] or TIMEOUT
            ax.plot(
                failed["n"], y, marker="x", markersize=7, mew=2, color=colour, zorder=2
            )
            ax.annotate(
                failed["status"],
                (failed["n"], y),
                xytext=(5, 4),
                textcoords="offset points",
                fontsize=7,
            )

    ax.axhline(TIMEOUT, color="black", linewidth=0.8, linestyle="--", zorder=2)
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(FuncFormatter(human_time))
    ax.grid(True, axis="y", which="major", color="#404040", linewidth=0.6, zorder=1)
    ax.tick_params(labelsize=8, direction="out", length=4)
    for spine in ax.spines.values():
        spine.set_color("#404040")

    fig.suptitle(f"ReDoS benchmark: {regex}", fontsize=12, fontweight="bold")
    ax.set_title("Seconds (log scale)", loc="left", fontsize=8)
    ax.set_xlabel("Input length (characters)", fontsize=8)
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.14),
        ncol=3,
        frameon=False,
        fontsize=8,
    )
    fig.tight_layout()
    fig.savefig(IMAGES / f"{pattern}.png", facecolor="white")
    plt.close(fig)


def table(rows, patterns):
    labels = [label for label, _, _ in ENGINES.values()]
    lines = [
        "| pattern | n | " + " | ".join(labels) + " |",
        "|" + " --- |" * (len(labels) + 2),
    ]
    for pattern in patterns:
        best = last_re_success(rows, pattern)
        cells = [describe(run_at(rows, pattern, e, best["n"])) for e in ENGINES]
        regex = best["regex"].replace("|", "\\|")
        lines.append(f"| `{regex}` | {best['n']} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main():
    IMAGES.mkdir(parents=True, exist_ok=True)
    rows = load()
    patterns = list(dict.fromkeys(r["pattern"] for r in rows))
    for pattern in patterns:
        plot(rows, pattern)
    print(table(rows, patterns))


if __name__ == "__main__":
    main()
