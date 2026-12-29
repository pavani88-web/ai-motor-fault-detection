# System architecture

All stages are built. The final result is in [Stage 5 explained](14-stage-5-explained.md).

```mermaid
flowchart TD
    A[CWRU website] -->|download and verify| B[Raw .mat files]
    M[manifest.csv] --> B
    B --> C[Clean: common sampling rate, windows]
    C --> D[Features: time, FFT, envelope]
    G[Bearing geometry and speed] --> D
    D --> E[(SQLite)]
    E --> F[Train, grouped by fault size]
    F --> H[Evaluation report]
    F --> I[Saved model]
    I --> J[Streamlit dashboard]
    E --> J
    D -.optional check.-> K[MATLAB]
```

## Parts

| Part | File | Job | Stage |
|---|---|---|---|
| Defect frequencies | `src/motor_fault/bearing.py` | Calculate where fault peaks should appear | 1 (built) |
| Download | `src/motor_fault/download.py` | Fetch and verify CWRU files | 2 (built) |
| Database | `src/motor_fault/database.py` | Create and query SQLite tables | 2 (built) |
| Preparation | `src/motor_fault/prepare.py` | Load, resample and cut windows | 2 (built) |
| Splits | `src/motor_fault/splits.py` | Hold out one fault size at a time | 2 (built) |
| Signal processing | `src/motor_fault/spectra.py` | Filters, FFT, envelope spectrum | 3 (built) |
| Features | `src/motor_fault/features.py` | Turn a window into a row of numbers | 3 (built) |
| Training | `src/motor_fault/train.py` | Baselines, models, grouped evaluation | 4 (built) |
| Pattern features | `src/motor_fault/patterns.py` | Impact timing only, ignoring loudness | 4b (built) |
| Pairing | `src/motor_fault/pairing.py` | One model finds a fault, the other names it | 5 (built) |
| Dashboard | `app/dashboard.py` | Plotly charts in Streamlit | 5 (built) |
| Validation | `matlab/` | Independent check of the spectra | 3 (built, optional) |

Each part does one job and passes its output to the next, so each can be tested alone.

## Database tables

The build scripts create all five.

| Table | One row is | Main columns |
|---|---|---|
| `recordings` | One CWRU file | file id, label, fault size, load, speed, sampling rate, SHA-256 fingerprint |
| `windows` | One slice of a recording | recording id, start sample |
| `features` | One window's measurements | window id, one column per feature |
| `runs` | One training run | date, settings, code version, metrics |
| `predictions` | One prediction | run id, window id, predicted label, probability |

Raw signals stay in the `.mat` files. The database stores where each window starts, which keeps it small.

## Features

| Group | Examples | What they respond to |
|---|---|---|
| Time | RMS, kurtosis, crest factor, skewness | Overall level, and sharp impacts |
| FFT | Energy in frequency bands, spectral centroid | Which structural frequencies ring |
| Envelope | Peak near each defect frequency and its harmonics, compared with the background | Which bearing part is damaged |

## How the model will be tested

This is the most important design choice in the project.

The usual shortcut cuts every recording into windows, shuffles them, and sends some to training and some to test. Windows from one recording are nearly copies of each other, so the model is tested on bearings it has already seen. This is called **data leakage**, and it gives scores that look excellent and mean little.

Instead, one whole fault size is held out each time:

| Fold | Train on fault sizes | Test on |
|---|---|---|
| 1 | 0.014 and 0.021 inch | 0.007 inch |
| 2 | 0.007 and 0.021 inch | 0.014 inch |
| 3 | 0.007 and 0.014 inch | 0.021 inch |

**A limit that cannot be fixed with this dataset:** all normal recordings come from one set of healthy bearings. The normal class can never be tested on an unseen healthy bearing. Normal results are reported separately with that warning, and criterion A7 uses only the three fault types.

The shuffled score is also calculated and shown next to the honest one. [Stage 4 explained](10-stage-4-explained.md) shows how much leakage inflates it.

## Folders

```text
ai-motor-fault-detection/
├── .github/workflows/ci.yml   Tests that GitHub will run after each push
├── app/                       Streamlit dashboard
├── config/project.yaml        Settings in one place
├── data/
│   ├── manifest.csv           List of recordings to use
│   ├── raw/                   Downloaded files (never committed)
│   └── processed/             Generated files (never committed)
├── docs/                      Design documents
├── matlab/                    Optional MATLAB check (Stage 3)
├── models/                    Trained models (never committed)
├── reports/figures/           Charts made by the code
├── scripts/                   Commands you run
├── src/motor_fault/           The project's Python code
├── tests/                     Automated checks
├── pyproject.toml             Project and tool settings
├── requirements.txt           Packages the system needs
└── requirements-dev.txt       The same, plus testing tools
```
