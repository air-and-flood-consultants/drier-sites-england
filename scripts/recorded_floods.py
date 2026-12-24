"""Which sites were cut off by a flood that really happened? Reads the recorded flood outlines and writes <folder>/planning/cut_off.csv.

    python scripts/recorded_floods.py --raw <folder>

One flood at a time, on the same roads and from the same starting points as scripts/ways_out.py. It never reads the planning flood maps' classes.
"""

from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from shapely.geometry import shape

import ways_out as w

DAYS = 3  # outlines that start within so many days of the first belong to one flood
NEAR = 1000  # a site this close to an outline is scored
AROUND = 6000  # metres of road network taken around the sites of one flood
CELL = 1000
RIVERS = ("main river", "ordinary watercourse", "ephemeral watercourse", "sea")


def kind(d: pd.DataFrame) -> np.ndarray:
    """Rivers and the sea, surface water, or not known. Groundwater counts as not known: neither map covers it."""
    source, cause = d.flood_src.fillna(""), d.flood_caus.fillna("")
    return np.select(
        [cause.str.contains("groundwater"), source.isin(["drainage", "sewer"]) | cause.str.contains("surface water"), source.isin(RIVERS) | cause.str.contains("channel capacity|defence")],
        ["not known", "surface", "rivers"], "not known")


def outlines(raw: Path) -> gpd.GeoDataFrame:
    f = raw / "recorded.parquet"
    if f.exists():
        return gpd.read_parquet(f)
    rows, shapes = [], []
    for page in sorted((raw / "recorded_floods").glob("*.json.gz")):
        for x in json.loads(gzip.decompress(page.read_bytes()))["features"]:
            if x["geometry"]:
                rows.append(x["properties"])
                shapes.append(shape(x["geometry"]))
    d = gpd.GeoDataFrame(rows, geometry=shapes, crs=4326).to_crs(27700)
    d["geometry"] = shapely.make_valid(d.geometry.values)
    d.to_parquet(f)
    return d


def floods(d: pd.DataFrame) -> np.ndarray:
    """A number for each flood: outlines of one kind that start within DAYS of the first of them.

    1 January mostly stands for "some time in that year". Those outlines are kept apart, by the record they were filed under, or one by one.
    """
    day = (pd.to_datetime(d.start_date, utc=True) - pd.Timestamp("1700-01-01", tz="UTC")).dt.days.to_numpy()
    year_only = d.start_date.str[5:10].eq("01-01").to_numpy()
    out = np.full(len(d), -1)
    label = d.kind + d.start_date + d.rec_grp_id.astype(str).where(d.rec_grp_id.notna(), "one " + d.rec_out_id.astype(str))
    out[year_only] = pd.factorize(label[year_only])[0]
    number = out.max()
    for k in np.unique(d.kind):
        i = np.flatnonzero((d.kind == k) & ~year_only)
        first = None
        for j in i[np.argsort(day[i], kind="stable")]:
            if first is None or day[j] - first > DAYS:
                first, number = day[j], number + 1
            out[j] = number
    return out


