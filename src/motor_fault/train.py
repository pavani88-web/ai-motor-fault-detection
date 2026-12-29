"""Train classifiers and score them on fault sizes they have never seen."""

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, recall_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from motor_fault.features import FEATURE_NAMES
from motor_fault.splits import fault_size_folds

FAULTS = ["inner_race", "outer_race", "ball"]
LABELS = ["normal", *FAULTS]
BASELINES = ["most_common", "rms_only"]
MAIN_MODEL = "random_forest"  # chosen before any score was calculated


def make_models(seed: int) -> dict:
    """Return each model with the columns it may use.

    These settings were written down before training and were not tuned. With only
    three fault sizes, tuning on the same folds would quietly fit the test data.
    """
    return {
        "most_common": (DummyClassifier(strategy="most_frequent"), ["rms"]),
        "rms_only": (
            DecisionTreeClassifier(max_depth=3, class_weight="balanced", random_state=seed),
            ["rms"],
        ),
        "logistic_regression": (
            make_pipeline(
                StandardScaler(), LogisticRegression(max_iter=5000, class_weight="balanced")
            ),
            FEATURE_NAMES,
        ),
        "random_forest": (
            RandomForestClassifier(n_estimators=300, class_weight="balanced", random_state=seed),
            FEATURE_NAMES,
        ),
    }


def unseen_size_folds(table: pd.DataFrame) -> list:
    """Honest test: (name, training rows, test rows), holding out one fault size each time."""
    return [
        (f"{size:.3f} inch", train.to_numpy(), test.to_numpy())
        for size, train, test in fault_size_folds(table)
    ]


def shuffled_folds(table: pd.DataFrame, seed: int) -> list:
    """Leaky test, for comparison only: windows of one recording land on both sides."""
    folds = []
    splitter = StratifiedKFold(n_splits=3, shuffle=True, random_state=seed)
    for number, (_, test_rows) in enumerate(splitter.split(table, table["label"]), start=1):
        test = np.zeros(len(table), dtype=bool)
        test[test_rows] = True
        folds.append((f"shuffled {number}", ~test, test))
    return folds


def predict_folds(table: pd.DataFrame, folds: list, model, columns: list[str]) -> pd.DataFrame:
    """Train on each fold's training rows and return predictions for its test rows."""
    results = []
    for name, train, test in folds:
        fitted = clone(model).fit(table.loc[train, columns], table.loc[train, "label"])
        rows = table.loc[test, ["window_id", "file_id", "label", "fault_diameter_in", "load_hp"]]
        results.append(
            rows.assign(
                fold=name,
                predicted=fitted.predict(table.loc[test, columns]),
                probability=fitted.predict_proba(table.loc[test, columns]).max(axis=1),
            )
        )
    return pd.concat(results, ignore_index=True)


def score(predictions: pd.DataFrame) -> dict[str, float]:
    """Score one set of predictions.

    The F1 scores use only windows from faulty bearings, because normal has no truly
    unseen bearing. Mistaking a fault for "normal" still counts against recall.
    """
    faulty = predictions[predictions["label"] != "normal"]
    normal = predictions[predictions["label"] == "normal"]
    options = {"labels": FAULTS, "average": None, "zero_division": 0}
    f1 = f1_score(faulty["label"], faulty["predicted"], **options)
    recall = recall_score(faulty["label"], faulty["predicted"], **options)
    return {
        "macro_f1": float(f1.mean()),
        **{f"f1_{fault}": float(value) for fault, value in zip(FAULTS, f1, strict=True)},
        **{f"recall_{fault}": float(value) for fault, value in zip(FAULTS, recall, strict=True)},
        "faults_called_normal": float((faulty["predicted"] == "normal").mean()),
        "normals_called_faulty": float((normal["predicted"] != "normal").mean()),
    }


def score_by_fold(predictions: pd.DataFrame) -> dict[str, dict[str, float]]:
    """Score each fold separately, then add the average over folds."""
    scores = {name: score(rows) for name, rows in predictions.groupby("fold", sort=False)}
    scores["average"] = {
        key: float(np.mean([fold[key] for fold in scores.values()]))
        for key in next(iter(scores.values()))
    }
    return scores
