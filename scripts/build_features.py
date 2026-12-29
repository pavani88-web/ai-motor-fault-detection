"""Calculate features for every window and store them in the database.

Run after build_dataset.py with:  python scripts/build_features.py
"""

import sqlite3
from pathlib import Path

import pandas as pd
import yaml

from motor_fault.bearing import defect_multiples
from motor_fault.database import read_features, read_windows, save_features
from motor_fault.features import window_features
from motor_fault.prepare import load_signal, to_target_rate

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DATABASE = ROOT / "data" / "processed" / "motor_fault.db"


def main() -> int:
    if not DATABASE.exists():
        print("No database yet. Run python scripts/build_dataset.py first.")
        return 1

    bearing = yaml.safe_load((ROOT / "config" / "project.yaml").read_text(encoding="utf-8"))[
        "bearing"
    ]
    multiples = defect_multiples(
        bearing["ball_diameter_in"],
        bearing["pitch_diameter_in"],
        bearing["ball_count"],
        bearing["contact_angle_deg"],
    )
    signal_names = pd.read_csv(ROOT / "data" / "manifest.csv", index_col="file_id")[
        "signal_variable"
    ]

    connection = sqlite3.connect(DATABASE)
    rows = []
    for file_id, windows in read_windows(connection).groupby("file_id"):
        first = windows.iloc[0]
        signal = load_signal(RAW / f"{file_id}.mat", signal_names[file_id])
        signal = to_target_rate(signal, int(first["original_rate_hz"]), int(first["rate_hz"]))
        for row in windows.itertuples():
            piece = signal[row.start_sample : row.start_sample + row.length]
            features = window_features(piece, row.rate_hz, row.rpm, multiples)
            rows.append({"window_id": row.window_id, **features})
    save_features(connection, pd.DataFrame(rows))
    table = read_features(connection)
    connection.close()

    # Middle value per fault. For each fault, its own envelope column should be the largest.
    summary = (
        table.fillna({"fault_diameter_in": 0})
        .groupby(["label", "fault_diameter_in"])[
            ["rms", "kurtosis", "envelope_outer", "envelope_inner", "envelope_ball"]
        ]
        .median()
        .round(2)
    )
    print(summary.to_string())
    print(f"\nSaved {len(rows)} rows of features.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
