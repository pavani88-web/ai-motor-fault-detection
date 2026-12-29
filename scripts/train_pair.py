"""Train the two models used by the dashboard.

Run after build_dataset.py with:  python scripts/train_pair.py
"""

from pathlib import Path

import joblib
import pandas as pd
import yaml

from motor_fault.bearing import defect_multiples
from motor_fault.pairing import describe_window, train_pair
from motor_fault.prepare import load_rpm, load_signal, to_target_rate, window_starts

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PAIR = ROOT / "models" / "pair.joblib"


def training_table() -> tuple[pd.DataFrame, dict]:
    """Return features for every primary drive-end window, and the project settings."""
    settings = yaml.safe_load((ROOT / "config" / "project.yaml").read_text(encoding="utf-8"))
    rate, size = settings["signal"]["target_rate_hz"], settings["signal"]["window_samples"]
    bearing = settings["bearing"]
    multiples = defect_multiples(
        bearing["ball_diameter_in"],
        bearing["pitch_diameter_in"],
        bearing["ball_count"],
        bearing["contact_angle_deg"],
    )
    manifest = pd.read_csv(ROOT / "data" / "manifest.csv")
    rows = []
    for item in manifest[manifest["use"] == "primary"].itertuples():
        path = RAW / f"{item.file_id}.mat"
        signal = to_target_rate(load_signal(path, item.signal_variable), item.sample_rate_hz, rate)
        rpm = load_rpm(path, item.signal_variable) or float(item.nominal_rpm)
        for start in window_starts(len(signal), size):
            features = describe_window(signal[start : start + size], rate, rpm, multiples)
            rows.append({"label": item.label, **features})
    return pd.DataFrame(rows), settings


def main() -> int:
    if not (RAW / "97.mat").exists():
        print("No recordings yet. Run python scripts/build_dataset.py first.")
        return 1
    table, settings = training_table()
    joblib.dump(train_pair(table, settings["evaluation"]["random_seed"]), PAIR)
    print(f"Trained on {len(table)} drive-end windows. Saved models/pair.joblib")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
