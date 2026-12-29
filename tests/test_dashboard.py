"""Open the dashboard without a browser and check what it shows."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).parents[1]
READY = (ROOT / "models" / "pair.joblib").exists() and (ROOT / "data/raw/318.mat").exists()


@pytest.fixture
def app():
    return AppTest.from_file(str(ROOT / "app" / "dashboard.py"), default_timeout=60).run()


def test_dashboard_opens_and_always_shows_its_status(app):
    assert not app.exception
    assert len(app.warning) + len(app.info) >= 1


@pytest.mark.skipif(not READY, reason="run evaluate_fan_end.py and train_pair.py first")
def test_changing_the_recording_updates_the_answer(app):
    app.selectbox[1].select("FE_OR007@6_0").run()
    assert not app.exception
    shown = {metric.label: metric.value for metric in app.metric}
    assert shown["True condition"] == "Outer race fault"
    assert shown["Shaft speed"] == "1797 rpm"


@pytest.mark.skipif(not READY, reason="run evaluate_fan_end.py and train_pair.py first")
def test_training_recordings_carry_a_warning(app):
    app.selectbox[0].select("Drive end: used for training").run()
    assert not app.exception
    assert any("trained on this recording" in warning.value for warning in app.warning)
