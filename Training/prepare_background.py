#!/usr/bin/env python3
"""Copy ESC-50 clips into Data/background, skipping classes Apple's model
already handles, so the new model learns what "none of the above" sounds like.

Usage: python3 Training/prepare_background.py /path/to/ESC-50-master
"""
import csv, json, pathlib, shutil, sys

HERE = pathlib.Path(__file__).parent
src = pathlib.Path(sys.argv[1])
exclude = set(json.loads((HERE / "classes.json").read_text())["esc50_background_exclude"])
out = HERE / "Data" / "background"
out.mkdir(parents=True, exist_ok=True)
n = 0
with (src / "meta" / "esc50.csv").open() as f:
    for row in csv.DictReader(f):
        if row["category"] in exclude:
            continue
        shutil.copy(src / "audio" / row["filename"], out / row["filename"])
        n += 1
print("background clips:", n)
