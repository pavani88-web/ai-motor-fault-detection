"""Check that the list of recordings is complete and supports a fair test."""

from pathlib import Path

import pandas as pd
import pytest

MANIFEST = Path(__file__).parents[1] / "data" / "manifest.csv"


@pytest.fixture(scope="module")
def manifest():
    return pd.read_csv(MANIFEST)


def test_files_are_unique_and_urls_match(manifest):
    assert len(manifest) == 64
    assert manifest["file_id"].is_unique
    assert manifest["name"].is_unique
    ids_in_urls = manifest["url"].str.extract(r"/(\d+)\.mat$")[0].astype(int)
    assert (ids_in_urls == manifest["file_id"]).all()


def test_only_supported_classes(manifest):
    assert set(manifest["label"]) == {"normal", "inner_race", "outer_race", "ball"}


def test_primary_set_is_balanced(manifest):
    faults = manifest[(manifest["use"] == "primary") & (manifest["label"] != "normal")]
    recordings_per_cell = faults.groupby(["label", "fault_diameter_in"])["load_hp"].nunique()
    # 3 fault types x 3 fault sizes, each recorded at all 4 loads.
    assert len(recordings_per_cell) == 9
    assert (recordings_per_cell == 4).all()
