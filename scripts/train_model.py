"""Train the models, score them on unseen fault sizes and save the results.

Run after build_features.py with:  python scripts/train_model.py
"""

import json
import sqlite3
from pathlib import Path

import joblib
import pandas as pd
import yaml

from motor_fault.database import read_features, save_run
from motor_fault.features import FEATURE_NAMES
from motor_fault.train import (
    BASELINES,
    MAIN_MODEL,
    make_models,
    predict_folds,
    score_by_fold,
    shuffled_folds,
    unseen_size_folds,
)

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "data" / "processed" / "motor_fault.db"
METRICS = ROOT / "reports" / "metrics.json"
MODEL = ROOT / "models" / "model.joblib"
CLIPPED_FILES = [236, 237]  # flagged by Smith and Randall
REQUIRED_MARGIN = 0.10  # acceptance criterion A7


def main() -> int:
    if not DATABASE.exists():
        print("No database yet. Run build_dataset.py and build_features.py first.")
        return 1
    seed = yaml.safe_load((ROOT / "config" / "project.yaml").read_text(encoding="utf-8"))[
        "evaluation"
    ]["random_seed"]

    connection = sqlite3.connect(DATABASE)
    try:
        table = read_features(connection)
    except pd.errors.DatabaseError:
        print("No features yet. Run python scripts/build_features.py first.")
        connection.close()
        return 1
    table = table[table["use"] == "primary"].reset_index(drop=True)

    without_clipped = table[~table["file_id"].isin(CLIPPED_FILES)].reset_index(drop=True)
    evaluations = {
        "unseen_fault_sizes": (table, unseen_size_folds(table)),
        "shuffled_windows": (table, shuffled_folds(table, seed)),
        "unseen_without_clipped_files": (without_clipped, unseen_size_folds(without_clipped)),
    }
    models = make_models(seed)
    metrics, all_predictions = {}, []
    for evaluation, (data, folds) in evaluations.items():
        metrics[evaluation] = {}
        for name, (model, columns) in models.items():
            predictions = predict_folds(data, folds, model, columns)
            metrics[evaluation][name] = score_by_fold(predictions)
            all_predictions.append(predictions.assign(evaluation=evaluation, model=name))

    honest = {
        name: scores["average"]["macro_f1"]
        for name, scores in metrics["unseen_fault_sizes"].items()
    }
    margin = honest[MAIN_MODEL] - max(honest[name] for name in BASELINES)
    metrics["a7"] = {
        "main_model": MAIN_MODEL,
        "margin_over_best_baseline": margin,
        "required_margin": REQUIRED_MARGIN,
        "passed": margin >= REQUIRED_MARGIN,
    }

    run_id = save_run(
        connection,
        {
            "seed": seed,
            "features": FEATURE_NAMES,
            "models": {k: str(v[0]) for k, v in models.items()},
        },
        metrics,
        pd.concat(all_predictions),
    )
    connection.close()
    METRICS.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    # The model for the dashboard learns from every recording. No score exists for it:
    # the scores above come from models that had one fault size hidden from them.
    model, columns = models[MAIN_MODEL]
    joblib.dump(model.fit(table[columns], table["label"]), MODEL)

    print("Macro F1 over the three fault types (1 is perfect):\n")
    print(f"{'model':<22}{'unseen sizes':>14}{'worst fold':>12}{'shuffled (leaky)':>18}")
    for name, scores in metrics["unseen_fault_sizes"].items():
        folds = [fold["macro_f1"] for key, fold in scores.items() if key != "average"]
        leaky = metrics["shuffled_windows"][name]["average"]["macro_f1"]
        print(f"{name:<22}{honest[name]:>14.2f}{min(folds):>12.2f}{leaky:>18.2f}")
    verdict = "passed" if metrics["a7"]["passed"] else "missed"
    print(f"\nA7 {verdict}: {MAIN_MODEL} is {margin:+.2f} compared with the best baseline.")
    print(f"Saved run {run_id}, reports/metrics.json and models/model.joblib")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
