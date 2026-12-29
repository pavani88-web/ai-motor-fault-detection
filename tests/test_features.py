"""Check that each feature responds to what it is meant to measure."""

import sqlite3

import numpy as np
import pandas as pd
import pytest
from test_database import RECORDING
from test_spectra import RATE, SAMPLES, TIME, impacts

from motor_fault.bearing import defect_frequencies_hz, defect_multiples
from motor_fault.database import add_recording, create_database, read_features, save_features
from motor_fault.features import FEATURE_NAMES, window_features

MULTIPLES = defect_multiples(0.3126, 1.537, 9)
RPM = 1797
NOISE = np.random.default_rng(42).normal(0, 0.05, SAMPLES)


def features_of(signal):
    return window_features(signal, RATE, RPM, MULTIPLES)


@pytest.mark.parametrize("part", ["outer_race", "inner_race", "ball"])
def test_matching_envelope_feature_is_largest(part):
    impact_hz = getattr(defect_frequencies_hz(MULTIPLES, RPM), part)
    features = features_of(impacts(impact_hz) + NOISE)
    scores = {
        "outer_race": features["envelope_outer"],
        "inner_race": features["envelope_inner"],
        "ball": features["envelope_ball"],
    }
    assert max(scores, key=scores.get) == part
    assert scores[part] > 5


def test_feature_names_are_listed_in_order():
    assert list(features_of(NOISE)) == FEATURE_NAMES


def test_plain_noise_shows_no_fault_pattern():
    features = features_of(NOISE)
    assert features["kurtosis"] == pytest.approx(3, abs=0.3)
    for name in ("envelope_outer", "envelope_inner", "envelope_ball"):
        assert features[name] < 3


def test_sine_wave_has_textbook_values():
    features = features_of(np.sin(2 * np.pi * 1500 * TIME))
    assert features["rms"] == pytest.approx(1 / np.sqrt(2), rel=1e-3)
    assert features["crest_factor"] == pytest.approx(np.sqrt(2), rel=1e-3)
    assert features["share_1000_2000_hz"] == pytest.approx(1, abs=1e-3)
    assert features["spectral_centroid_hz"] == pytest.approx(1500, abs=RATE / SAMPLES)


def test_louder_signal_changes_only_rms():
    quiet, loud = features_of(NOISE), features_of(10 * NOISE)
    assert loud.pop("rms") == pytest.approx(10 * quiet.pop("rms"))
    assert loud == pytest.approx(quiet)


@pytest.mark.parametrize("bad", [np.ones(SAMPLES), np.full(SAMPLES, np.nan)])
def test_unusable_windows_are_rejected(bad):
    with pytest.raises(ValueError):
        features_of(bad)


def test_features_are_saved_replaced_and_protected():
    connection = create_database(":memory:")
    add_recording(connection, RECORDING, [0, 4], window=4)
    save_features(connection, pd.DataFrame({"window_id": [1, 2], "rms": [0.1, 0.2]}))
    save_features(connection, pd.DataFrame({"window_id": [1, 2], "rms": [0.3, 0.4]}))
    assert list(read_features(connection)["rms"]) == [0.3, 0.4]

    # Window 99 does not exist, so the save fails and the old table must survive.
    with pytest.raises(sqlite3.IntegrityError):
        save_features(connection, pd.DataFrame({"window_id": [99], "rms": [0.5]}))
    assert list(read_features(connection)["rms"]) == [0.3, 0.4]
    with pytest.raises(ValueError):
        save_features(connection, pd.DataFrame({"window_id": [1], "rms": [np.nan]}))
    connection.close()
