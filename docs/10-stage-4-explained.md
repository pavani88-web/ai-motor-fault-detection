# Stage 4 explained

Stage 4 trains the classifier and tests it on fault sizes it has never seen. **It missed its target.** This page shows the result and explains it.

## The result

| Model | Unseen fault sizes | Worst fold | Shuffled windows (leaky) |
|---|---|---|---|
| Always guess the most common class | 0.17 | 0.17 | 0.17 |
| Small tree using only RMS | **0.59** | 0.16 | 0.89 |
| Logistic regression, 14 features | 0.57 | 0.20 | 1.00 |
| Random forest, 14 features (main model) | 0.54 | 0.16 | 1.00 |

Scores are macro F1 over the three fault types, averaged over three folds. 1 is perfect.

Criterion A7 asked the main model to beat the best simple baseline by 0.10. It scored 0.06 **below** it. A7 is missed, and the target has not been changed.

All values come from `reports/metrics.json`, which `scripts/train_model.py` writes.

![Honest and leaky scores for each model](../reports/figures/honest_vs_shuffled.png)

This is the most useful chart in the project. With shuffled windows the random forest looks perfect. On bearings it has never seen, it does worse than a rule using only the vibration level. The leaky 1.00 must never be presented as the project's accuracy.

## Where it fails

![Confusion matrices for each held-out fault size](../reports/figures/confusion_by_fault_size.png)

Each row is the true condition, and each column is the prediction.

| Random forest recall (share found) | 0.007 inch | 0.014 inch | 0.021 inch |
|---|---|---|---|
| Inner race | 0.99 | **0.00** | 1.00 |
| Outer race | 1.00 | **0.00** | 0.08 |
| Ball | 1.00 | 0.98 | 0.43 |

- **0.014 inch:** almost every fault is called "ball". The high ball recall is not skill, because that is the answer for everything.
- **0.021 inch:** most outer race faults are called "inner race".
- **0.007 inch:** nearly perfect.

**Fault or no fault?** This part looks strong. Under 1% of faulty windows were called normal, and no normal window was called faulty. Do not claim too much from it: every normal recording comes from the same healthy bearings, which the model had already seen at other loads.

**Clipped files:** leaving out files 236 and 237 changes the random forest from 0.54 to 0.52, so they do not explain the result.

## Why it probably fails

1. **Too few bearings.** There are 1,146 windows, but each fold trains on only two bearings per fault type. The model can learn what those two look like and not what the fault type looks like.
2. **Vibration level is misleading.** The 0.014 inch race faults vibrate about as weakly as ball faults (RMS 0.10 to 0.17, compared with 0.12 to 0.14). Level-based features then point to "ball".
3. **Some faults hide.** Stage 3 found no clear envelope pattern for the 0.014 inch outer race fault or for any ball fault.

These are explanations that fit the data. They have not been proved.

## Questions an interviewer may ask

**Your model missed its target. Why show it?**
The test was fixed before training and the result is honest. Knowing that a model does not generalize is what stops a bad one from reaching a plant.

**Many papers report almost 100% on this dataset. Why not you?**
This project gets 1.00 as well, when windows are shuffled. Those test windows come from recordings the model trained on. Holding out a fault size removes that advantage.

**Why not tune the model until it passes?**
There are only three folds. Trying settings until the score rises would fit the test data, and the score would stop meaning anything.

**What would you do next?**
Test features that follow bearing physics and do not depend on vibration level, then check them once on different bearings. The CWRU fan-end files are a good candidate, because that is a different bearing model (6203) and this stage did not use them. That was done in [Stage 4b](12-stage-4b-explained.md).

## What was explored afterwards

After seeing the scores, one simple rule was tried by hand on the faulty windows: choose the fault whose envelope feature is largest, with no training. It scored 0.61, 0.57 and 0.58 on the three sizes. That average is no better than the baseline, but it never collapses on one size as the trained models do.

This rule was tried after the results were known, and it was not asked to recognize normal bearings. It is an idea to test on new data, not a result.

## Decisions to add to your log

```text
| 11 | Random forest is the main model, with settings fixed before training | Choosing the winner afterwards would inflate the score | Proposed |
| 12 | Report A7 as missed and keep the target | Changing a target after seeing the result makes it meaningless | Proposed |
```

In the log's last section, change the stages Claude wrote to "Stage 1 to 4".

## Try it yourself

1. In `src/motor_fault/train.py`, set the tree's `max_depth` to 1 and run `scripts/train_model.py` again. Predict the change first. Then undo it with `git restore src/motor_fault/train.py reports/metrics.json`.
2. Find the 0.014 inch rows in the table in [Stage 3 explained](09-stage-3-explained.md). Which numbers would you use to separate the three faults by hand?
