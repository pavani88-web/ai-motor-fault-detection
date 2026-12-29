# Stage 5 explained: dashboard and final test

## The dashboard

![Dashboard showing an outer race fault](../reports/figures/dashboard.png)

Start it with `streamlit run app/dashboard.py`. It has three tabs:

- **Look at a recording:** choose a recording and a window. It shows the prediction, the true condition, how the models decided, the envelope spectrum with calculated fault frequencies, and the raw signal.
- **Test results:** all three tests, including the ones that missed their targets.
- **Limits:** what the system must not be used for.

It uses two models together. The first decides whether there is a fault, and the improved one names it.

## The final test: a different machine

The pairing was an idea from the fan-end data, so it needed new data. Following a [plan](13-ottawa-plan.md) fixed beforehand, it was tested once on the University of Ottawa dataset: a different motor, laboratory and sensor, with 20 healthy bearings.

| Model | Naming the fault (macro F1) | Normal windows called faulty | Faulty windows called normal |
|---|---|---|---|
| Always guess one class | 0.17 | 100% | 0% |
| RMS rule | 0.17 | 100% | 0% |
| First model | 0.46 | 100% | 2% |
| Improved model | 0.72 | 85% | 8% |
| **Both together** | **0.72** | **100%** (578 of 580) | 2% |

**The pair missed its target.** It passed two of the three conditions, but it calls almost every healthy window faulty. On this machine it cannot tell healthy from faulty at all.

**Naming the fault partly carried over.** On final-stage faults, the improved model named 12 of 15 recordings correctly by majority vote (inner race 4 of 5, outer race 3 of 5, ball 5 of 5). Its habit of answering "ball" when unsure helps the ball score, so that part is weaker than it looks.

The numbers come from `reports/metrics_ottawa.json`.

## What the three tests say together

| Question | Same laboratory | Different machine |
|---|---|---|
| Can it name the fault? | Yes, 0.90 on new bearings | Partly, 0.72 |
| Can it tell healthy from faulty? | It appeared to | **No** |

The first model learned how CWRU's one healthy bearing set vibrates, mostly how quietly. A different machine has a different normal level, so everything looks faulty. The perfect fault detection seen in the first two tests was an effect of the dataset. Stage 4 warned about this, and the Ottawa test confirmed it.

**The likely fix** is the usual practice in industry: record each machine while it is healthy, then compare it with its own baseline. This project has not built or tested that. It would need another fresh dataset, because the Ottawa data has now been used.

## Acceptance criteria

| ID | Result |
|---|---|
| A1 Defect frequencies within 0.1% | Passed |
| A2 Setup and tests on Windows | Passed on Pavani's computer at Stage 4b (72 tests). Stage 5 still has to be run there |
| A3 Recordings downloaded | Passed, 40 of 40 |
| A4 No shared fault sizes | Passed |
| A5 Peaks within one frequency bin | Passed |
| A6 MATLAB comparison | Matched in GNU Octave. Not yet run in MATLAB |
| A7 Main model beats the baseline by 0.10 | **Missed**, 0.06 below it |
| A8 Every class and fold reported | Passed |
| A9 Two identical runs | Passed |
| A10 95% of windows under 100 ms | Not yet measured on Pavani's computer. Run `python scripts/measure_speed.py` |
| A11 Tests pass, 80% coverage | Passed, 100% of `src` lines |

## Questions an interviewer may ask

**What is the most important thing you learned?**
A model can look perfect at detecting faults and still have learned only one machine's normal level. Testing on a different machine revealed it.

**Would you deploy this?**
No. It would raise an alarm on healthy machines. I would first add a healthy baseline for each machine and test that on new data.

**What part would you keep?**
The physics-based fault naming. It works from bearing geometry and speed, and it was the only part that partly carried over to a different machine.

## Decisions to add to your log

```text
| 15 | Show both models together in the dashboard, with a warning | It demonstrates the method, but it failed on a different machine | Proposed |
| 16 | Stop improving here and report the limits | Another change would need another unused dataset for a fair test | Proposed |
```
