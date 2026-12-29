"""Features that describe impact patterns and ignore how strong the vibration is.

Stage 4 showed that the first features depend on vibration level and on how one
motor rings. These seven keep only the timing of the impacts.
"""

import numpy as np

from motor_fault.bearing import DefectFrequencies, defect_frequencies_hz
from motor_fault.features import RINGING_BAND_HZ
from motor_fault.spectra import envelope_spectrum

PATTERN_NAMES = [
    "pattern_outer",
    "pattern_inner",
    "pattern_ball",
    "pattern_shaft",
    "pattern_cage",
    "pattern_inner_sides",
    "pattern_ball_sides",
]


def whiten(signal: np.ndarray) -> np.ndarray:
    """Give every frequency the same strength, keeping only the timing (phase).

    A strong resonance or a steady hum then counts no more than anything else.
    Impacts survive, because they line up many frequencies at the same moment.
    """
    signal = np.asarray(signal, dtype=float)
    spectrum = np.fft.rfft(signal - signal.mean())
    size = np.abs(spectrum)
    if not np.isfinite(size).all() or size.max() < 1e-12:
        raise ValueError("The window is flat or contains missing values, so it has no vibration.")
    return np.fft.irfft(spectrum / np.maximum(size, 1e-12), signal.size)


def log_peak(
    frequency: np.ndarray, amplitude: np.ndarray, targets_hz: list[float], background: float
) -> float:
    """Average height of the peaks near some frequencies, on a log scale. 0 is background."""
    heights = []
    for target in targets_hz:
        nearby = np.abs(frequency - target) <= max(0.01 * target, 1.5 * frequency[1])
        heights.append(np.log(amplitude[nearby].max() / background))
    return float(np.mean(heights))


def pattern_features(
    signal: np.ndarray, rate_hz: float, rpm: float, multiples: DefectFrequencies
) -> dict[str, float]:
    """Calculate the seven pattern features for one window."""
    frequency, amplitude = envelope_spectrum(whiten(signal), rate_hz, RINGING_BAND_HZ)
    background = float(np.median(amplitude[(frequency > 0) & (frequency <= 600)]))
    defects = defect_frequencies_hz(multiples, rpm)
    shaft = rpm / 60

    def harmonics(hz: float) -> float:
        return log_peak(frequency, amplitude, [hz, 2 * hz, 3 * hz], background)

    def sides(hz: float, spacing: float) -> float:
        # An inner race or ball defect moves in and out of the loaded zone, which adds
        # smaller peaks on both sides of its main ones.
        targets = [n * hz + side * spacing for n in (1, 2) for side in (-1, 1)]
        return log_peak(frequency, amplitude, targets, background)

    values = [
        harmonics(defects.outer_race),
        harmonics(defects.inner_race),
        harmonics(defects.ball),
        harmonics(shaft),
        harmonics(defects.cage),
        sides(defects.inner_race, shaft),
        sides(defects.ball, defects.cage),
    ]
    return dict(zip(PATTERN_NAMES, values, strict=True))
