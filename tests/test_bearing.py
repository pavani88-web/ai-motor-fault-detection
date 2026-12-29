"""Check the bearing formulas against values published by CWRU."""

import pytest

from motor_fault.bearing import defect_frequencies_hz, defect_multiples

# (ball diameter, pitch diameter, ball count), published multiples of shaft speed.
# Source: https://engineering.case.edu/bearingdatacenter/bearing-information
# CWRU does not list the ball counts. These are the counts that reproduce its table.
PUBLISHED = {
    "drive end 6205": (
        (0.3126, 1.537, 9),
        {"outer_race": 3.5848, "inner_race": 5.4152, "ball": 4.7135, "cage": 0.39828},
    ),
    "fan end 6203": (
        (0.2656, 1.122, 8),
        {"outer_race": 3.0530, "inner_race": 4.9469, "ball": 3.9874, "cage": 0.3817},
    ),
}


@pytest.mark.parametrize("name", PUBLISHED)
def test_multiples_match_published_values(name):
    geometry, published = PUBLISHED[name]
    calculated = defect_multiples(*geometry)
    for part, expected in published.items():
        assert getattr(calculated, part) == pytest.approx(expected, rel=1e-3), part


def test_race_multiples_add_up_to_ball_count():
    m = defect_multiples(0.3126, 1.537, 9)
    assert m.outer_race + m.inner_race == pytest.approx(9)


def test_conversion_to_hz():
    # 1800 rpm is 30 turns per second.
    m = defect_multiples(0.3126, 1.537, 9)
    assert defect_frequencies_hz(m, 1800).outer_race == pytest.approx(m.outer_race * 30)


@pytest.mark.parametrize("geometry", [(0, 1.5, 9), (2.0, 1.5, 9), (0.3, 1.5, 0)])
def test_impossible_geometry_is_rejected(geometry):
    with pytest.raises(ValueError):
        defect_multiples(*geometry)


def test_zero_speed_is_rejected():
    with pytest.raises(ValueError):
        defect_frequencies_hz(defect_multiples(0.3126, 1.537, 9), 0)
