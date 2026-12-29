"""Draw envelope spectra of real recordings with the calculated fault frequencies.

Run after build_dataset.py with:  python scripts/plot_spectra.py
"""

import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw straight to a file, without opening a window

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

from motor_fault.bearing import defect_frequencies_hz, defect_multiples
from motor_fault.database import read_windows
from motor_fault.features import RINGING_BAND_HZ
from motor_fault.prepare import load_signal, to_target_rate
from motor_fault.spectra import envelope_spectrum

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DATABASE = ROOT / "data" / "processed" / "motor_fault.db"
FIGURES = ROOT / "reports" / "figures"

LINE, INK, MUTED, GRID = "#257de0", "#191919", "#666666", "#e4e4e4"

OUTER = ["BPFO", "2×BPFO", "3×BPFO"]

# Output file: (title, [(file number, panel title, bearing part to mark, line labels)])
CHARTS = {
    "envelope_by_class.png": (
        "Envelope spectra at 0 hp: race faults peak where calculated, the ball fault does not",
        [
            (97, "Normal", None, []),
            (105, "Inner race fault, 0.007 inch", "inner_race", ["BPFI", "2×BPFI", "3×BPFI"]),
            (118, "Ball fault, 0.007 inch", "ball", ["2×BSF", "4×BSF", "6×BSF"]),
            (130, "Outer race fault, 0.007 inch", "outer_race", OUTER),
        ],
    ),
    "envelope_outer_race_sizes.png": (
        "Outer race faults at 0 hp: the 0.014 inch fault shows almost no pattern",
        [
            (130, "0.007 inch", "outer_race", OUTER),
            (197, "0.014 inch", "outer_race", OUTER),
            (234, "0.021 inch", "outer_race", OUTER),
        ],
    ),
}


def average_spectrum(windows: pd.DataFrame, signal_name: str) -> tuple[np.ndarray, np.ndarray]:
    """Average the envelope spectra of a recording's windows, relative to background."""
    first = windows.iloc[0]
    signal = load_signal(RAW / f"{first['file_id']}.mat", signal_name)
    signal = to_target_rate(signal, int(first["original_rate_hz"]), int(first["rate_hz"]))
    spectra = []
    for start, length in zip(windows["start_sample"], windows["length"], strict=True):
        piece = signal[start : start + length]
        frequency, amplitude = envelope_spectrum(piece, first["rate_hz"], RINGING_BAND_HZ)
        spectra.append(amplitude)
    average = np.mean(spectra, axis=0)
    shown = (frequency > 0) & (frequency <= 600)
    return frequency[shown], average[shown] / np.median(average[shown])


def main() -> int:
    if not DATABASE.exists():
        print("No database yet. Run python scripts/build_dataset.py first.")
        return 1
    connection = sqlite3.connect(DATABASE)
    windows = read_windows(connection)
    connection.close()
    signal_names = pd.read_csv(ROOT / "data" / "manifest.csv", index_col="file_id")[
        "signal_variable"
    ]
    settings = yaml.safe_load((ROOT / "config" / "project.yaml").read_text(encoding="utf-8"))
    bearing = settings["bearing"]
    multiples = defect_multiples(
        bearing["ball_diameter_in"],
        bearing["pitch_diameter_in"],
        bearing["ball_count"],
        bearing["contact_angle_deg"],
    )

    for file_name, (title, panels) in CHARTS.items():
        figure, axes = plt.subplots(
            len(panels), 1, figsize=(9, 1.9 * len(panels) + 1), sharex=True, sharey=True
        )
        for axis, (file_id, panel_title, part, names) in zip(axes, panels, strict=True):
            recording = windows[windows["file_id"] == file_id]
            frequency, ratio = average_spectrum(recording, signal_names[file_id])
            axis.plot(frequency, ratio, color=LINE, linewidth=1.5)
            axis.set_title(panel_title, loc="left", fontsize=10, color=INK)
            if part:
                defects = defect_frequencies_hz(multiples, recording.iloc[0]["rpm"])
                for harmonic in (1, 2, 3):
                    position = harmonic * getattr(defects, part)
                    axis.axvline(position, color=MUTED, linewidth=1, linestyle=":", zorder=0)
                    axis.annotate(
                        names[harmonic - 1],
                        (position, 1),
                        xycoords=("data", "axes fraction"),
                        xytext=(4, -10),
                        textcoords="offset points",
                        fontsize=8,
                        color=MUTED,
                    )
            axis.set_xlim(0, 600)
            axis.grid(axis="y", color=GRID, linewidth=0.8)
            axis.set_axisbelow(True)
            axis.spines[["top", "right", "left"]].set_visible(False)
            axis.tick_params(colors=MUTED, labelsize=8, length=0)
        axes[0].set_ylim(bottom=0)  # the panels share this axis; set it after all are drawn
        axes[-1].set_xlabel("Frequency (Hz)", color=MUTED, fontsize=9)
        figure.suptitle(title, x=0.01, ha="left", fontsize=12, color=INK)
        figure.supylabel("Height compared with background", color=MUTED, fontsize=9)
        figure.text(
            0.99,
            0.005,
            "Data: CWRU Bearing Data Center. Dotted lines are calculated, not fitted.",
            ha="right",
            fontsize=7,
            color=MUTED,
        )
        figure.tight_layout(rect=(0, 0.02, 1, 1))
        figure.savefig(FIGURES / file_name, dpi=150)
        plt.close(figure)
        print(f"Saved reports/figures/{file_name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