class Cells:
    """Finds the points in a box quickly."""

    def __init__(self, x, y):
        self.key = (x // CELL).astype(np.int64) * 1000 + (y // CELL).astype(np.int64)
        self.order = np.argsort(self.key, kind="stable").astype(np.int32)
        self.key = self.key[self.order]

    def take(self, keys):
        a, b = np.searchsorted(self.key, keys), np.searchsorted(self.key, keys, side="right")
        return np.concatenate([self.order[i:j] for i, j in zip(a, b) if j > i] or [np.empty(0, np.int32)])

    def box(self, x0, y0, x1, y1):
        xs, ys = np.arange(x0 // CELL, x1 // CELL + 1, dtype=np.int64), np.arange(y0 // CELL, y1 // CELL + 1, dtype=np.int64)
        return self.take((xs[:, None] * 1000 + ys).ravel())


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--only", nargs="+", help="letters of 100 km squares, for a trial; nothing is written")
    a = ap.parse_args()
    raw = a.raw / "planning"
    o = outlines(raw)
    o["kind"] = kind(o)
    print(len(o), "outlines;", o.kind.value_counts().to_dict(), "; no date:", int(o.start_date.isna().sum()), flush=True)
    undated = int(o.start_date.isna().sum())
    about = {"outlines": len(o), "undated": undated, "by_kind": o.kind.value_counts().to_dict(), "in_flood_zone_2": int((o.fm_status == "considered and accepted").sum())}
    o = o[o.start_date.notna() & (o.kind != "not known")]
    # Flood Zone 2 holds the outlines accepted for the flood map. The others make a second test that Zone 2 has not seen.
    apart = o[(o.kind == "rivers") & (o.fm_status != "considered and accepted")].assign(kind="rivers, not in Flood Zone 2")
    o = gpd.GeoDataFrame(pd.concat([o, apart]), geometry="geometry", crs=o.crs).reset_index(drop=True)
    o["flood"] = floods(o)
    d = pd.read_csv(w.ROOT / "data/sites.csv.gz", usecols=["entity", "e", "n", "hectares"])
    r = w.read_roads(raw, a.only)
    start, _ = w.starts(r, d)
    home = len(r["a"])  # links from this number on are in Wales or Scotland, where floods are not in these records
    r = w.with_abroad(r, raw)
    size = np.bincount(r["link"], minlength=len(r["a"]))
    first = np.cumsum(size) - size
    links, steps = Cells(r["x"][first], r["y"][first]), Cells(r["x"], r["y"])
    points = shapely.points(d.e, d.n)
    i, j = shapely.STRtree(points).query(o.geometry.values, predicate="dwithin", distance=NEAR)
    near = pd.DataFrame({"flood": o.flood.to_numpy()[i], "site": j}).drop_duplicates()
    inside_i, inside_j = shapely.STRtree(points).query(o.geometry.values, predicate="contains")
    inside = set(zip(o.flood.to_numpy()[inside_i], inside_j))
    print(near.flood.nunique(), "floods near", near.site.nunique(), "sites;", len(near), "pairs", flush=True)
    rows, by = [], dict(list(o.groupby("flood")))
    for c, (f, g) in enumerate(near.groupby("flood")):
        site = np.array([s for s in g.site if len(start[s])])
        if not len(site):
            continue
        k = np.unique(np.concatenate([((d.e.to_numpy()[site] + a) // CELL).astype(np.int64) * 1000 + ((d.n.to_numpy()[site] + b) // CELL).astype(np.int64)
                                      for a in range(-AROUND, AROUND + 1, CELL) for b in range(-AROUND, AROUND + 1, CELL)]))
        ln = np.sort(links.take(k))
        ln = np.unique(np.concatenate([ln, r["link"][np.concatenate([start[s] for s in site]).astype(int)]]))

        def solve(ln):
            st = np.repeat(first[ln], size[ln]) + np.arange(size[ln].sum()) - np.repeat(np.cumsum(size[ln]) - size[ln], size[ln])
            wet = np.zeros(len(st), bool)
            for shp in by[f].geometry.values:
                p = steps.box(*shp.bounds)
                p = p[r["link"][p] < home]
                if len(p):
                    shapely.prepare(shp)
                    p = np.sort(p[shapely.contains_xy(shp, r["x"][p], r["y"][p])])
                    at = np.searchsorted(st, p)
                    ok = at < len(st)
                    wet[at[ok][st[at[ok]] == p[ok]]] = True
            q = w.part(r, st)
            return w.best(w.Network(q, np.where(wet, np.where(q["crossing"], w.UNKNOWN, w.WET), w.DRY).astype(np.uint8)), [np.searchsorted(st, start[s]) for s in site])

        b = solve(ln[ln < home])
        # a way out over the border: nobody can say from these records if the site was cut off
        over = solve(ln) if ln[-1] >= home else b
        border = (b.flooded > 0) & (over.flooded == 0)
        first_day = str(by[f].start_date.min())[:10]
        rows.append(pd.DataFrame({"entity": d.entity.to_numpy()[site], "flood": f, "kind": by[f].kind.iloc[0], "start": first_day, "flooded_m": b.flooded.round(), "crossing_m": b.unknown.round(), "border": border.to_numpy(), "site_inside": [(f, s) in inside for s in site]}))
        if c % 400 == 0:
            print(f"  {c} floods done", flush=True)
    out = pd.concat(rows)
    if not a.only:
        out.to_csv(raw / "cut_off.csv", index=False)
        (raw / "cut_off_about.json").write_text(json.dumps(about))
    print(out.groupby("kind").agg(pairs=("entity", "size"), sites=("entity", "nunique"), cut=("flooded_m", lambda v: (v > 0).sum()), none=("flooded_m", lambda v: v.isna().sum()), border=("border", "sum")).to_string())


if __name__ == "__main__":
    main()
