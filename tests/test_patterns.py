"""Check the loudness-independent features on made-up signals."""

import numpy as np
import pytest
from test_features import MULTIPLES, NOISE, RPM
from test_spectra import RATE, SAMPLES, TIME, impacts

from motor_fault.bearing import defect_frequencies_hz
from motor_fault.patterns import PATTERN_NAMES, pattern_features, whiten


def slipping_impacts(rate_per_second):
    """Impacts whose spacing varies by about 1%, as it does when real balls slip.

    Whitening needs this. With perfectly even impacts, all the energy sits in a few
    exact frequencies and whitening lifts the noise between them to the same strength.
    """
    random = np.random.default_rng(42)
    count = int(rate_per_second * TIME[-1]) + 3
    signal = np.zeros(SAMPLES)
    for start in np.cumsum(random.normal(1, 0.01, count) / rate_per_second):
        since = np.clip(TIME - start, 0, None)
        signal += np.exp(-1500 * since) * np.sin(2 * np.pi * 3000 * since)
    return signal


def patterns_of(signal):
    return pattern_features(signal, RATE, RPM, MULTIPLES)


@pytest.mark.parametrize("part", ["outer_race", "inner_race", "ball"])
def test_matching_pattern_is_largest(part):
    impact_hz = getattr(defect_frequencies_hz(MULTIPLES, RPM), part)
    features = patterns_of(slipping_impacts(impact_hz) + NOISE)
    scores = {
        "outer_race": features["pattern_outer"],
        "inner_race": features["pattern_inner"],
        "ball": features["pattern_ball"],
    }
    assert max(scores, key=scores.get) == part
    assert scores[part] > 1.5


def test_names_and_loudness_independence():
    signal = impacts(107.4) + NOISE
    quiet, loud = patterns_of(signal), patterns_of(50 * signal + 3)
    assert list(quiet) == PATTERN_NAMES
    assert loud == pytest.approx(quiet, abs=1e-6)


def test_whitening_makes_all_frequencies_equal():
    signal = NOISE + 5 * np.sin(2 * np.pi * 1500 * TIME)
    strength = np.abs(np.fft.rfft(whiten(signal)))[1:-1]
    np.testing.assert_allclose(strength, 1, rtol=1e-6)


@pytest.mark.parametrize("bad", [np.ones(SAMPLES), np.full(SAMPLES, np.nan)])
def test_unusable_windows_are_rejected(bad):
    with pytest.raises(ValueError):
        patterns_of(bad)
