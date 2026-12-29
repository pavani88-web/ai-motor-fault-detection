"""Draw the evaluation charts from the most recent training run.

Run after train_model.py with:  python scripts/plot_results.py
"""

import json
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw straight to a file, without opening a window

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from motor_fault.train import LABELS, MAIN_MODEL

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "data" / "processed" / "motor_fault.db"
METRICS = ROOT / "reports" / "metrics.json"
FIGURES = ROOT / "reports" / "figures"

BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4"
BLUES = LinearSegmentedColormap.from_list("blues", ["#ffffff", "#cce3fd", "#519ced", "#0e3d7e"])
NAMES = {
    "most_common": "Always guess the\nmost common class",
    "rms_only": "Small tree using\nonly RMS level",
    "logistic_regression": "Logistic regression",
    "random_forest": "Random forest\n(main model)",
}


def draw_leakage_chart(metrics: dict) -> None:
    figure, axis = plt.subplots(figsize=(9, 4.6))
    positions = np.arange(len(NAMES))
    series = [
        ("Unseen fault sizes (honest)", "unseen_fault_sizes", BLUE, -0.19),
        ("Shuffled windows (leaky)", "shuffled_windows", ORANGE, 0.19),
    ]
    for label, evaluation, colour, offset in series:
        values = [metrics[evaluation][name]["average"]["macro_f1"] for name in NAMES]
        bars = axis.bar(positions + offset, values, width=0.35, color=colour, label=label)
        axis.bar_label(bars, fmt="%.2f", fontsize=9, color=INK, padding=2)
    axis.set_xticks(positions, NAMES.values(), fontsize=9, color=INK)
    axis.set_ylim(0, 1.12)
    axis.set_yticks([0, 0.25, 0.5, 0.75, 1])
    axis.set_ylabel("Macro F1, three fault types", color=MUTED, fontsize=9)
    axis.grid(axis="y", color=GRID, linewidth=0.8)
    axis.set_axisbelow(True)
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.tick_params(axis="y", colors=MUTED, labelsize=8)
    axis.tick_params(length=0)
    figure.suptitle("Shuffled windows hide the real result", x=0.01, ha="left", color=INK)
    figure.legend(
        loc="upper left", bbox_to_anchor=(0.005, 0.94), ncols=2, frameon=False, fontsize=9
    )
    figure.tight_layout(rect=(0, 0, 1, 0.92))
    figure.savefig(FIGURES / "honest_vs_shuffled.png", dpi=150)
    plt.close(figure)


def draw_confusion_matrices(predictions: pd.DataFrame) -> None:
    folds = list(predictions["fold"].unique())
    figure, axes = plt.subplots(1, len(folds), figsize=(11, 4.4), sharey=True)
    short = [label.replace("_", "\n") for label in LABELS]
    for axis, fold in zip(axes, folds, strict=True):
        rows = predictions[predictions["fold"] == fold]
        counts = pd.crosstab(rows["label"], rows["predicted"]).reindex(
            index=LABELS, columns=LABELS, fill_value=0
        )
        shares = counts.div(counts.sum(axis=1), axis=0).to_numpy()
        axis.imshow(shares, cmap=BLUES, vmin=0, vmax=1)
        for row, column in np.ndindex(counts.shape):
            axis.text(
                column,
                row,
                counts.iat[row, column],
                ha="center",
                va="center",
                fontsize=10,
                color="white" if shares[row, column] > 0.6 else INK,
            )
        axis.set_title(f"Tested on {fold}", fontsize=10, color=INK)
        axis.set_xticks(range(len(LABELS)), short, fontsize=8, color=MUTED)
        axis.set_yticks(range(len(LABELS)), short, fontsize=8, color=MUTED)
        axis.set_xticks(np.arange(-0.5, len(LABELS)), minor=True)
        axis.set_yticks(np.arange(-0.5, len(LABELS)), minor=True)
        axis.grid(which="minor", color="white", linewidth=2)
        axis.tick_params(which="both", length=0)
        axis.spines[:].set_visible(False)
    axes[0].set_ylabel("True condition", color=MUTED, fontsize=9)
    figure.supxlabel("Predicted condition (number of windows)", color=MUTED, fontsize=9)
    figure.suptitle(
        "Random forest on fault sizes it never trained on", x=0.01, ha="left", color=INK
    )
    figure.tight_layout()
    figure.savefig(FIGURES / "confusion_by_fault_size.png", dpi=150)
    plt.close(figure)


def main() -> int:
    if not METRICS.exists() or not DATABASE.exists():
        print("No results yet. Run python scripts/train_model.py first.")
        return 1
    connection = sqlite3.connect(DATABASE)
    try:
        predictions = pd.read_sql_query(
            "SELECT fold, label, predicted FROM predictions "
            "JOIN windows USING (window_id) JOIN recordings USING (file_id) "
            "WHERE run_id = (SELECT MAX(run_id) FROM runs) "
            "AND evaluation = 'unseen_fault_sizes' AND model = ? ORDER BY fold, window_id",
            connection,
            params=[MAIN_MODEL],
        )
    except pd.errors.DatabaseError:
        print("No predictions in the database. Run python scripts/train_model.py first.")
        return 1
    finally:
        connection.close()
    draw_leakage_chart(json.loads(METRICS.read_text(encoding="utf-8")))
    draw_confusion_matrices(predictions)
    print("Saved honest_vs_shuffled.png and confusion_by_fault_size.png in reports/figures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
