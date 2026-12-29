"""Draw the fan-end test chart.

Run after evaluate_fan_end.py with:  python scripts/plot_fan_end.py
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw straight to a file, without opening a window

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
BLUE, INK, MUTED, GRID = "#257de0", "#191919", "#666666", "#e4e4e4"
NAMES = {
    "rms_only": "Small tree, RMS only",
    "logistic_regression": "Logistic regression",
    "random_forest": "First random forest",
    "improved_forest": "Improved forest",
}


def main() -> int:
    source = ROOT / "reports" / "metrics_fan_end.json"
    if not source.exists():
        print("Run python scripts/evaluate_fan_end.py first.")
        return 1
    results = json.loads(source.read_text(encoding="utf-8"))["fan_end"]
    panels = [
        ("Naming the fault type (macro F1)\nhigher is better", "macro_f1", "{:.2f}"),
        ("Normal windows called faulty\nlower is better", "normals_called_faulty", "{:.0%}"),
    ]
    figure, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for axis, (title, key, style) in zip(axes, panels, strict=True):
        values = [results[name][key] for name in NAMES]
        bars = axis.barh(list(NAMES.values()), values, height=0.55, color=BLUE)
        axis.bar_label(bars, [style.format(v) for v in values], fontsize=9, color=INK, padding=3)
        axis.set_title(title, loc="left", fontsize=10, color=INK)
        axis.set_xlim(0, 1.1)
        axis.set_xticks([0, 0.5, 1], [style.format(v) for v in (0, 0.5, 1)])
        axis.grid(axis="x", color=GRID, linewidth=0.8)
        axis.set_axisbelow(True)
        axis.spines[["top", "right", "bottom"]].set_visible(False)
        axis.tick_params(axis="x", colors=MUTED, labelsize=8)
        axis.tick_params(axis="y", labelsize=9, labelcolor=INK)
        axis.tick_params(length=0)
    axes[0].invert_yaxis()
    figure.suptitle(
        "On new bearings, the improved model names faults well but raises false alarms",
        x=0.01,
        ha="left",
        fontsize=12,
        color=INK,
    )
    figure.tight_layout()
    figure.savefig(ROOT / "reports" / "figures" / "fan_end_test.png", dpi=150)
    print("Saved reports/figures/fan_end_test.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
