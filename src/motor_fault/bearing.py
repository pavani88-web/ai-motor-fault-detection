"""Bearing defect frequencies calculated from bearing geometry.

A small defect on a bearing part is struck at a regular rate as the shaft
turns. That rate depends only on the bearing's geometry and the shaft speed,
so it can be calculated before looking at any vibration data.
"""

from dataclasses import dataclass
from math import cos, radians


@dataclass(frozen=True)
class DefectFrequencies:
    """Defect frequencies. Units are Hz, or multiples of shaft speed."""

    outer_race: float  # BPFO: balls passing one point on the outer race
    inner_race: float  # BPFI: balls passing one point on the inner race
    ball: float  # 2 x BSF: a ball defect strikes both races on each ball turn
    cage: float  # FTF: rotation of the cage that holds the balls


def defect_multiples(
    ball_diameter: float,
    pitch_diameter: float,
    ball_count: int,
    contact_angle_deg: float = 0.0,
) -> DefectFrequencies:
    """Return defect frequencies as multiples of shaft speed.

    Both diameters must use the same unit. The formulas assume a stationary
    outer race, a rotating inner race, and balls that roll without slipping.
    """
    if ball_diameter <= 0 or pitch_diameter <= ball_diameter:
        raise ValueError("Diameters must satisfy 0 < ball_diameter < pitch_diameter.")
    if ball_count < 1:
        raise ValueError("ball_count must be at least 1.")

    ratio = ball_diameter / pitch_diameter * cos(radians(contact_angle_deg))
    return DefectFrequencies(
        outer_race=ball_count / 2 * (1 - ratio),
        inner_race=ball_count / 2 * (1 + ratio),
        ball=pitch_diameter / ball_diameter * (1 - ratio**2),
        cage=(1 - ratio) / 2,
    )


def defect_frequencies_hz(multiples: DefectFrequencies, shaft_rpm: float) -> DefectFrequencies:
    """Convert multiples of shaft speed to Hz for a given speed in rpm."""
    if shaft_rpm <= 0:
        raise ValueError("shaft_rpm must be positive.")
    shaft_hz = shaft_rpm / 60
    return DefectFrequencies(
        outer_race=multiples.outer_race * shaft_hz,
        inner_race=multiples.inner_race * shaft_hz,
        ball=multiples.ball * shaft_hz,
        cage=multiples.cage * shaft_hz,
    )
