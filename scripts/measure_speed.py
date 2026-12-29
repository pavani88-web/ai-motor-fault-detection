"""Measure how long one window takes to classify on this computer (criterion A10).

Run after train_pair.py with:  python scripts/measure_speed.py
"""

from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pandas as pd

from motor_fault.bearing import defect_multiples
from motor_fault.pairing import describe_window, predict_pair
from motor_fault.prepare import load_signal, window_starts

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    pair_file = ROOT / "models" / "pair.joblib"
    if not pair_file.exists():
        print("Run python scripts/train_pair.py first.")
        return 1
    pair = joblib.load(pair_file)
    multiples = defect_multiples(0.3126, 1.537, 9)
    milliseconds = []
    for file_id in (105, 118, 130, 169):
        signal = load_signal(ROOT / "data" / "raw" / f"{file_id}.mat", f"X{file_id}_DE_time")
        for start in window_starts(len(signal), 4096):
            begin = perf_counter()
            features = describe_window(signal[start : start + 4096], 12_000, 1797, multiples)
            predict_pair(pair, pd.DataFrame([features]))
            milliseconds.append(1000 * (perf_counter() - begin))
    middle, slow = np.percentile(milliseconds, [50, 95])
    print(f"{len(milliseconds)} windows: half under {middle:.0f} ms, 95% under {slow:.0f} ms")
    print(f"A10 (95% under 100 ms) {'passed' if slow < 100 else 'missed'} on this computer.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
