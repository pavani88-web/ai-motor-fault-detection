# AI-Powered Motor Fault Detection and Predictive Maintenance System

This project classifies the condition of motor bearings from vibration signals: normal, inner race fault, outer race fault or ball fault. It uses the public [Case Western Reserve University (CWRU) bearing data](https://engineering.case.edu/bearingdatacenter).

> **Status: Stage 2, data preparation.** The classifier is not built yet and there are no model results. This table is updated only when a stage has been tested.

| Stage | Contents | Status |
|---|---|---|
| 1 | Design, environment, bearing defect-frequency calculator | Built |
| 2 | Data download, checks, SQLite database, signal windows | Built |
| 3 | FFT, envelope analysis, features, MATLAB comparison | Planned |
| 4 | Model training and evaluation on unseen fault sizes | Planned |
| 5 | Streamlit dashboard and final report | Planned |

## What it does not do

It does not detect electrical winding faults, estimate remaining useful life, or cover other failure modes. The CWRU data contains laboratory vibration recordings with machined faults, so results will not show how the system performs on a motor in a plant.

## Documents

1. [Engineering background](docs/01-engineering-background.md)
2. [Requirements and acceptance criteria](docs/02-requirements.md)
3. [System architecture](docs/03-architecture.md)
4. [Dataset](docs/04-dataset.md)
5. [Windows setup, step by step](docs/05-windows-setup.md)
6. [Four-week roadmap](docs/06-roadmap.md)
7. [Decision log](docs/07-decision-log.md)
8. [Stage 2 explained](docs/08-stage-2-explained.md)

## Quick start on Windows

Needs Python 3.14 and Git. The [setup guide](docs/05-windows-setup.md) explains each command.

```powershell
py -V:3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python scripts/check_environment.py
python scripts/build_dataset.py
pytest
```

## License

The code uses the [MIT License](LICENSE). The CWRU data is not included and is not covered by that license.
