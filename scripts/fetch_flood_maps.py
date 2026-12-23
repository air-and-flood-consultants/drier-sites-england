"""Download the Environment Agency's flood maps as pictures, 10 m to a pixel, for the 20 km squares that hold a register site.

    python scripts/fetch_flood_maps.py --raw <folder>

Two maps: Flood Zones 2 and 3 (rivers and sea) and the risk of flooding from surface water (high, medium, low). Each square becomes one
small file with the share of every pixel that is in each class. Files that are there already are kept.
"""

from __future__ import annotations

import argparse
import io
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from PIL import Image
from pyproj import Transformer

BASE = "https://environment.data.gov.uk/spatialdata/"
SIDE, PIXELS = 20_000, 2000
MAPS = {
    "zones": ("flood-map-for-planning-flood-zones", "Flood_Zones_2_3_Rivers_and_Sea", {"zone3": (57, 67, 134), "zone2": (155, 207, 251)}),
    "surface": ("nafra2-risk-of-flooding-from-surface-water", "rofsw", {"high": (85, 91, 157), "medium": (154, 159, 222), "low": (195, 224, 255)}),
}


def picture(session, service, layer, x, y):
    q = dict(service="WMS", version="1.3.0", request="GetMap", layers=layer, styles="", crs="EPSG:27700", bbox=f"{x},{y},{x + SIDE},{y + SIDE}", width=PIXELS, height=PIXELS, format="image/png", transparent="true")
    for wait in (60, 180, 600, None):  # the service asks for patience when it is busy
        try:
            r = session.get(f"{BASE}{service}/wms", params=q, timeout=300)
            r.raise_for_status()
            if not r.headers.get("content-type", "").startswith("image"):
                raise ValueError(r.text[:200])
            return np.asarray(Image.open(io.BytesIO(r.content)).convert("RGBA"))
        except (requests.RequestException, ValueError, OSError) as e:
            if wait is None:
                raise
            print(f"  {type(e).__name__}, trying again in {wait} s", flush=True)
            time.sleep(wait)


def classes(rgba, colours):
    """0 for dry, otherwise 1, 2, 3 for the nearest colour of the legend; and how much of the pixel is covered, 0 to 255."""
    cover = rgba[..., 3]
    kind = np.zeros(cover.shape, np.uint8)
    wet = cover > 12
    d = np.stack([((rgba[wet][:, :3].astype(np.int32) - c) ** 2).sum(1) for c in colours.values()])
    kind[wet] = d.argmin(0) + 1
    return kind, np.where(wet, cover, 0).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, required=True)
    raw = ap.parse_args().raw / "planning"
    (raw / "flood").mkdir(parents=True, exist_ok=True)
    p = pd.read_csv(raw / "brownfield-land.csv", usecols=["point"]).point.dropna().str.extract(r"POINT\s*\(([-\d.]+) ([-\d.]+)\)").astype(float).dropna()
    e, n = Transformer.from_crs(4326, 27700, always_xy=True).transform(p[0].to_numpy(), p[1].to_numpy())
    ok = np.isfinite(e) & (e > 80_000) & (e < 660_000) & (n > 0) & (n < 660_000)
    squares = pd.Series(list(zip((e[ok] // SIDE * SIDE).astype(int), (n[ok] // SIDE * SIDE).astype(int)))).value_counts()
    print(len(squares), "squares", flush=True)
    s = requests.Session()
    for i, (x, y) in enumerate(squares.index, 1):
        out = raw / "flood" / f"{x}_{y}.npz"
        if out.exists():
            continue
        got = {}
        for name, (service, layer, colours) in MAPS.items():
            got[name], got[name + "_cover"] = classes(picture(s, service, layer, x, y), colours)
        np.savez_compressed(out, **got)
        time.sleep(2)
        if i % 20 == 0:
            print(f"{i} of {len(squares)}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
