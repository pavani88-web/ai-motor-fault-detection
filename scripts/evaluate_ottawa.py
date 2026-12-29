"""Test the two-model pairing once on a different machine (University of Ottawa).

Run after train_pair.py with:  python scripts/evaluate_ottawa.py
The plan in docs/13-ottawa-plan.md was fixed before any of this data was opened.
"""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.io import loadmat
from train_pair import training_table

from motor_fault.bearing import defect_multiples
from motor_fault.download import download_recording
from motor_fault.features import FEATURE_NAMES
from motor_fault.pairing import describe_window, predict_pair
from motor_fault.patterns import PATTERN_NAMES
from motor_fault.prepare import to_target_rate, window_starts
from motor_fault.train import LABELS, make_models, score

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "data" / "raw" / "ottawa"
RATE_HZ = 42_000
STANDARD_GRAVITY = 9.80665  # Ottawa uses m/s^2, and CWRU uses g
BEARING = defect_multiples(6.77, 28.50, 8)  # NSK 6203ZZ and FAFNIR 203KD, in mm
REQUIRED_MARGIN = 0.10
MOST_FALSE_ALARMS = 0.10
MOST_MISSED_FAULTS = 0.10


def load_ottawa(path: Path) -> tuple[np.ndarray, float]:
    """Return acceleration in g and shaft speed in rpm.

    Each file holds one table: acceleration, sound, speed, load and temperature. Speed
    and load appear only in its first row.
    """
    (table,) = [value for name, value in loadmat(path).items() if not name.startswith("__")]
    signal, rpm = np.asarray(table[:, 0], dtype=float), float(table[0, 2])
    if not np.isfinite(signal).all() or not 0 < rpm < 10_000:
        raise ValueError(f"{path.name} has missing values or an impossible speed.")
    return signal / STANDARD_GRAVITY, rpm


def main() -> int:
    pair_file = ROOT / "models" / "pair.joblib"
    if not pair_file.exists():
        print("Run python scripts/train_pair.py first.")
        return 1
    train, settings = training_table()
    rate, size = settings["signal"]["target_rate_hz"], settings["signal"]["window_samples"]

    manifest = pd.read_csv(ROOT / "data" / "manifest_ottawa.csv")
    rows = []
    for number, item in enumerate(manifest.itertuples(), start=1):
        path = FOLDER / f"{item.name}.mat"
        download_recording(item.url, item.sha256, path)
        signal, rpm = load_ottawa(path)
        signal = to_target_rate(signal, RATE_HZ, rate)
        for start in window_starts(len(signal), size):
            features = describe_window(signal[start : start + size], rate, rpm, BEARING)
            rows.append(
                {
                    "name": item.name,
                    "label": item.label,
                    "stage": item.stage,
                    "rpm": rpm,
                    **features,
                }
            )
        print(f"[{number}/{len(manifest)}] {item.name} ready")
    test = pd.DataFrame(rows)

    models = make_models(settings["evaluation"]["random_seed"])
    forest = models["random_forest"][0]
    predictions = {
        "most_common": models["most_common"],
        "rms_only": models["rms_only"],
        "first_forest": (forest, FEATURE_NAMES),
        "improved_forest": (forest, PATTERN_NAMES),
    }
    predictions = {
        name: model.fit(train[columns], train["label"]).predict(test[columns])
        for name, (model, columns) in predictions.items()
    }
    predictions["pair"] = predict_pair(joblib.load(pair_file), test)["predicted"].to_numpy()

    results = {}
    for name, predicted in predictions.items():
        answers = test[["name", "label", "stage"]].assign(predicted=predicted)
        results[name] = {}
        for stage in ("faulty", "developing"):
            part = answers[answers["stage"].isin(["healthy", stage])]
            counts = pd.crosstab(part["label"], part["predicted"])
            counts = counts.reindex(index=LABELS, columns=LABELS, fill_value=0)
            results[name][stage] = {
                **score(part),
                "counts": {label: counts.loc[label].astype(int).to_dict() for label in LABELS},
            }
        votes = answers.groupby("name").agg(
            label=("label", "first"),
            stage=("stage", "first"),
            predicted=("predicted", lambda p: p.mode()[0]),
        )
        results[name]["recordings_correct"] = {
            f"{stage} {label}": f"{int((g['label'] == g['predicted']).sum())} of {len(g)}"
            for (stage, label), g in votes.groupby(["stage", "label"])
        }

    pair = results["pair"]["faulty"]
    margin = pair["macro_f1"] - max(
        results[name]["faulty"]["macro_f1"] for name in ("most_common", "rms_only")
    )
    checks = {
        "names_faults": margin >= REQUIRED_MARGIN,
        "few_false_alarms": pair["normals_called_faulty"] <= MOST_FALSE_ALARMS,
        "few_missed_faults": pair["faults_called_normal"] <= MOST_MISSED_FAULTS,
    }
    results["target"] = {
        "margin_over_best_baseline": margin,
        **checks,
        "passed": all(checks.values()),
    }
    path = ROOT / "reports" / "metrics_ottawa.json"
    path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    print(f"\n{'model':<18}{'macro F1':>10}{'false alarms':>14}{'missed faults':>15}")
    for name in predictions:
        r = results[name]["faulty"]
        print(
            f"{name:<18}{r['macro_f1']:>10.2f}{r['normals_called_faulty']:>14.0%}"
            f"{r['faults_called_normal']:>15.0%}"
        )
    print(f"\nTarget {'passed' if results['target']['passed'] else 'missed'}: {checks}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
