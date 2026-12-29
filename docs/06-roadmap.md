# Four-week roadmap

Plan on about 10 to 12 hours a week. Each week ends with a check, and the next week starts only after it passes. The numbers in brackets refer to the [acceptance criteria](02-requirements.md).

## Week 1: setup and data (Stages 1 and 2)

- Set up Python, Git and VS Code, and make the first commit
- Download the 40 primary recordings and verify them
- Confirm the sampling rate of the normal files
- Create the SQLite database, resample, and cut windows

**Check:** A1 to A4 pass. You can explain why the data is split by fault size.

## Week 2: signal processing (Stage 3)

- Write FFT and envelope functions, tested first on made-up signals
- Plot one recording per class and mark the calculated defect frequencies
- Calculate the features and store them
- Optional: repeat one spectrum in MATLAB and compare

**Check:** A5 passes. You can point to a fault peak and explain it.

## Week 3: machine learning (Stage 4)

- Score the simple baselines first
- Train logistic regression and a random forest
- Evaluate on unseen fault sizes, then compare with the shuffled split
- Study the mistakes: which class, fault size and load?

**Check:** A7 to A9 are measured and written down, whether passed or missed.

## Week 4: dashboard and presentation (Stage 5)

- Build the Streamlit dashboard
- Finish the tests and measure prediction time
- Write the results and limitations, and freeze all package versions
- Review everything, then decide whether to publish on GitHub

**Check:** A10 and A11 pass, and the setup works in a fresh folder.

## If time runs short

Drop these first, in this order: MATLAB comparison, extra recordings, second model. Do not drop the evaluation on unseen fault sizes.
