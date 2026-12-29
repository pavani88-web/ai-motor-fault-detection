"""Turn one vibration window into a row of numbers that describe it."""

import numpy as np
from scipy.stats import kurtosis, skew

from motor_fault.bearing import DefectFrequencies, defect_frequencies_hz
from motor_fault.spectra import amplitude_spectrum, envelope_spectrum

# Band where bearing impacts make the motor housing ring. It stops at 5,000 Hz because
# the filter used to resample the normal files weakens the range just below 6,000 Hz.
RINGING_BAND_HZ = (2000, 5000)
BAND_EDGES_HZ = (0, 1000, 2000, 3000, 4000, 5000)
HARMONICS = (1, 2, 3)

FEATURE_NAMES = [
    "rms",
    "kurtosis",
    "skewness",
    "crest_factor",
    "share_0_1000_hz",
    "share_1000_2000_hz",
    "share_2000_3000_hz",
    "share_3000_4000_hz",
    "share_4000_5000_hz",
    "spectral_centroid_hz",
    "envelope_outer",
    "envelope_inner",
    "envelope_ball",
    "envelope_shaft",
]


def peak_ratio(frequency: np.ndarray, amplitude: np.ndarray, target_hz: float) -> float:
    """Return how far peaks at a frequency and its harmonics rise above the background.

    About 1 to 2 means nothing special is there. The ratios are averaged on a log
    scale, so one strong harmonic cannot make up for the others being absent.
    """
    step = frequency[1]
    background = np.median(amplitude[(frequency > 0) & (frequency <= 600)])
    ratios = []
    for harmonic in HARMONICS:
        centre = harmonic * target_hz
        # Balls slip a little, so look slightly to each side of the calculated frequency.
        nearby = np.abs(frequency - centre) <= max(0.01 * centre, 1.5 * step)
        ratios.append(amplitude[nearby].max() / background)
    return float(np.exp(np.mean(np.log(ratios))))


def window_features(
    signal: np.ndarray, rate_hz: float, rpm: float, multiples: DefectFrequencies
) -> dict[str, float]:
    """Calculate every feature for one window."""
    signal = np.asarray(signal, dtype=float)
    centred = signal - signal.mean()
    rms = np.sqrt(np.mean(centred**2))
    if not np.isfinite(rms) or rms < 1e-12:
        raise ValueError("The window is flat or contains missing values, so it has no vibration.")

    features = {
        "rms": rms,
        "kurtosis": kurtosis(centred, fisher=False),  # 3 for ordinary random noise
        "skewness": skew(centred),
        "crest_factor": np.abs(centred).max() / rms,
    }

    frequency, amplitude = amplitude_spectrum(signal, rate_hz)
    energy = amplitude**2
    used = frequency < BAND_EDGES_HZ[-1]
    total = energy[used].sum()
    for low, high in zip(BAND_EDGES_HZ[:-1], BAND_EDGES_HZ[1:], strict=True):
        in_band = (frequency >= low) & (frequency < high)
        features[f"share_{low}_{high}_hz"] = energy[in_band].sum() / total
    features["spectral_centroid_hz"] = (frequency[used] * energy[used]).sum() / total

    defects = defect_frequencies_hz(multiples, rpm)
    frequency, amplitude = envelope_spectrum(signal, rate_hz, RINGING_BAND_HZ)
    features["envelope_outer"] = peak_ratio(frequency, amplitude, defects.outer_race)
    features["envelope_inner"] = peak_ratio(frequency, amplitude, defects.inner_race)
    features["envelope_ball"] = peak_ratio(frequency, amplitude, defects.ball)
    features["envelope_shaft"] = peak_ratio(frequency, amplitude, rpm / 60)
    return {name: float(value) for name, value in features.items()}
