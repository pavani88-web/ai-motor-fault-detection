# Stage 3 explained

Stage 3 looks inside each vibration window and describes it with 14 numbers called features. There is still no machine learning.

## The parts

- `spectra.py` calculates the FFT and the envelope spectrum.
- `features.py` turns one window into 14 features.
- `scripts/build_features.py` does that for all 1,146 windows and saves them in SQLite.
- `scripts/plot_spectra.py` draws the charts below.
- `matlab/check_spectra.m` repeats the calculation independently.

## What the charts show

![Envelope spectra by class](../reports/figures/envelope_by_class.png)

The dotted lines were calculated from bearing geometry and shaft speed before looking at the signal. The inner and outer race faults peak on their lines. The inner race lines also have smaller peaks about 60 Hz to each side, which is twice the shaft speed. That fits a damaged spot that turns with the shaft, so the load on it keeps changing.

The normal bearing has peaks too, at 120, 240 and 360 Hz. These are multiples of twice the US 60 Hz supply, so they are probably electrical, and they do not sit on a bearing frequency. The lesson is that a peak alone does not mean a fault. Its frequency matters.

![Outer race faults by size](../reports/figures/envelope_outer_race_sizes.png)

A bigger fault does not always give a clearer pattern. The 0.014 inch outer race fault shows almost nothing.

## Middle (median) values on the real data

The envelope columns say how far a fault's peaks rise above the background. About 1 to 2 means nothing special.

| Condition | Size (inch) | RMS | Kurtosis | Outer | Inner | Ball | Clear pattern? |
|---|---|---|---|---|---|---|---|
| Ball | 0.007 | 0.14 | 2.9 | 1.9 | 1.7 | 1.3 | No |
| Ball | 0.014 | 0.14 | 7.7 | 1.5 | 1.3 | 1.6 | No |
| Ball | 0.021 | 0.12 | 3.3 | 2.5 | 2.5 | 1.4 | No |
| Inner race | 0.007 | 0.30 | 5.4 | 4.4 | 11.7 | 2.0 | Yes |
| Inner race | 0.014 | 0.17 | 21.0 | 2.5 | 3.1 | 1.6 | Weak |
| Inner race | 0.021 | 0.46 | 7.8 | 2.3 | 8.2 | 1.1 | Yes |
| Normal | none | 0.06 | 3.0 | 1.4 | 1.2 | 1.4 | Not expected |
| Outer race | 0.007 | 0.59 | 7.7 | 22.2 | 3.8 | 2.3 | Yes |
| Outer race | 0.014 | 0.10 | 3.0 | 1.8 | 1.9 | 1.5 | No |
| Outer race | 0.021 | 0.57 | 21.0 | 7.1 | 2.0 | 1.9 | Yes |

**What this means for Stage 4:** 0.007 and 0.021 inch race faults follow the theory. Ball faults of every size, and the 0.014 inch outer race fault, do not show their expected frequency clearly. The model will have to rely on other features there, and may fail. Expect the fold that tests on 0.014 inch to be difficult.

## The 14 features

| Feature | Plain meaning |
|---|---|
| `rms` | Overall vibration level |
| `kurtosis` | How spiky the signal is. Ordinary noise gives 3, sharp impacts give more |
| `skewness` | Whether the signal leans to one side |
| `crest_factor` | Highest peak divided by RMS |
| `share_0_1000_hz` to `share_4000_5000_hz` | Five features: the share of energy in each 1,000 Hz band |
| `spectral_centroid_hz` | The "average" frequency of the energy |
| `envelope_outer`, `envelope_inner`, `envelope_ball` | Strength of each fault's impact pattern |
| `envelope_shaft` | Strength of the once-per-turn pattern |

## Questions an interviewer may ask

**What is the envelope, and why use it?**
A defect makes the metal ring at thousands of Hz, and the ringing repeats at the fault frequency. The envelope is the outline of that ringing, so its FFT shows how often the impacts happen.

**Why the 2,000 to 5,000 Hz band?**
The impacts ring strongly there. It stops at 5,000 Hz because the resampling filter weakens the normal files just below 6,000 Hz, and a model could use that as a shortcut. The band was fixed before any model was trained and should not be adjusted to improve a score.

**How fine is the frequency detail?**
12,000 / 4,096 = 2.93 Hz per step. This is why peaks can sit slightly off the calculated line. Real balls also slip a little.

**Can two faults be confused?**
Yes. Three times the outer race frequency (322 Hz) is almost the same as twice the inner race frequency (324 Hz), and the FFT step cannot separate them. The code requires all three harmonics to be raised, which reduces the confusion.

**How do you know the code is right?**
Tests use made-up signals with known answers, such as 3,000 Hz ringing repeated 107.4 times per second. A separate script written for MATLAB gives the same peaks for a real window. See [its README](../matlab/README.md) for what has been run.

## Decisions to add to your log

An update never replaces `07-decision-log.md`, because it holds your own notes. Copy these rows into its table if you agree, or change them:

```text
| 9 | Envelope band of 2,000 to 5,000 Hz, fixed before training | Impacts ring there, and it avoids the resampling filter's edge | Proposed |
| 10 | Require all three harmonics, averaged on a log scale | One shared peak cannot look like the wrong fault | Proposed |
```

In the log's last section, also change "Stage 1 and Stage 2" to "Stage 1, 2 and 3", because Claude wrote this stage as well.

## Try it yourself

Undo each change afterwards with `git restore` followed by the file name, such as `git restore src/motor_fault/features.py`.

1. In `scripts/plot_spectra.py`, change file 130 to 133 (the same fault at 3 hp). Which way do the dotted lines move, and why?
2. In `features.py`, change `RINGING_BAND_HZ` to `(100, 1000)` and draw the charts again. What happens to the fault peaks?
3. In the terminal, start `python` and use `defect_multiples` to calculate the frequencies for a bearing you find in an SKF catalog.
