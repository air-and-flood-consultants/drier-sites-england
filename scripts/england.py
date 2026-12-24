"""Make data/england.json, a small outline of England, so that the tool can say when a point is outside what it covers.

    python scripts/england.py --raw <folder>

Run scripts/fetch_ways_out.py --only borders first. The outline is drawn 300 m wide of the coast and the border and then made simpler, so a point within
a few hundred metres of the edge may count as England.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import shapely
from pyproj import Transformer
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
WIDER, SIMPLER = 300, 100  # metres


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, required=True)
    x = json.loads((ap.parse_args().raw / "planning/countries.json").read_text())["features"]
    area = shapely.union_all([shape(f["geometry"]) for f in x if f["properties"]["CTRY23NM"] == "England"]).buffer(WIDER).simplify(SIMPLER)
    to = Transformer.from_crs(27700, 4326, always_xy=True)
    rings = []
    for part in sorted(shapely.get_parts(area), key=lambda p: (-p.area, p.bounds)):
        for ring in (part.exterior, *part.interiors):
            lon, lat = to.transform(*ring.xy)
            rings.append([[round(b, 4), round(a, 4)] for a, b in zip(lon, lat)])
    f = ROOT / "data/england.json"
    f.write_text(json.dumps(rings, separators=(",", ":")) + "\n")
    print(len(rings), "rings,", sum(map(len, rings)), "points,", f"{f.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
