"""Check that the two models are combined as described."""

import numpy as np
import pandas as pd
import pytest
from test_features import MULTIPLES, NOISE, RPM
from test_spectra import RATE

from motor_fault.features import FEATURE_NAMES
from motor_fault.pairing import describe_window, predict_pair, train_pair
from motor_fault.patterns import PATTERN_NAMES
from motor_fault.train import FAULTS, LABELS


def rows(finder_says: str, namer_says: str, count: int = 15) -> pd.DataFrame:
    """Windows whose first features look like one class and patterns like another."""
    random = np.random.default_rng(42)
    first = random.normal(10 * LABELS.index(finder_says), 1, (count, len(FEATURE_NAMES)))
    second = random.normal(10 * LABELS.index(namer_says), 1, (count, len(PATTERN_NAMES)))
    return pd.DataFrame(np.hstack([first, second]), columns=FEATURE_NAMES + PATTERN_NAMES)


@pytest.fixture(scope="module")
def pair():
    table = pd.concat([rows(label, label).assign(label=label) for label in LABELS])
    return train_pair(table, seed=42)


def test_first_model_alone_decides_normal(pair):
    assert set(predict_pair(pair, rows("normal", "ball"))["predicted"]) == {"normal"}


def test_second_model_alone_names_the_fault(pair):
    assert set(predict_pair(pair, rows("inner_race", "ball"))["predicted"]) == {"ball"}


def test_a_found_fault_is_always_named_and_scores_add_up(pair):
    answers = predict_pair(pair, rows("ball", "normal"))
    assert set(answers["predicted"]) <= set(FAULTS)
    totals = answers[[f"score_{fault}" for fault in FAULTS]].sum(axis=1)
    assert all(total == pytest.approx(1) or total == 0 for total in totals)
    assert (answers["fault_score"] > 0.5).all()


def test_describe_window_gives_both_feature_sets():
    assert list(describe_window(NOISE, RATE, RPM, MULTIPLES)) == FEATURE_NAMES + PATTERN_NAMES
