# AI-Powered Motor Fault Detection and Predictive Maintenance System

[![CI](https://github.com/pavani88-web/ai-motor-fault-detection/actions/workflows/ci.yml/badge.svg)](https://github.com/pavani88-web/ai-motor-fault-detection/actions/workflows/ci.yml)

This project classifies motor bearing condition from vibration signals: normal, inner race fault, outer race fault or ball fault. It combines bearing physics, signal processing and machine learning, and tests the result on bearings and a machine the models never saw.

![Dashboard showing an outer race fault](reports/figures/dashboard.png)

## Results

| Test | Best model for naming faults | Naming the fault (macro F1, 1 is perfect) | Healthy windows called faulty |
|---|---|---|---|
| 1. Unseen fault sizes, same bearing position | Simple RMS rule | 0.59 (main model: 0.54) | 0% |
| 2. New bearings, same laboratory | Improved model | **0.90** | 73% |
| 3. Different machine and laboratory | Improved model | **0.72** | 85% |

**What works:** features based on impact timing name the fault type well on new bearings, and partly on a different machine.

**What does not:** telling healthy from faulty does not carry over to a different machine. In the dashboard two models work together, and that pair called 578 of 580 healthy windows faulty in test 3. This system is not ready to monitor real equipment. A healthy baseline for each machine is the likely next step.

**Targets:**

- **Test 1: missed.** The main model had to beat the RMS rule by 0.10 and scored 0.06 below it.
- **Test 2: passed,** but the target set no limit on false alarms, which was a mistake.
- **Test 3: missed.** The two models together named faults well enough but called almost every healthy window faulty.

Tests 2 and 3 followed plans written before the data was opened ([plan 2](docs/11-improvement-plan.md), [plan 3](docs/13-ottawa-plan.md)).

### Why these scores are lower than many others

![Honest and leaky scores for each model](reports/figures/honest_vs_shuffled.png)

A common shortcut shuffles short pieces of the same recordings into both training and test data. The main model scores 1.00 that way and 0.54 on fault sizes it has not seen.

## How it works

1. **Download and check** recordings, then convert them to one sampling rate.
2. **Calculate** the frequency each bearing fault should produce, from bearing geometry and shaft speed.
3. **Extract** envelope-spectrum features that show impacts at those frequencies.
4. **Classify** with random forests, stored alongside features and predictions in SQLite.
5. **Show** signals, spectra and predictions in a Streamlit dashboard.

![Envelope spectra of a normal bearing and three faults](reports/figures/envelope_by_class.png)

Built with Python, NumPy, pandas, SciPy, scikit-learn, Matplotlib, Plotly, Streamlit, SQLite, pytest and GitHub Actions.

## Run it on Windows

Needs Python 3.14 and Git. The [setup guide](docs/05-windows-setup.md) explains each command.

```powershell
py -V:3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python scripts/build_dataset.py
python scripts/build_features.py
python scripts/train_model.py
python scripts/evaluate_fan_end.py
python scripts/train_pair.py
pytest
streamlit run app/dashboard.py
```

`python scripts/evaluate_ottawa.py` repeats the third test. It downloads about 230 MB.

## Limits

It does not detect electrical winding faults or estimate remaining useful life. The CWRU faults were machined in a laboratory, and CWRU has only one set of healthy bearings. Do not use this to decide whether a machine is safe to run.

## Documents

| Design | Explained stage by stage |
|---|---|
| [Engineering background](docs/01-engineering-background.md) | [Stage 2: data](docs/08-stage-2-explained.md) |
| [Requirements](docs/02-requirements.md) | [Stage 3: signal processing](docs/09-stage-3-explained.md) |
| [Architecture](docs/03-architecture.md) | [Stage 4: first model](docs/10-stage-4-explained.md) |
| [Dataset](docs/04-dataset.md) | [Stage 4b: improvement](docs/12-stage-4b-explained.md) |
| [Roadmap](docs/06-roadmap.md) | [Stage 5: dashboard and final test](docs/14-stage-5-explained.md) |

## Use of AI assistance

Claude, an AI assistant, wrote the code, tests and documents in this repository at Pavani Chamakura's request, and ran the experiments. Pavani set the goals and requirements, and set up and ran the project on Windows. The [decision log](docs/07-decision-log.md) lists each design choice and whether Pavani has accepted it.

## Data and license

- Case Western Reserve University [Bearing Data Center](https://engineering.case.edu/bearingdatacenter). Not included here, and downloaded from the source.
- Sehri and Dumond (2023), University of Ottawa Rolling-element Dataset (UORED-VAFCLS), [doi:10.17632/y2px5tg92h.5](https://doi.org/10.17632/y2px5tg92h.5), CC BY 4.0. Not included here, and downloaded from the source.

The code uses the [MIT License](LICENSE).
