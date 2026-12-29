# AI-Powered Motor Fault Detection and Predictive Maintenance System

This project classifies the condition of motor bearings from vibration signals: normal, inner race fault, outer race fault or ball fault. It uses the public [Case Western Reserve University (CWRU) bearing data](https://engineering.case.edu/bearingdatacenter).

> **Status: Stage 4, evaluation.** The first classifier missed its target. An improved one names fault types well on new bearings but raises too many false alarms. The dashboard is not built yet. This table is updated only when a stage has been tested.

| Stage | Contents | Status |
|---|---|---|
| 1 | Design, environment, bearing defect-frequency calculator | Built |
| 2 | Data download, checks, SQLite database, signal windows | Built |
| 3 | FFT, envelope analysis, features, MATLAB comparison | Built (compared in GNU Octave, not yet in MATLAB) |
| 4 | Model training and evaluation on unseen fault sizes | Built (target missed) |
| 4b | One improvement, tested on fan-end bearings | Built (target passed, high false alarm rate) |
| 5 | Streamlit dashboard and final report | Planned |

## Results

| Test | First random forest | Improved forest | Simple RMS rule |
|---|---|---|---|
| Drive end, unseen fault sizes (macro F1) | 0.54 | 0.67, used for choosing | 0.59 |
| Fan end, new bearings (macro F1) | 0.66 | **0.90** | 0.47 |
| Fan end, normal windows called faulty | 0% | **73%** | 1% |

Macro F1 covers the three fault types, and 1 is perfect. The improved model uses only the timing of impacts and ignores loudness. It names faults well on bearings it has never seen, but it is not usable alone because it mistakes most healthy windows for faults. [Stage 4b explained](docs/12-stage-4b-explained.md) covers the plan, the test and the limits.

![Fan-end test results](reports/figures/fan_end_test.png)

### The first model, and why shuffled tests mislead

![Honest and leaky scores for each model](reports/figures/honest_vs_shuffled.png)

Tested on fault sizes it never trained on, the random forest scores a macro F1 of **0.54** over the three fault types. A simple rule based only on vibration level scores **0.59**, so the main model missed its target of beating that rule by 0.10.

With shuffled windows, a common shortcut, the same model scores 1.00. That number is misleading, because near-copies of the test data are in the training data. [Stage 4 explained](docs/10-stage-4-explained.md) shows where the model fails and why.

The numbers come from [`reports/metrics.json`](reports/metrics.json) and [`reports/metrics_fan_end.json`](reports/metrics_fan_end.json), which the scripts create.

## What the signals show

![Envelope spectra of a normal bearing and three faults at 0 hp](reports/figures/envelope_by_class.png)

Inner and outer race faults of 0.007 inch peak where bearing geometry predicts. The ball fault does not, [Stage 3 explained](docs/09-stage-3-explained.md) covers all fault sizes.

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
9. [Stage 3 explained](docs/09-stage-3-explained.md)
10. [Stage 4 explained](docs/10-stage-4-explained.md)
11. [Improvement plan](docs/11-improvement-plan.md)
12. [Stage 4b explained](docs/12-stage-4b-explained.md)

## Quick start on Windows

Needs Python 3.14 and Git. The [setup guide](docs/05-windows-setup.md) explains each command.

```powershell
py -V:3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python scripts/check_environment.py
python scripts/build_dataset.py
python scripts/build_features.py
python scripts/plot_spectra.py
python scripts/train_model.py
python scripts/plot_results.py
python scripts/evaluate_fan_end.py
python scripts/plot_fan_end.py
pytest
```

## License

The code uses the [MIT License](LICENSE). The CWRU data is not included and is not covered by that license.
