"""Check the training and scoring code on small made-up data."""

import json

import numpy as np
import pandas as pd
import pytest
from test_database import RECORDING

from motor_fault.database import add_recording, create_database, save_run
from motor_fault.features import FEATURE_NAMES
from motor_fault.train import (
    FAULTS,
    LABELS,
    make_models,
    predict_folds,
    score,
    score_by_fold,
    shuffled_folds,
    unseen_size_folds,
)


@pytest.fixture(scope="module")
def table():
    """Four easy classes, with three windows for each made-up recording."""
    random = np.random.default_rng(42)
    rows = []
    for number, label in enumerate(LABELS):
        for size in [np.nan] if label == "normal" else [0.007, 0.014, 0.021]:
            for load in range(4):
                for _ in range(3):
                    features = random.normal(number * 10, 1, len(FEATURE_NAMES))
                    rows.append(
                        {
                            "window_id": len(rows),
                            "file_id": len(rows) // 3,
                            "label": label,
                            "fault_diameter_in": size,
                            "load_hp": load,
                            **dict(zip(FEATURE_NAMES, features, strict=True)),
                        }
                    )
    return pd.DataFrame(rows)


def predictions(pairs):
    return pd.DataFrame(pairs, columns=["label", "predicted"]).assign(fold="one")


def test_perfect_predictions_score_one():
    result = score(predictions([(label, label) for label in LABELS]))
    assert result["macro_f1"] == 1
    assert result["faults_called_normal"] == result["normals_called_faulty"] == 0


def test_score_matches_a_hand_calculation():
    result = score(
        predictions(
            [
                ("inner_race", "inner_race"),
                ("inner_race", "normal"),
                ("outer_race", "outer_race"),
                ("ball", "outer_race"),
                ("normal", "ball"),
                ("normal", "normal"),
            ]
        )
    )
    # Inner: precision 1, recall 1/2. Outer: precision 1/2, recall 1. Ball: never found.
    assert result["f1_inner_race"] == pytest.approx(2 / 3)
    assert result["f1_outer_race"] == pytest.approx(2 / 3)
    assert result["f1_ball"] == 0
    assert result["macro_f1"] == pytest.approx(4 / 9)
    assert result["faults_called_normal"] == pytest.approx(1 / 4)
    assert result["normals_called_faulty"] == pytest.approx(1 / 2)


def test_honest_folds_never_split_a_recording_but_shuffling_does(table):
    def shared_files(folds):
        return [
            set(table.loc[train, "file_id"]) & set(table.loc[test, "file_id"])
            for _, train, test in folds
        ]

    assert not any(shared_files(unseen_size_folds(table)))
    assert all(shared_files(shuffled_folds(table, seed=42)))


def test_real_models_learn_easy_data_and_repeat_exactly(table):
    folds = unseen_size_folds(table)
    for name in ("logistic_regression", "random_forest"):
        runs = [predict_folds(table, folds, *make_models(42)[name]) for _ in range(2)]
        pd.testing.assert_frame_equal(*runs)
        assert score_by_fold(runs[0])["average"]["macro_f1"] > 0.95


def test_most_common_baseline_cannot_beat_guessing(table):
    result = predict_folds(table, unseen_size_folds(table), *make_models(42)["most_common"])
    assert score_by_fold(result)["average"]["macro_f1"] <= 1 / len(FAULTS)


def test_run_is_saved_with_its_predictions():
    connection = create_database(":memory:")
    add_recording(connection, RECORDING, [0], window=4)
    row = {
        "evaluation": "unseen",
        "model": "m",
        "fold": "f",
        "window_id": 1,
        "predicted": "ball",
        "probability": 0.9,
    }
    run_id = save_run(connection, {"seed": 42}, {"f1": 0.5}, pd.DataFrame([row]))
    metrics = connection.execute("SELECT metrics FROM runs WHERE run_id = ?", [run_id]).fetchone()
    assert json.loads(metrics[0]) == {"f1": 0.5}
    assert connection.execute("SELECT predicted FROM predictions").fetchall() == [("ball",)]
    connection.close()
