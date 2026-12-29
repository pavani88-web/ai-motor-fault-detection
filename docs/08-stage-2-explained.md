# Stage 2 explained

Stage 2 turns 40 files on the CWRU website into a clean, checked database. No machine learning has happened yet.

## What happens when you run it

`python scripts/build_dataset.py` does this for each recording:

1. **Download and verify** (`download.py`). It calculates the file's SHA-256 fingerprint and compares it with the one in `data/manifest.csv`. A damaged or changed file is rejected.
2. **Load the right signal** (`prepare.py`). It asks for one exact signal name and rejects empty or missing values.
3. **Match the sampling rates** (`prepare.py`). Normal files go from 48,000 to 12,000 samples per second.
4. **Cut windows** (`prepare.py`). Each window is 4096 samples, or 0.341 seconds, with no overlap.
5. **Save the details** (`database.py`). SQLite stores the recording's facts and where each window starts. The signals stay in the `.mat` files.

`splits.py` then defines the three training and test folds. Stage 4 will use them.

## Result on the real data

| Class | Recordings | Windows |
|---|---|---|
| Normal | 4 | 101 |
| Inner race | 12 | 349 |
| Ball | 12 | 348 |
| Outer race | 12 | 348 |
| **Total** | **40** | **1146** |

Normal has fewer windows, which is one reason the project reports results per class and not only overall accuracy.

## Problems found in the data

**File 99 contains file 98 as well.** File 99 (normal, 2 hp) holds its own signals plus an exact copy of file 98's. Code that takes the first drive-end signal it finds loads the 1 hp data twice. The manifest names the exact signal for every file.

**Files 98 and 99 have no shaft speed inside.** The project uses CWRU's published approximate speeds (1772 and 1750 rpm) and marks them `nominal` in the database. The signals agree: their shaft peaks are at 29.56 Hz (1774 rpm) and 29.19 Hz (1751 rpm).

**The normal files really are 48 kHz.** The shaft turns once per cycle, so its peak must sit at rpm / 60:

| File | Expected shaft peak | Peak if read as 48 kHz | Peak if read as 12 kHz |
|---|---|---|---|
| 97 (0 hp) | 29.95 Hz | 29.91 Hz | 29.96 Hz |
| 98 (1 hp) | 29.53 Hz | 29.56 Hz | 30.01 Hz |
| 99 (2 hp) | 29.17 Hz | 29.19 Hz | 30.01 Hz |
| 100 (3 hp) | 28.83 Hz | 28.76 Hz | 30.00 Hz |

As the load rises the motor slows down, and only the 48 kHz reading follows it. Read as 12 kHz, the peak stays at 30 Hz whatever the load. In true frequency that peak is 120 Hz, which is twice the US 60 Hz supply. A component at twice the supply frequency is common in motors, so it is probably electrical, although this project has not proved that.

## Questions an interviewer may ask

**Why filter before reducing the sampling rate?**
At 12,000 samples per second, nothing above 6,000 Hz can be represented. Without a filter, an 11,000 Hz vibration would appear as a false 1,000 Hz one. This is called aliasing. `resample_poly` filters first, and a test proves that an 11,000 Hz tone is removed.

**Why does the sampling rate matter to the classifier?**
Every normal file was 48 kHz and every fault file 12 kHz. A model could have separated them by that difference and learned nothing about bearings.

**Is that difference completely gone now?**
Not certainly. The two groups were recorded with different settings, and small traces may remain. This is another reason to report normal separately from the fault types.

**Why SQLite?**
It is one file, needs no server, and enforces rules. For example, it refuses an unknown label or a faulty bearing with no fault size.

**Why hold out a whole fault size?**
Windows from one recording are nearly copies. Holding out a fault size means the model is tested on bearings it has never seen.

**What is weak about the normal test?**
There is only one set of healthy bearings. Normal recordings are held out by motor load, but the bearing itself is not new to the model.

## Try it yourself

These small changes show how the code behaves. Undo each one afterwards with `git restore .`

1. In `config/project.yaml`, change `window_samples` to 2048 and rebuild. Predict the number of windows first.
2. In `data/manifest.csv`, change one character of a `sha256` value, delete that file from `data/raw`, and rebuild. Read the message.
3. In `tests/test_prepare.py`, change `X099_DE_time` in the last line of the first test to `X098_DE_time` and run `pytest`. Why does it fail?
