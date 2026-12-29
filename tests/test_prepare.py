"""Check loading, resampling and windowing on small made-up signals."""

import numpy as np
import pytest
from scipy.io import savemat

from motor_fault.prepare import load_rpm, load_signal, to_target_rate, window_starts


def test_file_99_gives_its_own_signal_not_the_copy_of_98(tmp_path):
    path = tmp_path / "99.mat"
    savemat(path, {"X098_DE_time": np.zeros((5, 1)), "X099_DE_time": np.ones((5, 1))})
    np.testing.assert_array_equal(load_signal(path, "X099_DE_time"), np.ones(5))


def test_rpm_is_read_when_present_and_none_when_missing(tmp_path):
    path = tmp_path / "file.mat"
    savemat(path, {"X105_DE_time": np.ones(5), "X105RPM": 1797})
    assert load_rpm(path, "X105_DE_time") == 1797
    assert load_rpm(path, "X098_DE_time") is None


@pytest.mark.parametrize("bad", [np.array([]), np.array([1.0, np.nan]), np.array([1.0, np.inf])])
def test_unusable_signals_are_rejected(tmp_path, bad):
    path = tmp_path / "bad.mat"
    savemat(path, {"X001_DE_time": bad})
    with pytest.raises(ValueError):
        load_signal(path, "X001_DE_time")


def test_wrong_signal_name_is_rejected(tmp_path):
    path = tmp_path / "1.mat"
    savemat(path, {"X001_DE_time": np.ones(5)})
    with pytest.raises(ValueError, match="no signal named"):
        load_signal(path, "X002_DE_time")


def tone(frequency_hz, rate_hz=48_000, seconds=1):
    return np.sin(2 * np.pi * frequency_hz * np.arange(rate_hz * seconds) / rate_hz)


def test_resampling_keeps_low_and_removes_high_frequencies():
    low = to_target_rate(tone(100), 48_000, 12_000)
    high = to_target_rate(tone(11_000), 48_000, 12_000)
    middle = slice(500, -500)  # the filter is not settled at the ends
    np.testing.assert_allclose(low[middle], tone(100, 12_000)[middle], atol=0.01)
    # Without the filter, 11,000 Hz would appear at full strength as a false 1,000 Hz tone.
    assert np.abs(high[middle]).max() < 0.01


def test_resampling_leaves_matching_rate_alone_and_rejects_lower_rates():
    signal = tone(100, 12_000)
    assert to_target_rate(signal, 12_000, 12_000) is signal
    with pytest.raises(ValueError):
        to_target_rate(signal, 8_000, 12_000)


def test_resampling_from_42_khz_keeps_the_signal():
    result = to_target_rate(tone(100, 42_000), 42_000, 12_000)
    middle = slice(500, -500)
    np.testing.assert_allclose(result[middle], tone(100, 12_000)[middle], atol=0.01)


def test_windows_do_not_overlap_and_drop_the_remainder():
    assert list(window_starts(10, 4)) == [0, 4]
    assert list(window_starts(8, 4)) == [0, 4]


@pytest.mark.parametrize(("length", "window"), [(3, 4), (3, 0)])
def test_impossible_windows_are_rejected(length, window):
    with pytest.raises(ValueError):
        window_starts(length, window)
