"""FFT and envelope analysis."""

import numpy as np
from scipy.signal import butter, hilbert, sosfiltfilt


def amplitude_spectrum(signal: np.ndarray, rate_hz: float) -> tuple[np.ndarray, np.ndarray]:
    """Return (frequencies in Hz, amplitude at each frequency).

    A sine wave of amplitude 2 that lies exactly on a frequency step gives a peak of
    height 2. The mean is removed first, so a constant offset does not hide the rest.
    """
    signal = np.asarray(signal, dtype=float)
    # An FFT assumes the signal repeats forever. Fading both ends to zero (a Hann
    # window) avoids a false jump where the end would meet the start.
    fade = np.hanning(signal.size)
    amplitude = 2 * np.abs(np.fft.rfft((signal - signal.mean()) * fade)) / fade.sum()
    return np.fft.rfftfreq(signal.size, d=1 / rate_hz), amplitude


def envelope(signal: np.ndarray, rate_hz: float, band_hz: tuple[float, float]) -> np.ndarray:
    """Return the outline of the vibration inside one frequency band."""
    low, high = band_hz
    if not 0 < low < high < rate_hz / 2:
        raise ValueError("band_hz must satisfy 0 < low < high < half the sampling rate.")
    band_pass = butter(4, band_hz, btype="bandpass", fs=rate_hz, output="sos")
    # sosfiltfilt filters forwards then backwards, so the signal is not delayed.
    return np.abs(hilbert(sosfiltfilt(band_pass, signal)))


def envelope_spectrum(
    signal: np.ndarray, rate_hz: float, band_hz: tuple[float, float]
) -> tuple[np.ndarray, np.ndarray]:
    """Return the amplitude spectrum of the envelope, where impact rates appear as peaks."""
    return amplitude_spectrum(envelope(signal, rate_hz, band_hz), rate_hz)
