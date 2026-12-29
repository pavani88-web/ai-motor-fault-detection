"""Streamlit dashboard for the bearing fault project.

Start it from the project folder with:  streamlit run app/dashboard.py
"""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yaml

from motor_fault.bearing import defect_frequencies_hz, defect_multiples
from motor_fault.features import RINGING_BAND_HZ
from motor_fault.pairing import describe_window, predict_pair
from motor_fault.prepare import load_rpm, load_signal, to_target_rate, window_starts
from motor_fault.spectra import envelope_spectrum
from motor_fault.train import FAULTS

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PAIR = ROOT / "models" / "pair.joblib"
REPORTS = ROOT / "reports"

BLUE, MUTED, GRID = "#257de0", "#666666", "#e4e4e4"
READABLE = {
    "normal": "Normal",
    "inner_race": "Inner race fault",
    "outer_race": "Outer race fault",
    "ball": "Ball fault",
}
LINES = {
    "Inner race (BPFI)": "inner_race",
    "Outer race (BPFO)": "outer_race",
    "Ball (2×BSF)": "ball",
}
FAN_END, DRIVE_END = "Fan end: new to the models", "Drive end: used for training"

st.set_page_config(page_title="Bearing fault detection", layout="wide")


@st.cache_data
def load_settings() -> dict:
    return yaml.safe_load((ROOT / "config" / "project.yaml").read_text(encoding="utf-8"))


@st.cache_data
def load_manifest(source: str) -> pd.DataFrame:
    """List the recordings of one bearing that are on this computer."""
    name = "manifest_fan_end.csv" if source == FAN_END else "manifest.csv"
    manifest = pd.read_csv(ROOT / "data" / name)
    if source == DRIVE_END:
        manifest = manifest[manifest["use"] == "primary"]
    return manifest[[(RAW / f"{number}.mat").exists() for number in manifest["file_id"]]]


@st.cache_data
def load_recording(
    file_id: int, variable: str, rate_hz: int, target_hz: int
) -> tuple[np.ndarray, float | None]:
    path = RAW / f"{file_id}.mat"
    return to_target_rate(load_signal(path, variable), rate_hz, target_hz), load_rpm(path, variable)


@st.cache_resource
def load_pair() -> dict:
    return joblib.load(PAIR)


def style(figure: go.Figure, x_title: str, y_title: str) -> go.Figure:
    figure.update_layout(
        height=300,
        margin={"l": 10, "r": 10, "t": 30, "b": 10},
        plot_bgcolor="white",
        hovermode="x",
        showlegend=False,
    )
    figure.update_xaxes(title=x_title, showgrid=False, color=MUTED)
    figure.update_yaxes(title=y_title, gridcolor=GRID, zeroline=False, color=MUTED)
    return figure


def signal_chart(signal: np.ndarray, rate_hz: int) -> go.Figure:
    seconds = np.arange(signal.size) / rate_hz
    line = go.Scatter(
        x=seconds,
        y=signal,
        line={"color": BLUE, "width": 1},
        hovertemplate="%{x:.4f} s, %{y:.3f} g<extra></extra>",
    )
    return style(go.Figure(line), "Time (s)", "Acceleration (g)")


def envelope_chart(signal: np.ndarray, rate_hz: int, marks: dict[str, float]) -> go.Figure:
    frequency, amplitude = envelope_spectrum(signal, rate_hz, RINGING_BAND_HZ)
    shown = (frequency > 0) & (frequency <= 600)
    ratio = amplitude[shown] / np.median(amplitude[shown])
    line = go.Scatter(
        x=frequency[shown],
        y=ratio,
        line={"color": BLUE, "width": 2},
        hovertemplate="%{x:.1f} Hz, %{y:.1f} times background<extra></extra>",
    )
    figure = go.Figure(line)
    for name, position in marks.items():
        figure.add_vline(
            x=position,
            line={"color": MUTED, "width": 1, "dash": "dot"},
            annotation_text=name,
            annotation_font={"size": 11, "color": MUTED},
        )
    return style(figure, "Frequency (Hz)", "Height compared with background")


