"""Use two models together: one finds a fault, the other names it.

The first model is good at telling faulty from normal. The improved model is good at
naming the fault but calls most healthy bearings faulty. Each does the job it is good at.
"""

import numpy as np
import pandas as pd
from sklearn.base import clone

from motor_fault.bearing import DefectFrequencies
from motor_fault.features import FEATURE_NAMES, window_features
from motor_fault.patterns import PATTERN_NAMES, pattern_features
from motor_fault.train import FAULTS, make_models


def describe_window(
    signal: np.ndarray, rate_hz: float, rpm: float, multiples: DefectFrequencies
) -> dict[str, float]:
    """Calculate the features that both models need."""
    return {
        **window_features(signal, rate_hz, rpm, multiples),
        **pattern_features(signal, rate_hz, rpm, multiples),
    }


def train_pair(table: pd.DataFrame, seed: int) -> dict:
    """Train both models on the same windows."""
    forest = make_models(seed)["random_forest"][0]
    return {
        "finder": clone(forest).fit(table[FEATURE_NAMES], table["label"]),
        "namer": clone(forest).fit(table[PATTERN_NAMES], table["label"]),
    }


def predict_pair(pair: dict, table: pd.DataFrame) -> pd.DataFrame:
    """Return the predicted condition and the model scores behind it for each window."""
    finder, namer = pair["finder"], pair["namer"]
    says_normal = finder.predict(table[FEATURE_NAMES]) == "normal"
    normal_score = finder.predict_proba(table[FEATURE_NAMES])[
        :, list(finder.classes_).index("normal")
    ]

    # Look only at the fault types, and rescale their scores so that they add up to 1.
    scores = pd.DataFrame(namer.predict_proba(table[PATTERN_NAMES]), columns=namer.classes_)[FAULTS]
    total = scores.sum(axis=1)
    scores = scores.div(total.where(total > 0, 1), axis=0)
    named = scores.idxmax(axis=1).to_numpy()
    return pd.DataFrame(
        {
            "predicted": np.where(says_normal, "normal", named),
            "fault_score": 1 - normal_score,
            **{f"score_{fault}": scores[fault] for fault in FAULTS},
        }
    ).set_index(table.index)
