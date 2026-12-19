#!/usr/bin/env python3
"""Download preview clips from Freesound for each target class.

Needs a free Freesound API key in the FREESOUND_API_KEY environment variable.
Keeps CC0 and CC-BY clips only (no NonCommercial, no Sampling+). CC-BY clips
need credit, so every clip is logged in Data/freesound_manifest.csv with its
id, uploader, license and url. Run credits.py to build the credits list.

Safe to rerun: clips already downloaded are skipped. At most --max-per-uploader
clips are kept per uploader in each class, so one recording session cannot
dominate a class.

Usage: FREESOUND_API_KEY=... python3 Training/freesound_fetch.py
           [--per-class 80] [--pages 3] [--max-per-uploader 6]
           [--allow-nc] [--only leaf_blower,car_alarm,burglar_alarm]
"""
import argparse, collections, csv, json, os, pathlib, time, urllib.parse, urllib.request

HERE = pathlib.Path(__file__).parent
DATA = HERE / "Data"
API = "https://freesound.org/apiv2/search/text/"
FILTER_OPEN = 'license:("Creative Commons 0" OR "Attribution") duration:[1 TO 30]'
FILTER_NC = ('license:("Creative Commons 0" OR "Attribution" OR "Attribution Noncommercial") '
             'duration:[1 TO 30]')


def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-class", type=int, default=80)
    ap.add_argument("--pages", type=int, default=3)
    ap.add_argument("--max-per-uploader", type=int, default=6)
    ap.add_argument("--allow-nc", action="store_true",
                    help="also keep CC BY-NC clips (non-commercial use only)")
    ap.add_argument("--only", help="comma-separated class names to fetch")
    args = ap.parse_args()

    key = os.environ.get("FREESOUND_API_KEY")
    if not key:
        raise SystemExit("Set FREESOUND_API_KEY first.")

    classes = json.loads((HERE / "classes.json").read_text())["targets"]
    DATA.mkdir(exist_ok=True)
    manifest = DATA / "freesound_manifest.csv"
    new = not manifest.exists()

    # Uploader counts from earlier runs, so the cap holds across reruns.
    per_uploader = collections.defaultdict(collections.Counter)
    if not new:
        with manifest.open() as f:
            for row in csv.DictReader(f):
                per_uploader[row["class"]][row["username"]] += 1

    with manifest.open("a", newline="") as mf:
        w = csv.writer(mf)
        if new:
            w.writerow(["class", "id", "name", "username", "license", "url", "file"])

        for cls, queries in classes.items():
            if args.only and cls not in args.only.split(","):
                continue
            out = DATA / cls
            out.mkdir(exist_ok=True)
            seen = {p.stem for p in out.iterdir()}

            for q in queries:
                for page in range(1, args.pages + 1):
                    if len(seen) >= args.per_class:
                        break
                    params = urllib.parse.urlencode({
                        "query": q, "token": key, "page_size": 50, "page": page,
                        "filter": FILTER_NC if args.allow_nc else FILTER_OPEN,
                        "fields": "id,name,username,license,url,previews",
                    })
                    try:
                        data = json.loads(get(f"{API}?{params}"))
                    except Exception as e:  # past the last page, or a network blip
                        print(f"  {cls}: '{q}' page {page} stopped ({e})")
                        break
                    for s in data.get("results", []):
                        if len(seen) >= args.per_class:
                            break
                        if str(s["id"]) in seen:
                            continue
                        if per_uploader[cls][s["username"]] >= args.max_per_uploader:
                            continue
                        f = out / f'{s["id"]}.mp3'
                        f.write_bytes(get(s["previews"]["preview-hq-mp3"]))
                        seen.add(str(s["id"]))
                        per_uploader[cls][s["username"]] += 1
                        w.writerow([cls, s["id"], s["name"], s["username"],
                                    s["license"], s["url"], str(f)])
                        mf.flush()
                        time.sleep(0.3)
                    if not data.get("next"):
                        break
            print(cls, len(seen), "clips,", len(per_uploader[cls]), "uploaders")


if __name__ == "__main__":
    main()
