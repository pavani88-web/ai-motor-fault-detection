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

## Use of AI assistance

Claude, an AI assistant, wrote the Stage 1 and Stage 2 documents, code and tests at Pavani's request, and ran them on the CWRU data. Update this section as you write, change and test code yourself, so that it stays accurate.
