"""SQLite tables that describe the recordings, windows, features and training runs."""

import json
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


def save_features(connection: sqlite3.Connection, features: pd.DataFrame) -> None:
    """Replace the features table. The first column must be window_id."""
    if features.columns[0] != "window_id" or features.isna().any(axis=None):
        raise ValueError("Features need window_id first and no missing values.")
    columns = ", ".join(f'"{name}" REAL NOT NULL' for name in features.columns[1:])
    placeholders = ", ".join("?" for _ in features.columns)
    with connection:
        connection.execute("BEGIN")
        connection.execute("DROP TABLE IF EXISTS features")
        connection.execute(
            "CREATE TABLE features "
            f"(window_id INTEGER PRIMARY KEY REFERENCES windows (window_id), {columns})"
        )
        connection.executemany(
            f"INSERT INTO features VALUES ({placeholders})",
            features.itertuples(index=False, name=None),
        )


def read_features(connection: sqlite3.Connection) -> pd.DataFrame:
    """Return one row per window: recording details followed by features."""
    return pd.read_sql_query(
        "SELECT * FROM windows JOIN recordings USING (file_id) JOIN features USING (window_id) "
        "ORDER BY window_id",
        connection,
    )


RUN_TABLES = """
CREATE TABLE IF NOT EXISTS runs (
    run_id     INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    settings   TEXT NOT NULL,
    metrics    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS predictions (
    run_id      INTEGER NOT NULL REFERENCES runs (run_id),
    evaluation  TEXT    NOT NULL,
    model       TEXT    NOT NULL,
    fold        TEXT    NOT NULL,
    window_id   INTEGER NOT NULL REFERENCES windows (window_id),
    predicted   TEXT    NOT NULL,
    probability REAL    NOT NULL,
    PRIMARY KEY (run_id, evaluation, model, window_id)
);
"""


def save_run(
    connection: sqlite3.Connection, settings: dict, metrics: dict, predictions: pd.DataFrame
) -> int:
    """Save one training run with its predictions, and return its number."""
    connection.executescript(RUN_TABLES)
    columns = ["evaluation", "model", "fold", "window_id", "predicted", "probability"]
    with connection:
        run_id = connection.execute(
            "INSERT INTO runs (settings, metrics) VALUES (?, ?)",
            (json.dumps(settings), json.dumps(metrics)),
        ).lastrowid
        connection.executemany(
            "INSERT INTO predictions VALUES (?, ?, ?, ?, ?, ?, ?)",
            [(run_id, *row) for row in predictions[columns].itertuples(index=False, name=None)],
        )
    return run_id
