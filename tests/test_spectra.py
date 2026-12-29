"""Check the FFT and envelope code on made-up signals whose answer is known."""

import numpy as np
import pytest

from motor_fault.spectra import amplitude_spectrum, envelope_spectrum

RATE = 12_000
SAMPLES = 4096
STEP = RATE / SAMPLES
TIME = np.arange(SAMPLES) / RATE


@pytest.mark.parametrize("true_hz", [107.4, 1000.0, 3300.0])
def test_fft_peak_is_within_one_step(true_hz):
    frequency, amplitude = amplitude_spectrum(np.sin(2 * np.pi * true_hz * TIME), RATE)
    assert abs(frequency[amplitude.argmax()] - true_hz) <= STEP


def test_fft_peak_height_is_the_sine_amplitude():
    exact_step = 100 * STEP
    signal = 5 + 2 * np.sin(2 * np.pi * exact_step * TIME)  # the offset of 5 must not matter
    _, amplitude = amplitude_spectrum(signal, RATE)
    assert amplitude.max() == pytest.approx(2, rel=0.01)


def impacts(rate_per_second):
    """Short bursts of 3,000 Hz ringing, repeated like a bearing defect."""
    since_impact = TIME % (1 / rate_per_second)
    return np.exp(-1500 * since_impact) * np.sin(2 * np.pi * 3000 * since_impact)


@pytest.mark.parametrize("impact_hz", [107.4, 162.2])
def test_envelope_finds_the_impact_rate(impact_hz):
    noise = np.random.default_rng(42).normal(0, 0.05, SAMPLES)
    frequency, amplitude = envelope_spectrum(impacts(impact_hz) + noise, RATE, (2000, 5000))
    assert abs(frequency[amplitude.argmax()] - impact_hz) <= STEP


@pytest.mark.parametrize("band", [(0, 5000), (5000, 2000), (2000, 6000)])
def test_impossible_bands_are_rejected(band):
    with pytest.raises(ValueError):
        envelope_spectrum(TIME, RATE, band)
