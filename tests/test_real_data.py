"""Check the real CWRU files. Skipped until scripts/build_dataset.py has been run."""

import sqlite3
from pathlib import Path

import numpy as np
import pytest

from motor_fault.database import read_windows
from motor_fault.prepare import load_signal, to_target_rate

ROOT = Path(__file__).parents[1]
RAW = ROOT / "data" / "raw"
DATABASE = ROOT / "data" / "processed" / "motor_fault.db"

pytestmark = pytest.mark.skipif(
    not DATABASE.exists(), reason="run python scripts/build_dataset.py first"
)


@pytest.fixture(scope="module")
def windows():
    connection = sqlite3.connect(DATABASE)
    yield read_windows(connection)
    connection.close()


def test_all_primary_recordings_are_present(windows):
    primary = windows[windows["use"] == "primary"]
    assert primary["file_id"].nunique() == 40
    assert set(windows["rate_hz"]) == {12000}


def test_every_window_lies_inside_its_recording(windows):
    assert (windows["start_sample"] + windows["length"] <= windows["samples"]).all()


@pytest.mark.parametrize(
    ("file_id", "nominal_rpm"), [(97, 1797), (98, 1772), (99, 1750), (100, 1730)]
)
def test_normal_files_were_recorded_at_48_khz(file_id, nominal_rpm):
    """The shaft-speed peak is at the right frequency only if the rate is right.

    This also shows that file 99 gives its own signal, because its shaft peak
    matches 1750 rpm and not file 98's 1772 rpm.
    """
    signal = load_signal(RAW / f"{file_id}.mat", f"X{file_id:03d}_DE_time")
    signal = to_target_rate(signal, 48_000, 12_000)
    signal = signal - signal.mean()
    spectrum = np.abs(np.fft.rfft(signal * np.hanning(signal.size)))
    frequency = np.fft.rfftfreq(signal.size, d=1 / 12_000)
    near_shaft = (frequency > 25) & (frequency < 35)
    peak_hz = frequency[near_shaft][spectrum[near_shaft].argmax()]
    resolution_hz = frequency[1]
    assert peak_hz == pytest.approx(nominal_rpm / 60, abs=max(resolution_hz, 0.1))
