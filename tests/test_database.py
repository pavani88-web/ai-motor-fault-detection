"""Check that the database stores good records and refuses bad ones."""

import sqlite3

import pytest

from motor_fault.database import add_recording, create_database, read_windows

RECORDING = {
    "file_id": 105,
    "name": "IR007_0",
    "label": "inner_race",
    "fault_diameter_in": 0.007,
    "outer_race_clock_position": None,
    "load_hp": 0,
    "rpm": 1797.0,
    "rpm_source": "file",
    "original_rate_hz": 12000,
    "rate_hz": 12000,
    "samples": 10,
    "use": "primary",
    "sha256": "abc",
}


@pytest.fixture
def connection():
    connection = create_database(":memory:")
    yield connection
    connection.close()


def test_recording_and_windows_are_saved_together(connection):
    add_recording(connection, RECORDING, [0, 4], window=4)
    table = read_windows(connection)
    assert list(table["start_sample"]) == [0, 4]
    assert set(table["label"]) == {"inner_race"}


@pytest.mark.parametrize(
    "change",
    [
        {"label": "winding_fault"},
        {"fault_diameter_in": None},
        {"label": "normal"},  # normal, but still has a fault size
    ],
)
def test_wrong_labels_are_refused(connection, change):
    with pytest.raises(sqlite3.IntegrityError):
        add_recording(connection, RECORDING | change, [0], window=4)


def test_failed_save_leaves_nothing_behind(connection):
    with pytest.raises(sqlite3.IntegrityError):
        add_recording(connection, RECORDING, [0, 0], window=4)  # duplicate window
    assert connection.execute("SELECT COUNT(*) FROM recordings").fetchone() == (0,)


def test_same_file_cannot_be_added_twice(connection):
    add_recording(connection, RECORDING, [0], window=4)
    copy = RECORDING | {"file_id": 106, "name": "copy"}
    with pytest.raises(sqlite3.IntegrityError):
        add_recording(connection, copy, [0], window=4)
