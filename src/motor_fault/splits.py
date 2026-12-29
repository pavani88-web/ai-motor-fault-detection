"""Divide recordings into training and test sets without data leakage."""

from collections.abc import Iterator

import pandas as pd

# There is only one set of healthy bearings, so normal recordings cannot be held
# out by bearing. They are held out by motor load instead, which is a weaker test.
NORMAL_TEST_LOADS = {0.007: [0], 0.014: [1], 0.021: [2, 3]}


def fault_size_folds(table: pd.DataFrame) -> Iterator[tuple[float, pd.Series, pd.Series]]:
    """Yield (held-out fault size, training rows, test rows) for each fold.

    The two row selections are True/False columns that line up with the table.
    """
    sizes = set(table["fault_diameter_in"].dropna())
    if sizes != set(NORMAL_TEST_LOADS):
        raise ValueError(f"Expected fault sizes {sorted(NORMAL_TEST_LOADS)}, got {sorted(sizes)}.")

    is_normal = table["label"] == "normal"
    for size, loads in NORMAL_TEST_LOADS.items():
        test = (table["fault_diameter_in"] == size) | (is_normal & table["load_hp"].isin(loads))
        yield size, ~test, test
