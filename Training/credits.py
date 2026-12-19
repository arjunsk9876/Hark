#!/usr/bin/env python3
"""Write Training/CREDITS.md from the Freesound manifest.

CC-BY clips must credit their uploader. Even if the model ships without the
clips, keeping this list is the honest record of what it learned from.
"""
import csv, collections, pathlib

HERE = pathlib.Path(__file__).parent
rows = list(csv.DictReader((HERE / "Data" / "freesound_manifest.csv").open()))
lic = collections.Counter(r["license"] for r in rows)
out = ["# Training data credits", "",
       "Audio clips from Freesound (https://freesound.org), used to train the extra",
       "sound model. ESC-50 (Piczak, 2015, CC BY-NC 3.0) supplies the background class.",
       "UrbanSound8K (Salamon, Jacoby, Bello, 2014, CC BY-NC 4.0, non-commercial) supplies",
       "jackhammer and drilling clips (see Data/us8k_manifest.csv).", "",
       "Licenses: " + ", ".join(f"{k}: {v}" for k, v in lic.items()), ""]
for cls in sorted({r["class"] for r in rows}):
    out += [f"## {cls}", ""]
    for r in (r for r in rows if r["class"] == cls):
        out.append(f'- "{r["name"]}" by {r["username"]} ({r["license"].split("/")[-3] if "/" in r["license"] else r["license"]}) {r["url"]}')
    out.append("")
(HERE / "CREDITS.md").write_text("\n".join(out))
print("wrote Training/CREDITS.md,", len(rows), "clips")
