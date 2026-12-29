# Dataset

**Source:** [Case Western Reserve University Bearing Data Center](https://engineering.case.edu/bearingdatacenter)

## How it was recorded

CWRU ran a 2 hp motor at loads of 0 to 3 hp (about 1797 to 1730 rpm). Single defects were machined into bearings by electro-discharge machining, then vibration was measured by accelerometers on the motor housing.

These are laboratory defects with clean shapes. Natural wear looks different and develops over time.

## What is in a file

Each recording is a MATLAB `.mat` file. For file 105 the names look like `X105_DE_time`:

| Ending | Meaning |
|---|---|
| `DE_time` | Drive-end vibration, the signal used here |
| `FE_time` | Fan-end vibration |
| `BA_time` | Base-plate vibration (some files) |
| `RPM` | Shaft speed (missing from files 98, 99 and the 0.028 inch files) |

## Recordings chosen

`data/manifest.csv` lists 64 recordings with their CWRU links. Of these, 40 are the **primary** set:

| Class | Fault sizes (inch) | Loads | Recordings |
|---|---|---|---|
| Normal | none | 0, 1, 2, 3 hp | 4 |
| Inner race | 0.007, 0.014, 0.021 | 0, 1, 2, 3 hp | 12 |
| Ball | 0.007, 0.014, 0.021 | 0, 1, 2, 3 hp | 12 |
| Outer race, 6 o'clock position | 0.007, 0.014, 0.021 | 0, 1, 2, 3 hp | 12 |

The other 24 are marked **extra**, for later experiments:

- Outer race faults at 3 and 12 o'clock (16 files). CWRU has none at 0.014 inch.
- 0.028 inch faults (8 files). There is no outer race version, and CWRU used a different bearing brand.

## Traps to handle

1. **Different sampling rates.** The chosen fault files were sampled at 12,000 samples per second. Published studies identify the normal files as 48,000. Without a correction, a model could recognize "normal" by the sampling rate instead of by the bearing's condition. The shaft-speed peak in the data [confirms this](08-stage-2-explained.md). The normal files are resampled to 12,000 with an anti-aliasing filter.
2. **Few bearings.** There are many samples but only one bearing for each fault type and size. See the test plan in [System architecture](03-architecture.md).
3. **Imperfect files.** Smith and Randall report clipping in files 236 and 237, both in the primary set. They are marked in the manifest, and [Stage 4](10-stage-4-explained.md) compares results with and without them.
4. **Confusing contents.** File 99 also holds a copy of file 98, and the 0.028 inch files use signal names that do not match their file numbers. The `signal_variable` column in the manifest gives the exact name to load.

## Usage conditions

The CWRU data pages state no license and no explicit permission to redistribute (checked December 29, 2026). This project therefore:

- does not store or re-upload any CWRU file
- downloads directly from CWRU onto each user's computer
- credits CWRU wherever results are shown

## References

- CWRU Bearing Data Center: [apparatus](https://engineering.case.edu/bearingdatacenter/apparatus-and-procedures), [bearing information](https://engineering.case.edu/bearingdatacenter/bearing-information), [normal data](https://engineering.case.edu/bearingdatacenter/normal-baseline-data), [12k drive-end fault data](https://engineering.case.edu/bearingdatacenter/12k-drive-end-bearing-fault-data)
- Smith and Randall, ["Rolling element bearing diagnostics using the Case Western Reserve University data: A benchmark study"](https://www.researchgate.net/publication/276248554_Rolling_Element_Bearing_Diagnostics_Using_the_Case_Western_Reserve_University_Data_A_Benchmark_Study), 2015. Signal quality by file.
- ["Benchmarking deep learning models for bearing fault diagnosis using the CWRU dataset: A multi-label approach"](https://arxiv.org/abs/2407.14625), 2024. Normal files at 48 kHz, and one healthy bearing pair.
- ["Towards a more realistic evaluation of machine learning models for bearing fault diagnosis"](https://arxiv.org/abs/2509.22267), 2025. Data leakage in bearing studies.
