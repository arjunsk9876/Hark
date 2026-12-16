# Custom sound model

Adds the six sounds Apple's built-in classifier lacks: railroad crossing bell,
car alarm, burglar alarm, jackhammer, leaf blower, construction.

1. `python3 Training/prepare_background.py <ESC-50-master>` fills `Data/background`.
2. `FREESOUND_API_KEY=... python3 Training/freesound_fetch.py` adds CC0 and CC-BY
   clips per class (capped per uploader) and logs them in `Data/freesound_manifest.csv`.
   Safe to rerun.
3. Listen to the clips and delete bad ones. Put your own recordings in the same
   class folders.
4. `python3 Training/split_data.py` makes `Split/train` and `Split/test`. Freesound
   clips are split by uploader so the test score is honest. Background is capped.
5. `swift Training/train.swift` trains, prints held-out accuracy, writes `HarkSounds.mlmodel`.
6. `python3 Training/credits.py` writes `CREDITS.md` (CC-BY needs credit).
7. Add the model to the Xcode target, wire it into `AudioClassifier`, and put the
   held-out numbers in `MeasuredAccuracy`.

Data, `Split/`, and the trained model are git-ignored.
