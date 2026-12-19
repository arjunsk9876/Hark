#!/usr/bin/env python3
"""Build Split/train and Split/test from Data/.

Freesound clips are split by uploader, so clips from one person (often one
recording session) never land on both sides. Without this the test score
would be inflated. Clips with no manifest row (your own recordings) are split
per file. Background clips from ESC-50 use its own folds: fold 5 is the test
side. Background is capped so it does not drown out the six target sounds.

Usage: python3 Training/split_data.py [--test-share 0.2] [--background 250]
"""
import argparse, collections, csv, json, pathlib, random, shutil

HERE = pathlib.Path(__file__).parent
DATA = HERE / "Data"
SPLIT = HERE / "Split"
AUDIO = {".mp3", ".wav", ".m4a", ".aiff", ".caf", ".flac"}


def clips(folder):
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in AUDIO)


def put(files, side, cls):
    out = SPLIT / side / cls
    out.mkdir(parents=True, exist_ok=True)
    for f in files:
        shutil.copy(f, out / f.name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test-share", type=float, default=0.2)
    ap.add_argument("--background", type=int, default=500)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--max-per-class", type=int, default=250,
                    help="randomly keep at most this many clips per class")
    ap.add_argument("--merge", action="store_true",
                    help="combine confusable classes as listed in classes.json")
    args = ap.parse_args()
    rng = random.Random(args.seed)

    if SPLIT.exists():
        shutil.rmtree(SPLIT)

    owner = {}
    for name in ("freesound_manifest.csv", "us8k_manifest.csv"):
        if (DATA / name).exists():
            with (DATA / name).open() as f:
                for row in csv.DictReader(f):
                    owner[(row["class"], row["id"])] = row["username"]

    print(f"{'class':24} {'train':>6} {'test':>5}  test uploaders")
    merges = json.loads((HERE / "classes.json").read_text())["merges"] if args.merge else {}
    merged_from = {src: dst for dst, srcs in merges.items() for src in srcs}
    groups = collections.defaultdict(list)
    for folder in sorted(p for p in DATA.iterdir() if p.is_dir() and p.name != "background"):
        groups[merged_from.get(folder.name, folder.name)].append(folder)

    for cls, folders in sorted(groups.items()):
        by_owner = collections.defaultdict(list)
        for folder in folders:
            for c in clips(folder):
                # Uploaders are kept together across the merged source folders.
                by_owner[owner.get((folder.name, c.stem), f"own:{c.name}")].append(c)

        everything = [(o, c) for o, v in sorted(by_owner.items()) for c in v]
        if len(everything) > args.max_per_class:
            everything = rng.sample(everything, args.max_per_class)
            by_owner = collections.defaultdict(list)
            for o, c in everything:
                by_owner[o].append(c)

        owners = sorted(by_owner)
        rng.shuffle(owners)
        total = sum(len(v) for v in by_owner.values())
        want = max(1, round(total * args.test_share))
        test_owners, test = [], []
        # Add whole uploaders until test is near the target, never letting one
        # big uploader blow far past it, and always leaving train non-empty.
        for o in owners:
            if len(test) >= want:
                break
            n = len(by_owner[o])
            if test and len(test) + n > want * 1.5:
                continue
            if total - len(test) - n < total * 0.5:
                continue
            test_owners.append(o)
            test += by_owner[o]
        if not test:  # every uploader too big: take the smallest one
            o = min(owners, key=lambda k: len(by_owner[k]))
            test_owners, test = [o], list(by_owner[o])
        train = [c for o in owners if o not in test_owners for c in by_owner[o]]
        put(train, "train", cls)
        put(test, "test", cls)
        print(f"{cls:24} {len(train):6} {len(test):5}  {len(test_owners)}")

    # Background: ESC-50 names look like fold-id-take-target.wav.
    # UrbanSound8K background clips are split by Freesound source id instead.
    def in_test(c):
        if c.name.startswith("us8k_"):
            fs = owner.get(("background", c.stem), "us8k-fs0")
            return int(fs.replace("us8k-fs", "") or 0) % 5 == 0
        return c.name.startswith("5-")

    bg = clips(DATA / "background")
    test_bg = [c for c in bg if in_test(c)]
    train_bg = [c for c in bg if not in_test(c)]
    rng.shuffle(train_bg)
    rng.shuffle(test_bg)
    put(train_bg[: args.background], "train", "background")
    put(test_bg[: max(20, args.background // 4)], "test", "background")
    print(f"{'background':24} {min(len(train_bg), args.background):6} "
          f"{min(len(test_bg), max(20, args.background // 4)):5}  (ESC-50 fold 5)")


if __name__ == "__main__":
    main()
