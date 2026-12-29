# Ottawa test plan (written before testing)

This plan was fixed on December 29, 2026, before any file of this dataset was downloaded. The result is in [Stage 5 explained](14-stage-5-explained.md).

## Why

Pairing the two models looked good on the CWRU fan-end data, but the idea came from looking at that same data. A fair test needs data that played no part in the idea. It should also have many healthy bearings, because CWRU has only one set.

## The data

University of Ottawa rolling-element dataset (UORED-VAFCLS), by Sehri and Dumond, 2023, [doi:10.17632/y2px5tg92h.5](https://doi.org/10.17632/y2px5tg92h.5), license CC BY 4.0. It uses a different motor, laboratory and sensor. Each of 20 bearings was recorded healthy, then with a developing fault, then faulty.

## The test

- **Models:** both forests exactly as they are in Stage 4b, trained only on CWRU drive-end data. The first decides whether there is a fault, and the improved one names it.
- **Faulty:** the 15 final-stage recordings, five each of inner race, outer race and ball.
- **Normal:** all 20 healthy recordings. Each is a different bearing.
- **Reported separately, not part of the target:** the 15 developing-fault recordings.
- **Left out:** cage fault recordings, because this project does not support that class.
- **Preparation:** resample from 42,000 to 12,000 samples per second, convert m/s² to g, cut windows of 4096 samples, and use the speed stored in each file.
- **Geometry:** 8 balls of 6.77 mm on a 28.50 mm pitch diameter, as given for the dataset's bearings.

## The target

All three must hold for the pair on the final-stage faults:

1. Macro F1 over the fault types at least 0.10 above the best simple baseline.
2. At most 10% of normal windows called faulty. Stage 4b had no such limit, which was a mistake.
3. At most 10% of faulty windows called normal.

The result is reported whatever it is. The models and rules do not change afterwards.

## What to expect

The first model relies on vibration level, and level differs between machines. It may well fail here.
