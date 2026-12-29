"""Download the CWRU recordings and build the project database.

Run from the project folder with:  python scripts/build_dataset.py
Add --include-extra to also use the 24 extra recordings.
"""

import argparse
from pathlib import Path

import pandas as pd
import requests
import yaml

from motor_fault.database import add_recording, create_database, read_windows
from motor_fault.download import download_recording
from motor_fault.prepare import load_rpm, load_signal, to_target_rate, window_starts

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DATABASE = ROOT / "data" / "processed" / "motor_fault.db"


def optional_number(value) -> float | None:
    """Turn pandas' "not a number" marker for an empty cell into None."""
    return None if pd.isna(value) else float(value)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the bearing vibration database.")
    parser.add_argument("--include-extra", action="store_true")
    args = parser.parse_args()

    settings = yaml.safe_load((ROOT / "config" / "project.yaml").read_text(encoding="utf-8"))
    target_hz = settings["signal"]["target_rate_hz"]
    window = settings["signal"]["window_samples"]

    manifest = pd.read_csv(ROOT / "data" / "manifest.csv")
    if not args.include_extra:
        manifest = manifest[manifest["use"] == "primary"]

    # Build under a temporary name, so a failed run never damages a good database.
    building = DATABASE.with_suffix(".building")
    building.unlink(missing_ok=True)
    connection = create_database(building)

    try:
        for number, row in enumerate(manifest.itertuples(), start=1):
            path = RAW / f"{row.file_id}.mat"
            downloaded = download_recording(row.url, row.sha256, path)
            signal = load_signal(path, row.signal_variable)
            signal = to_target_rate(signal, row.sample_rate_hz, target_hz)
            rpm = load_rpm(path, row.signal_variable)
            starts = window_starts(len(signal), window)
            add_recording(
                connection,
                {
                    "file_id": row.file_id,
                    "name": row.name,
                    "label": row.label,
                    "fault_diameter_in": optional_number(row.fault_diameter_in),
                    "outer_race_clock_position": optional_number(row.outer_race_clock_position),
                    "load_hp": row.load_hp,
                    "rpm": float(row.nominal_rpm) if rpm is None else rpm,
                    "rpm_source": "nominal" if rpm is None else "file",
                    "original_rate_hz": row.sample_rate_hz,
                    "rate_hz": target_hz,
                    "samples": len(signal),
                    "use": row.use,
                    "sha256": row.sha256,
                },
                starts,
                window,
            )
            action = "downloaded" if downloaded else "already here"
            print(f"[{number}/{len(manifest)}] {row.name}: {action}, {len(starts)} windows")
        table = read_windows(connection)
    except (requests.RequestException, ValueError) as error:
        print(f"\nStopped: {error}")
        print("Files already downloaded are kept. Check your internet connection and run again.")
        return 1
    finally:
        connection.close()

    building.replace(DATABASE)
    summary = table.groupby("label").agg(
        recordings=("file_id", "nunique"), windows=("window_id", "count")
    )
    print(f"\n{summary}\n\nSaved {DATABASE.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
