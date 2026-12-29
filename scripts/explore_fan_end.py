"""Checks made after the fan-end score was known. These are not test results.

Run after evaluate_fan_end.py with:  python scripts/explore_fan_end.py
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from evaluate_fan_end import FAN_END, describe
from sklearn.base import clone

from motor_fault.bearing import defect_multiples
from motor_fault.features import FEATURE_NAMES
from motor_fault.patterns import PATTERN_NAMES
from motor_fault.train import make_models, score

ROOT = Path(__file__).resolve().parents[1]
RATE_HZ, WINDOW, SEED = 12_000, 4096, 42
DRIVE_END = defect_multiples(0.3126, 1.537, 9)


def table(manifest: pd.DataFrame, multiples) -> pd.DataFrame:
    rows = [
        row for item in manifest.itertuples() for row in describe(item, RATE_HZ, WINDOW, multiples)
    ]
    return pd.DataFrame(rows)


def main() -> int:
    if not (ROOT / "data" / "raw" / "318.mat").exists():
        print("Run python scripts/evaluate_fan_end.py first.")
        return 1
    manifest = pd.read_csv(ROOT / "data" / "manifest.csv")
    fan_manifest = pd.read_csv(ROOT / "data" / "manifest_fan_end.csv")
    train = table(manifest[manifest["use"] == "primary"], DRIVE_END)
    test = table(fan_manifest, FAN_END)
    wrong_geometry = table(fan_manifest, DRIVE_END)

    forest = make_models(SEED)["random_forest"][0]
    first = clone(forest).fit(train[FEATURE_NAMES], train["label"])
    improved = clone(forest).fit(train[PATTERN_NAMES], train["label"])

    def scored(data: pd.DataFrame, predicted) -> dict[str, float]:
        return score(data[["label"]].assign(predicted=predicted))

    # Two steps: the first model decides whether there is a fault, and the improved
    # model names the most likely fault type.
    is_fault = improved.classes_ != "normal"
    chances = improved.predict_proba(test[PATTERN_NAMES])[:, is_fault]
    fault_type = improved.classes_[is_fault][chances.argmax(axis=1)]
    says_normal = first.predict(test[FEATURE_NAMES]) == "normal"

    results = {
        "improved_model": scored(test, improved.predict(test[PATTERN_NAMES])),
        "improved_model_with_wrong_bearing_geometry": scored(
            wrong_geometry, improved.predict(wrong_geometry[PATTERN_NAMES])
        ),
        "two_steps": scored(test, np.where(says_normal, "normal", fault_type)),
    }
    path = ROOT / "reports" / "exploration_fan_end.json"
    path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    for name, values in results.items():
        print(
            f"{name}: macro F1 {values['macro_f1']:.2f}, "
            f"normal windows called faulty {values['normals_called_faulty']:.0%}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
