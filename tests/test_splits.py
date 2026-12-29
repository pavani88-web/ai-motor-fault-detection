"""Check that training and test data never share a fault size or a recording."""

from pathlib import Path

import pandas as pd
import pytest

from motor_fault.splits import fault_size_folds

MANIFEST = Path(__file__).parents[1] / "data" / "manifest.csv"


@pytest.fixture(scope="module")
def primary():
    manifest = pd.read_csv(MANIFEST)
    return manifest[manifest["use"] == "primary"]


def test_no_leakage_and_every_class_in_both_sets(primary):
    folds = list(fault_size_folds(primary))
    assert [size for size, _, _ in folds] == [0.007, 0.014, 0.021]
    for size, train, test in folds:
        train_sizes = set(primary.loc[train, "fault_diameter_in"].dropna())
        test_sizes = set(primary.loc[test, "fault_diameter_in"].dropna())
        assert test_sizes == {size}
        assert train_sizes.isdisjoint(test_sizes)
        assert not (train & test).any()
        assert primary.loc[train, "label"].nunique() == 4
        assert primary.loc[test, "label"].nunique() == 4


def test_every_recording_is_tested_exactly_once(primary):
    times_tested = sum(test.astype(int) for _, _, test in fault_size_folds(primary))
    assert (times_tested == 1).all()


def test_unexpected_fault_sizes_are_rejected(primary):
    changed = primary.assign(fault_diameter_in=primary["fault_diameter_in"].replace(0.021, 0.028))
    with pytest.raises(ValueError, match="fault sizes"):
        list(fault_size_folds(changed))
