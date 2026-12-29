"""Compare the MATLAB spectra with Python for the same window (optional).

Run matlab/check_spectra.m in MATLAB first, then:  python scripts/compare_matlab.py
"""

from pathlib import Path

import pandas as pd

from motor_fault.features import RINGING_BAND_HZ
from motor_fault.prepare import load_signal
from motor_fault.spectra import amplitude_spectrum, envelope_spectrum

ROOT = Path(__file__).resolve().parents[1]
RATE_HZ, WINDOW = 12_000, 4096


def main() -> int:
    results = ROOT / "matlab" / "matlab_spectra.csv"
    recording = ROOT / "data" / "raw" / "105.mat"
    if not results.exists() or not recording.exists():
        print("Run scripts/build_dataset.py, then matlab/check_spectra.m in MATLAB.")
        return 1

    matlab = pd.read_csv(results)
    signal = load_signal(recording, "X105_DE_time")[:WINDOW]
    python = {
        "fft": amplitude_spectrum(signal, RATE_HZ),
        "envelope": envelope_spectrum(signal, RATE_HZ, RINGING_BAND_HZ),
    }
    all_match = True
    for name, (frequency, amplitude) in python.items():
        python_peak = frequency[amplitude.argmax()]
        matlab_peak = matlab["frequency_hz"][matlab[name].argmax()]
        match = abs(python_peak - matlab_peak) <= RATE_HZ / WINDOW * 1.001
        all_match &= match
        print(
            f"{name}: Python peak {python_peak:.1f} Hz, MATLAB peak {matlab_peak:.1f} Hz, "
            f"{'match' if match else 'DIFFERENT'}"
        )
    return 0 if all_match else 1


if __name__ == "__main__":
    raise SystemExit(main())
