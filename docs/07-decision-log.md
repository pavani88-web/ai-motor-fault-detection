# Decision log

This records why the project is built the way it is. "Proposed" means Pavani has not confirmed it yet. After reading the reason, change it to "Accepted", or write what you chose instead and why.

| # | Decision | Reason | Status |
|---|---|---|---|
| 1 | Test on unseen fault sizes, not shuffled windows | Shuffling leaks nearly identical windows into the test set | Proposed |
| 2 | Use drive-end faults at 12 kHz | All three fault types exist at three shared sizes | Proposed |
| 3 | Use only the 6 o'clock outer race files in the primary set | Keeps the three fault types balanced at 12 recordings each | Proposed |
| 4 | Physics-based features with classical models before any neural network | Few bearings, and predictions stay explainable | Proposed |
| 5 | Windows of 4096 samples | 0.341 s covers about 10 shaft turns and gives 2.9 Hz frequency steps | Proposed |
| 6 | MIT License for the code | Short, common, and lets employers read and run the code | Proposed |
| 7 | Hold out normal recordings by motor load: 0 hp, 1 hp, then 2 and 3 hp | Only one healthy bearing set exists, so this is the strongest split available for normal | Proposed |
| 8 | Use CWRU's published speed where a file has none | The shaft peaks in files 98 and 99 agree with it | Proposed |
| 9 | Envelope band of 2,000 to 5,000 Hz, fixed before training | Impacts ring there, and it avoids the resampling filter's edge | Proposed |
| 10 | Require all three harmonics, averaged on a log scale | One shared peak cannot look like the wrong fault | Proposed |
| 11 | Random forest is the main model, with settings fixed before training | Choosing the winner afterwards would inflate the score | Proposed |
| 12 | Report A7 as missed and keep the target | Changing a target after seeing the result makes it meaningless | Proposed |
| 13 | Improve the classifier once before building the dashboard | Shows how a failure was diagnosed and fixed. The AI assistant made this call, not Pavani | Open: Pavani to confirm or change |
| 14 | Use whitened, timing-only features for naming fault types | Best of eight combinations on drive-end data, then tested once on fan-end data | Proposed |
| 15 | Show both models together in the dashboard, with a warning | It demonstrates the method, but it failed on a different machine | Proposed |
| 16 | Stop improving here and report the limits | Another change would need another unused dataset for a fair test | Proposed |

## Use of AI assistance

An AI assistant wrote the code, tests and documents for Stages 1 to 5 at Pavani's request, and ran the experiments. Pavani set the goals and requirements, and set up and ran the project on Windows. The assistant also made decision 13 before Pavani had reviewed it.