def show_recording() -> None:
    settings = load_settings()
    rate, size = settings["signal"]["target_rate_hz"], settings["signal"]["window_samples"]
    sources = [source for source in (FAN_END, DRIVE_END) if len(load_manifest(source))]
    if not sources or not PAIR.exists():
        st.info(
            "Recordings or models are missing. In the terminal, run these first:\n\n"
            "`python scripts/build_dataset.py`\n\n`python scripts/evaluate_fan_end.py`\n\n"
            "`python scripts/train_pair.py`"
        )
        return

    left, middle, right = st.columns(3)
    source = left.selectbox("Bearing", sources)
    manifest = load_manifest(source).set_index("name")
    name = middle.selectbox("Recording", manifest.index)
    row = manifest.loc[name]
    signal, stored_rpm = load_recording(
        int(row["file_id"]), row["signal_variable"], int(row["sample_rate_hz"]), rate
    )
    rpm = stored_rpm or float(row["nominal_rpm"])
    starts = list(window_starts(len(signal), size))
    number = right.slider("Window (0.34 s each)", 1, len(starts), 1)
    window = signal[starts[number - 1] : starts[number - 1] + size]

    if source == FAN_END:
        multiples = defect_multiples(0.2656, 1.122, 8)
    else:
        st.warning("The models were trained on this recording, so a correct answer proves nothing.")
        bearing = settings["bearing"]
        multiples = defect_multiples(
            bearing["ball_diameter_in"],
            bearing["pitch_diameter_in"],
            bearing["ball_count"],
            bearing["contact_angle_deg"],
        )

    features = pd.DataFrame([describe_window(window, rate, rpm, multiples)])
    answer = predict_pair(load_pair(), features).iloc[0]
    correct = answer["predicted"] == row["label"]
    first, second, third, fourth = st.columns(4)
    first.metric("Prediction", READABLE[answer["predicted"]])
    second.metric("True condition", READABLE[row["label"]])
    third.metric("Is the prediction right?", "Yes" if correct else "No")
    fourth.metric("Shaft speed", f"{rpm:.0f} rpm")

    st.subheader("How the models decided")
    st.write(
        f"**Step 1, is there a fault?** The first model's score for a fault is "
        f"{answer['fault_score']:.0%}."
    )
    if answer["predicted"] == "normal":
        st.write("**Step 2, which fault?** Skipped, because step 1 found no fault.")
    else:
        scores = ", ".join(f"{READABLE[f].lower()} {answer[f'score_{f}']:.0%}" for f in FAULTS)
        st.write(f"**Step 2, which fault?** The improved model's scores are: {scores}.")
    st.caption("Scores show how the trees voted. They are not the chance of being right.")

    st.subheader("Envelope spectrum")
    default = list(LINES.values()).index(row["label"]) if row["label"] in FAULTS else 0
    choice = st.radio("Mark the calculated frequency for", list(LINES), default, horizontal=True)
    base = getattr(defect_frequencies_hz(multiples, rpm), LINES[choice])
    names = {
        "inner_race": ["BPFI", "2×BPFI", "3×BPFI"],
        "outer_race": ["BPFO", "2×BPFO", "3×BPFO"],
        "ball": ["2×BSF", "4×BSF", "6×BSF"],
    }[LINES[choice]]
    marks = {name: count * base for count, name in enumerate(names, start=1)}
    st.plotly_chart(envelope_chart(window, rate, marks), width="stretch")
    st.subheader("Vibration signal")
    st.plotly_chart(signal_chart(window, rate), width="stretch")
    with st.expander("Feature values for this window"):
        st.dataframe(features.T.rename(columns={0: "value"}).round(3))


def read_report(name: str) -> dict | None:
    path = REPORTS / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def result_row(name: str, scores: dict) -> dict:
    return {
        "Model": name,
        "Naming the fault (macro F1)": f"{scores['macro_f1']:.2f}",
        "Normal windows called faulty": f"{scores['normals_called_faulty']:.0%}",
        "Faulty windows called normal": f"{scores['faults_called_normal']:.0%}",
    }


def show_results() -> None:
    st.write("Macro F1 averages the three fault types. 1 is perfect.")
    first = read_report("metrics.json")
    fan_end = read_report("metrics_fan_end.json")
    ottawa = read_report("metrics_ottawa.json")
    if first:
        st.subheader("Test 1: drive end, unseen fault sizes")
        models = first["unseen_fault_sizes"]
        st.table(
            pd.DataFrame(
                [
                    result_row("RMS rule", models["rms_only"]["average"]),
                    result_row("First model", models["random_forest"]["average"]),
                ]
            ).set_index("Model")
        )
        st.write("The first model **missed** its target of beating the RMS rule by 0.10.")
    if fan_end:
        st.subheader("Test 2: fan end, new bearings in the same laboratory")
        models = fan_end["fan_end"]
        st.table(
            pd.DataFrame(
                [
                    result_row("RMS rule", models["rms_only"]),
                    result_row("First model", models["random_forest"]),
                    result_row("Improved model", models["improved_forest"]),
                ]
            ).set_index("Model")
        )
        st.write(
            "The improved model passed its target, but the target did not limit false alarms, "
            "and it raises many."
        )
    if ottawa:
        st.subheader("Test 3: a different machine (University of Ottawa)")
        names = {
            "rms_only": "RMS rule",
            "first_forest": "First model",
            "improved_forest": "Improved model",
            "pair": "Both models together",
        }
        st.table(
            pd.DataFrame(
                [result_row(label, ottawa[key]["faulty"]) for key, label in names.items()]
            ).set_index("Model")
        )
        verdict = "passed" if ottawa["target"]["passed"] else "**missed**"
        st.write(f"The two models together {verdict} the target on this machine.")


def show_limits() -> None:
    st.markdown(
        """
- **Demonstration only.** Do not use it to decide whether a machine is safe to run.
- It covers normal bearings and inner race, outer race and ball faults. It does not detect
  winding faults or estimate remaining life.
- CWRU faults were machined in a laboratory. Natural wear can look different.
- CWRU has one set of healthy bearings, so its false alarm rates may look too good.
- Fault frequencies are calculated from bearing geometry and shaft speed, so both must be known.

Data: Case Western Reserve University Bearing Data Center, and the University of Ottawa
rolling-element dataset (Sehri and Dumond, 2023, CC BY 4.0).
"""
    )


st.title("Motor bearing fault detection")
STATUS = read_report("metrics_ottawa.json")
if STATUS is None:
    st.warning(
        "Using the two models together has **not been fairly tested yet**. The idea came from "
        "looking at the fan-end recordings shown here."
    )
elif STATUS["target"]["passed"]:
    st.info("The two models together passed one test on a different machine. See Test results.")
else:
    st.warning(
        "The two models together **missed their target on a different machine**. Good answers on "
        "the recordings shown here do not carry over. See Test results."
    )
recording_tab, results_tab, limits_tab = st.tabs(["Look at a recording", "Test results", "Limits"])
with recording_tab:
    show_recording()
with results_tab:
    show_results()
with limits_tab:
    show_limits()
