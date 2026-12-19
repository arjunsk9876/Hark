#!/usr/bin/env python3
"""Pull jackhammer and drilling clips from UrbanSound8K (Hugging Face mirror).

UrbanSound8K is CC BY-NC 4.0: non-commercial use only. Shards are streamed one
at a time and deleted after the matching clips are saved. Needs pyarrow.
Drilling clips go in the construction class, jackhammer in jackhammer.
Clips from the same Freesound source file share an "uploader" id so the
train/test split keeps them together.
"""
import csv, io, json, pathlib, subprocess, sys, urllib.request
import pyarrow.parquet as pq

HERE = pathlib.Path(__file__).parent
DATA = HERE / "Data"
TMP = pathlib.Path(sys.argv[1])
BASE = "https://huggingface.co/datasets/danavery/urbansound8K/resolve/main/"
TARGET = {"jackhammer": "jackhammer", "drilling": "construction"}

tree = json.load(urllib.request.urlopen(
    "https://huggingface.co/api/datasets/danavery/urbansound8K/tree/main/data"))
shards = sorted(x["path"] for x in tree if x["path"].endswith(".parquet"))
manifest = DATA / "us8k_manifest.csv"
new = not manifest.exists()
TMP.mkdir(parents=True, exist_ok=True)
with manifest.open("a", newline="") as mf:
    w = csv.writer(mf)
    if new:
        w.writerow(["class", "id", "username", "license", "source"])
    for path in shards:
        local = TMP / pathlib.Path(path).name
        subprocess.run(["curl", "-sL", "-o", str(local), BASE + path], check=True)
        t = pq.read_table(local, columns=["audio", "slice_file_name", "fsID", "class"])
        kept = 0
        for audio, name, fs, cls in zip(*(t[c].to_pylist() for c in
                                          ["audio", "slice_file_name", "fsID", "class"])):
            if cls not in TARGET:
                continue
            dest = DATA / TARGET[cls]
            dest.mkdir(exist_ok=True)
            stem = "us8k_" + pathlib.Path(name).stem
            (dest / (stem + ".wav")).write_bytes(audio["bytes"])
            w.writerow([TARGET[cls], stem, f"us8k-fs{fs}", "CC BY-NC 4.0",
                        "https://urbansounddataset.weebly.com/urbansound8k.html"])
            kept += 1
        mf.flush()
        local.unlink()
        print(path, "kept", kept, flush=True)
