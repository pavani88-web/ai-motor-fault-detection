"""Train on drive-end faults and test once on fan-end faults (Stage 4b).

Run after build_features.py with:  python scripts/evaluate_fan_end.py
The plan in docs/11-improvement-plan.md was fixed before any fan-end file was opened.
"""

import json
import sqlite3
from pathlib import Path

import pandas as pd
import yaml

from motor_fault.bearing import DefectFrequencies, defect_multiples
from motor_fault.database import read_features
from motor_fault.download import download_recording
from motor_fault.features import window_features
from motor_fault.patterns import PATTERN_NAMES, pattern_features
from motor_fault.prepare import load_rpm, load_signal, to_target_rate, window_starts
from motor_fault.train import (
    BASELINES,
    LABELS,
    make_models,
    predict_folds,
    score,
    score_by_fold,
    unseen_size_folds,
)

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DATABASE = ROOT / "data" / "processed" / "motor_fault.db"
RESULTS = ROOT / "reports" / "metrics_fan_end.json"
FAN_END = defect_multiples(0.2656, 1.122, 8)  # 6203-2RS JEM SKF
IMPROVED = "improved_forest"
REQUIRED_MARGIN = 0.10


def describe(row, target_hz: int, window: int, multiples: DefectFrequencies) -> list[dict]:
    """Return one row of old and new features for every window of a recording."""
    path = RAW / f"{row.file_id}.mat"
    signal = to_target_rate(load_signal(path, row.signal_variable), row.sample_rate_hz, target_hz)
    rpm = load_rpm(path, row.signal_variable) or float(row.nominal_rpm)
    rows = []
    for start in window_starts(len(signal), window):
        piece = signal[start : start + window]
        rows.append(
            {
                "file_id": row.file_id,
                "label": row.label,
                "fault_diameter_in": row.fault_diameter_in,
                "load_hp": row.load_hp,
                "start_sample": start,
                **window_features(piece, target_hz, rpm, multiples),
                **pattern_features(piece, target_hz, rpm, multiples),
            }
        )
    return rows


def main() -> int:
    if not DATABASE.exists():
        print("No database yet. Run build_dataset.py and build_features.py first.")
        return 1
    settings = yaml.safe_load((ROOT / "config" / "project.yaml").read_text(encoding="utf-8"))
    target_hz = settings["signal"]["target_rate_hz"]
    window = settings["signal"]["window_samples"]
    seed = settings["evaluation"]["random_seed"]
    bearing = settings["bearing"]
    drive_end = defect_multiples(
        bearing["ball_diameter_in"],
        bearing["pitch_diameter_in"],
        bearing["ball_count"],
        bearing["contact_angle_deg"],
    )

    manifest = pd.read_csv(ROOT / "data" / "manifest.csv")
    primary = manifest[manifest["use"] == "primary"]
    rows = [
        row for item in primary.itertuples() for row in describe(item, target_hz, window, drive_end)
    ]
    train = pd.DataFrame(rows)

    # Confirm that this training data is the same as in Stage 4.
    connection = sqlite3.connect(DATABASE)
    stored = read_features(connection)
    connection.close()
    stored = stored[stored["use"] == "primary"]
    if len(stored) != len(train):
        print("The database does not match. Run build_dataset.py and build_features.py again.")
        return 1
    train["window_id"] = range(len(train))

    models = make_models(seed)
    models[IMPROVED] = (models["random_forest"][0], PATTERN_NAMES)
    results = {
        "drive_end_unseen_sizes": {
            name: score_by_fold(predict_folds(train, unseen_size_folds(train), model, columns))
            for name, (model, columns) in models.items()
        }
    }

    fan = pd.read_csv(ROOT / "data" / "manifest_fan_end.csv")
    for number, item in enumerate(fan.itertuples(), start=1):
        download_recording(item.url, item.sha256, RAW / f"{item.file_id}.mat")
        print(f"[{number}/{len(fan)}] {item.name} ready")
    rows = [row for item in fan.itertuples() for row in describe(item, target_hz, window, FAN_END)]
    test = pd.DataFrame(rows)

    results["fan_end"] = {}
    for name, (model, columns) in models.items():
        fitted = model.fit(train[columns], train["label"])
        predictions = test[["label", "fault_diameter_in"]].assign(
            predicted=fitted.predict(test[columns])
        )
        by_size = {}
        for size, group in predictions.dropna().groupby("fault_diameter_in"):
            by_size[f"{size:.3f} inch"] = score(
                pd.concat([group, predictions[predictions["label"] == "normal"]])
            )["macro_f1"]
        counts = pd.crosstab(predictions["label"], predictions["predicted"])
        counts = counts.reindex(index=LABELS, columns=LABELS, fill_value=0)
        results["fan_end"][name] = {
            **score(predictions),
            "macro_f1_by_size": by_size,
            "counts": {label: counts.loc[label].astype(int).to_dict() for label in LABELS},
        }

    scores = {name: values["macro_f1"] for name, values in results["fan_end"].items()}
    margin = scores[IMPROVED] - max(scores[name] for name in BASELINES)
    results["target"] = {
        "margin_over_best_baseline": margin,
        "required_margin": REQUIRED_MARGIN,
        "passed": margin >= REQUIRED_MARGIN,
    }
    RESULTS.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    print("\nMacro F1 over the three fault types (1 is perfect):\n")
    print(f"{'model':<22}{'drive end, unseen sizes':>25}{'fan end, new bearings':>23}")
    for name, value in scores.items():
        old = results["drive_end_unseen_sizes"][name]["average"]["macro_f1"]
        print(f"{name:<22}{old:>25.2f}{value:>23.2f}")
    verdict = "passed" if results["target"]["passed"] else "missed"
    print(f"\nTarget {verdict}: {margin:+.2f} compared with the best baseline on fan-end data.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
