# MATLAB check (optional)

`check_spectra.m` calculates the FFT and envelope spectrum of one real window without using any Python code, and finds the envelope by a different method. Matching peaks from two separate programs are good evidence that the signal processing is right.

1. Build the dataset first (`python scripts/build_dataset.py`).
2. In MATLAB, open this folder and run `check_spectra`. No toolboxes are needed.
3. In the VS Code terminal, run `python scripts/compare_matlab.py`.

**Result so far:** the script was run in GNU Octave, a free program that runs most MATLAB code. Both peaks matched Python (FFT 3585.9 Hz, envelope 161.1 Hz). It has not been run in MATLAB itself yet, so describe it that way until you have done so.
