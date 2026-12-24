"""Download what the walking route check needs: roads, rivers, recorded floods, and the flood maps around every site.

    python scripts/fetch_ways_out.py --raw <folder> [--only borders|roads|rivers|recorded|maps]

About 700 MB, and an hour or so for the flood maps, one request at a time. Files that are there already are kept.
"""

from __future__ import annotations

import argparse
import gzip
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from fetch_flood_maps import MAPS, SIDE, classes, picture

ROOT = Path(__file__).resolve().parents[1]
OS = "https://api.os.uk/downloads/v1/products/{}/downloads?area=GB&format=ESRI%C2%AE+Shapefile&redirect"
RECORDED = "https://environment.data.gov.uk/geoservices/datasets/8c75e700-d465-11e4-8b5b-f0def148f590/ogc/features/v1/collections/Recorded_Flood_Outlines/items"
BORDERS = "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/Countries_December_2023_Boundaries_UK_BGC/FeatureServer/0/query?where=1%3D1&outFields=CTRY23NM&outSR=27700&f=geojson"
AROUND = 5_000 # metres of flood map wanted on every side of a site
PAGE = 500


def download(url: str, out: Path):
    if out.exists():
        return
    part = out.with_suffix(".part")
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        done, told = 0, 0
        with open(part, "wb") as f:
            for block in r.iter_content(1 << 20):
                f.write(block)
                done += len(block)
                if done - told > 100e6:
                    told = done
                    print(f"  {out.name}: {done / 1e6:.0f} MB", flush=True)
    part.rename(out)
    print(out.name, f"{out.stat().st_size / 1e6:.0f} MB", flush=True)


def recorded(folder: Path):
    """Every recorded flood outline in England, in pages of 500, as they come."""
    folder.mkdir(exist_ok=True)
    s, start = requests.Session(), 0
    while True:
        f = folder / f"{start:06d}.json.gz"
        if f.exists():
            got = json.loads(gzip.decompress(f.read_bytes()))
        else:
            for wait in (20, 60, 300, None):
                try:
                    r = s.get(RECORDED, params={"limit": PAGE, "startIndex": start, "f": "application/geo+json"}, timeout=300)
                    r.raise_for_status()
                    got = r.json()
                    break
                except (requests.RequestException, ValueError) as e:
                    if wait is None:
                        raise
                    print(f"  {type(e).__name__}, trying again in {wait} s", flush=True)
                    time.sleep(wait)
            f.write_bytes(gzip.compress(json.dumps(got).encode()))
            time.sleep(1)
        n = len(got["features"])
        if start % 5000 == 0:
            print(f"  recorded floods from {start}: {n}, of {got.get('numberMatched')}", flush=True)
        if n < PAGE:
            print("recorded floods:", start + n, flush=True)
            return
        start += PAGE


def squares() -> list[tuple[int, int]]:
    """The 20 km squares that hold a site or lie within AROUND of one, those with most sites first."""
    d = pd.read_csv(ROOT / "data/sites.csv.gz", usecols=["e", "n"])
    own = pd.Series(list(zip(d.e // SIDE * SIDE, d.n // SIDE * SIDE))).value_counts()
    near = set()
    for a in (-AROUND, 0, AROUND):
        for b in (-AROUND, 0, AROUND):
            near |= set(zip(((d.e + a) // SIDE * SIDE).tolist(), ((d.n + b) // SIDE * SIDE).tolist()))
    return list(own.index) + sorted(k for k in near - set(own.index) if min(k) >= 0)


def maps(folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    s, todo = requests.Session(), squares()
    print(len(todo), "squares of flood map", flush=True)
    for i, (x, y) in enumerate(todo, 1):
        out = folder / f"{x}_{y}.npz"
        if not out.exists():
            got = {}
            for name, (service, layer, colours) in MAPS.items():
                got[name], got[name + "_cover"] = classes(picture(s, service, layer, x, y), colours)
            np.savez_compressed(out, **got)
            time.sleep(2)
        if i % 20 == 0:
            print(f"  flood maps: {i} of {len(todo)}", flush=True)
    print("flood maps done", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--only", choices=("borders", "roads", "rivers", "recorded", "maps"), nargs="+")
    a = ap.parse_args()
    raw = a.raw / "planning"
    raw.mkdir(parents=True, exist_ok=True)
    jobs = {
        "borders": lambda: download(BORDERS, raw / "countries.json"),
        "rivers": lambda: download(OS.format("OpenRivers"), raw / "open_rivers.zip"),
        "roads": lambda: download(OS.format("OpenRoads"), raw / "open_roads.zip"),
        "recorded": lambda: recorded(raw / "recorded_floods"),
        "maps": lambda: maps(raw / "flood"),
    }
    for name, job in jobs.items():
        if not a.only or name in a.only:
            job()


if __name__ == "__main__":
    main()
