"""Load recordings, convert them to one sampling rate and cut them into windows."""

from math import gcd
from pathlib import Path

import numpy as np
from scipy.io import loadmat
from scipy.signal import resample_poly


def load_signal(path: Path, variable: str) -> np.ndarray:
    """Read one named vibration signal from a CWRU .mat file.

    The exact name matters. File 99 holds a copy of file 98's signals next to
    its own, so taking "the first drive-end signal" would load the wrong data.
    """
    contents = loadmat(path)
    if variable not in contents:
        raise ValueError(f"{path.name} has no signal named {variable}.")
    signal = np.asarray(contents[variable], dtype=float).ravel()
    if signal.size == 0:
        raise ValueError(f"{path.name}: {variable} is empty.")
    if not np.isfinite(signal).all():
        raise ValueError(f"{path.name}: {variable} contains missing or infinite values.")
    return signal


def load_rpm(path: Path, variable: str) -> float | None:
    """Read the shaft speed stored with a signal, or None if the file has none."""
    rpm_name = variable.split("_")[0] + "RPM"
    contents = loadmat(path, variable_names=[rpm_name])
    return float(contents[rpm_name].item()) if rpm_name in contents else None


def to_target_rate(signal: np.ndarray, rate_hz: int, target_hz: int) -> np.ndarray:
    """Reduce the sampling rate, filtering first so high frequencies cannot alias."""
    if rate_hz == target_hz:
        return signal
    if rate_hz < target_hz:
        raise ValueError(f"{rate_hz} Hz is below the {target_hz} Hz this project needs.")
    shared = gcd(rate_hz, target_hz)  # 48,000 to 12,000 is 1/4, and 42,000 to 12,000 is 2/7
    return resample_poly(signal, up=target_hz // shared, down=rate_hz // shared)


def window_starts(signal_length: int, window: int) -> range:
    """Return the start of each full, non-overlapping window. The leftover end is dropped."""
    if window < 1:
        raise ValueError("window must be at least 1 sample.")
    if signal_length < window:
        raise ValueError(f"Signal has {signal_length} samples, but one window needs {window}.")
    return range(0, signal_length - window + 1, window)
