"""SQLite tables that describe the recordings and their windows."""

import sqlite3
from collections.abc import Iterable
from pathlib import Path

import pandas as pd

SCHEMA = """
CREATE TABLE recordings (
    file_id                   INTEGER PRIMARY KEY,
    name                      TEXT    NOT NULL UNIQUE,
    label                     TEXT    NOT NULL
        CHECK (label IN ('normal', 'inner_race', 'outer_race', 'ball')),
    fault_diameter_in         REAL,
    outer_race_clock_position INTEGER,
    load_hp                   INTEGER NOT NULL,
    rpm                       REAL    NOT NULL,
    rpm_source                TEXT    NOT NULL CHECK (rpm_source IN ('file', 'nominal')),
    original_rate_hz          INTEGER NOT NULL,
    rate_hz                   INTEGER NOT NULL,
    samples                   INTEGER NOT NULL,
    use                       TEXT    NOT NULL CHECK (use IN ('primary', 'extra')),
    sha256                    TEXT    NOT NULL UNIQUE,
    -- Healthy bearings have no fault size. Faulty ones must have one.
    CHECK ((label = 'normal') = (fault_diameter_in IS NULL))
);

CREATE TABLE windows (
    window_id    INTEGER PRIMARY KEY,
    file_id      INTEGER NOT NULL REFERENCES recordings (file_id),
    start_sample INTEGER NOT NULL,
    length       INTEGER NOT NULL,
    UNIQUE (file_id, start_sample)
);
"""


def create_database(path: Path | str) -> sqlite3.Connection:
    """Create an empty database and return an open connection to it."""
    connection = sqlite3.connect(path)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA)
    return connection


def add_recording(
    connection: sqlite3.Connection, recording: dict, starts: Iterable[int], window: int
) -> None:
    """Save one recording and its windows. If any part fails, nothing is saved."""
    columns = ", ".join(recording)
    placeholders = ", ".join(f":{name}" for name in recording)
    with connection:
        connection.execute(f"INSERT INTO recordings ({columns}) VALUES ({placeholders})", recording)
        connection.executemany(
            "INSERT INTO windows (file_id, start_sample, length) VALUES (?, ?, ?)",
            [(recording["file_id"], start, window) for start in starts],
        )


def read_windows(connection: sqlite3.Connection) -> pd.DataFrame:
    """Return one row per window, with the details of its recording."""
    return pd.read_sql_query(
        "SELECT * FROM windows JOIN recordings USING (file_id) ORDER BY window_id", connection
    )
