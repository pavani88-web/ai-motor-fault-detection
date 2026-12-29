# Engineering background

## The problem

Induction motors drive the pumps, fans, compressors and conveyors in most plants. The shaft turns on rolling bearings, and bearings wear out. A bearing that fails without warning can stop a production line and damage the shaft or the motor.

There are three common ways to manage this:

| Strategy | How it works | Weakness |
|---|---|---|
| Reactive | Repair after failure | Unplanned downtime |
| Preventive | Replace on a schedule | Healthy parts are thrown away, and early failures are still missed |
| Condition-based | Measure the machine and act on what it shows | Needs sensors and trustworthy analysis |

This project covers the analysis step of the third strategy: given a vibration recording, which bearing condition does it look like? "Predictive maintenance" in the title refers to that use. The project does not forecast when a bearing will fail.

## Parts of a ball bearing

- **Inner race:** the ring fitted to the shaft. It turns with the shaft.
- **Outer race:** the ring fixed in the motor housing. It stays still.
- **Balls:** roll between the two races.
- **Cage:** keeps the balls evenly spaced.

## Why a defect creates a pattern

Imagine a small pit in the outer race. Each time a ball rolls over it, there is a tiny impact. The balls pass at a steady rate, so the impacts repeat at a steady rate. That rate identifies the damaged part.

For `n` balls of diameter `d`, pitch diameter `D`, contact angle `θ` and shaft speed `fr` in turns per second:

| Defect | Formula | Name |
|---|---|---|
| Outer race | `(n/2) · fr · (1 − (d/D)·cos θ)` | BPFO |
| Inner race | `(n/2) · fr · (1 + (d/D)·cos θ)` | BPFI |
| Ball | `(D/d) · fr · (1 − ((d/D)·cos θ)²)` | 2 × BSF |
| Cage | `(fr/2) · (1 − (d/D)·cos θ)` | FTF |

For the drive-end bearing in this dataset at 1797 rpm (29.95 turns per second):

| Defect | Multiple of shaft speed | Frequency |
|---|---|---|
| Outer race | 3.585 | 107.4 Hz |
| Inner race | 5.415 | 162.2 Hz |
| Ball | 4.713 | 141.2 Hz |
| Cage | 0.398 | 11.9 Hz |

`src/motor_fault/bearing.py` calculates these, and `tests/test_bearing.py` compares them with the values CWRU publishes. Real balls slip slightly, so measured peaks can sit a little away from the calculated ones.

## Why a plain FFT is often not enough

An FFT shows how much of each frequency a signal contains. A bearing impact is very short, so it acts like a hammer tap: it makes the metal ring at a high natural frequency, often thousands of Hz. The FFT shows that ringing clearly, while the repetition rate we want (107 Hz, say) can be faint.

**Envelope analysis** recovers it in three steps:

1. A band-pass filter keeps the high-frequency ringing.
2. The Hilbert transform traces the outline (envelope) of the ringing, which rises at every impact.
3. An FFT of that outline shows the impact rate.

This is the same idea as AM radio demodulation: the ringing is the carrier and the impacts are the message.

## Why add machine learning

An analyst can read one envelope spectrum by eye. Machine learning combines many measurements at once and applies the same rule to every recording. The features here are chosen from bearing physics so that a prediction can be explained.

## Electrical and mechanical features

The CWRU files used here contain vibration and shaft speed, not motor current or voltage. All features in this project are therefore mechanical condition indicators, extracted with electrical engineering signal-processing methods. Electrical features would need a dataset that includes current measurements.
