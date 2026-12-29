# Improvement plan (written before testing)

This plan was fixed on December 29, 2026, before any fan-end fault recording was downloaded and before any score on fan-end data was calculated. The result is in [Stage 4b explained](12-stage-4b-explained.md).

## Why a new test

The first model missed its target. The drive-end data has now been used to study the mistakes and choose new features, so scores on it are no longer a clean test. A fair check needs bearings that played no part in those choices.

## What changes

**Features.** Seven features replace the original 14. Each window is first **whitened**, which gives every frequency the same strength, so loudness and the motor's own resonances stop mattering. The features then measure only impact timing: patterns for the outer race, inner race, ball, shaft and cage, plus the side peaks of the inner race and ball.

**Model.** The same random forest with the same settings and random seed.

**How this was chosen.** Eight combinations were compared on the drive-end folds:

| Features | Logistic regression | Random forest |
|---|---|---|
| Envelope patterns | 0.40 | 0.29 |
| Whitened envelope patterns | 0.52 | **0.67** |
| Envelope patterns and spikiness | 0.50 | 0.22 |
| Whitened envelope patterns and spikiness | 0.58 | 0.54 |

The best was selected. Picking the best of eight makes 0.67 look better than it really is, so it does not count as a result.

## The test

- **Train** on all 40 primary drive-end recordings.
- **Test once** on 36 fan-end fault recordings: 12 inner race, 12 ball and 12 outer race. Every fault size and load appears once for each fault type. For the outer race, the 6 o'clock file is used where CWRU has one, and the 3 o'clock file where it does not.
- **Normal:** the fan-end sensor signal from the four normal files. This is a different healthy bearing from the drive-end one used in training.
- The fan-end sensor and the fan-end bearing geometry (6203) are used throughout.
- The original forest and both simple baselines take the same test.

## The target

Macro F1 over the three fault types must be at least 0.10 above the best simple baseline, the same rule as A7. The score is reported whatever it is, and the features, model and target do not change afterwards.

## Known limits

The fan-end bearings are new to the model, but the motor and laboratory are the same. This does not test other motors or natural wear.
