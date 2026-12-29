# Stage 4b explained

The first model missed its target. Stage 4b made one improvement, following a [plan](11-improvement-plan.md) fixed beforehand, and tested it once on bearings that had never been used.

## The result

| Model | First test: drive end, unseen sizes | New test: fan-end bearings | Normal windows called faulty, new test |
|---|---|---|---|
| Always guess one class | 0.17 | 0.17 | 100% |
| Small tree using only RMS | 0.59 | 0.47 | 1% |
| Logistic regression | 0.57 | 0.36 | 0% |
| First random forest | 0.54 | 0.66 | 0% |
| **Improved forest** | 0.67 (used for choosing, not a fair score) | **0.90** | **73%** |

The first two number columns are macro F1 over the three fault types. The numbers come from `reports/metrics_fan_end.json`.

**The good news:** the improved model names the fault type well on new bearings. It beats the best simple baseline by 0.43, and the target was 0.10.

**The bad news:** it calls 73% of normal windows faulty, and gets all four normal recordings wrong by majority vote. Used alone, it would raise constant false alarms. It is not ready to monitor a machine.

![Fan-end test results](../reports/figures/fan_end_test.png)

The earlier result still stands: criterion A7 was missed on the drive-end data. This is a second, separate test.

## Details of the improved model

| True condition | Called normal | Called inner race | Called outer race | Called ball |
|---|---|---|---|---|
| Normal | 27 | 0 | 16 | 58 |
| Inner race | 0 | 322 | 2 | 24 |
| Outer race | 0 | 8 | 312 | 28 |
| Ball | 39 | 5 | 15 | 289 |

By majority vote over each recording, it names 35 of the 36 faulty recordings correctly.

## Why it changed

**Whitening** gives every frequency the same strength, so only the timing of the impacts is left. The first model learned how loud and how resonant the training bearings were. Timing depends on bearing geometry, which is known for any bearing, so it transfers better.

**The cost:** a healthy bearing has no impact pattern, and a weak ball fault barely has one. Without loudness to separate them, the model often guesses "ball" for a healthy bearing.

**The target missed this.** The scoring rule covered only fault types, and false alarms were reported separately with no limit. The drive-end folds already showed the same problem (80% of normal windows called faulty). A better plan would have set a limit on false alarms too.

## Is 0.90 believable?

A high score should be questioned, so one check was made afterwards: the same model took the test using the wrong bearing's geometry. The score fell to 0.16. The model really does depend on the calculated fault frequencies and not on some hidden clue.

Reasons to stay careful:

- The test has only nine fan-end fault bearings if each fault type and size is one bearing. The 1,000 or so windows are not independent.
- The motor, laboratory and machined faults are the same as in training.
- File 279 stores a shaft speed of 1732 rpm, but its signal shows about 1774 rpm. The test used the stored value, as planned.
- The fan-end data has now been used. Any later change needs yet another new dataset for a fair test.

## An idea for the dashboard

The two models have opposite strengths. The first forest can decide **whether** there is a fault, and the improved one can say **which** fault. Tried afterwards on the fan-end data, this pair scored a macro F1 of 0.91 with no false alarms.

This idea came after seeing the results, so it is **not a test result** and must not be quoted as one. The first forest may also be recognizing the normal recordings by how they were recorded. A fair test needs new data. `scripts/explore_fan_end.py` makes these checks. [Stage 5](14-stage-5-explained.md) ran that fair test on a different machine, and the pair missed its target.

## Questions an interviewer may ask

**What did you do when the model failed?**
Found the likely cause (it relied on loudness), changed only that, wrote down the test in advance, and tested once on unused bearings.

**Which number should I trust?**
0.90 for naming the fault type on new bearings in the same laboratory, together with the 73% false alarm rate. Quoting only the first would be misleading.

**Why does whitening help?**
Impacts line up many frequencies at the same moment. That alignment is stored in the phase, which whitening keeps, while loud but unhelpful tones lose their advantage.

**When does whitening fail?**
A test on made-up signals showed that perfectly even impacts with noise become hard to see, because whitening also lifts the noise between their frequencies. Real balls slip by about 1%, which spreads the energy and avoids this.

## Decisions to add to your log

```text
| 13 | Improve the classifier once before building the dashboard | Shows how a failure was diagnosed and fixed. Claude made this call, not Pavani | Open: Pavani to confirm or change |
| 14 | Use whitened, timing-only features for naming fault types | Best of eight combinations on drive-end data, then tested once on fan-end data | Proposed |
```
