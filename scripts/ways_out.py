"""Is there a mapped dry walking route out of each site? Writes data/ways_out.csv.gz.

    python scripts/ways_out.py --raw <folder> [--cut TQ TL ...]

Every road is cut into steps of about 10 m and each step takes the class of the flood map under it. The large connected pieces of dry road are "out".
For each site the program finds the way out with the fewest metres of flooded road, and says how many there are and where they begin.
"""

from __future__ import annotations

import argparse
import copy
import json
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree
from shapely.geometry import shape

from fetch_ways_out import squares

ROOT = Path(__file__).resolve().parents[1]
SIDE, PIXEL, STEP = 20_000, 10, 10
OUT_KM = 10  # connected dry road, in total, that counts as out
PATCH_KM = 100  # a dry way that only leads to a smaller network than this is told apart: "dry patch"
CROSSING = {"tidalRiver": 100}  # metres either side of a river crossing that are "not known"; 30 for all others
NOT_ENGLAND = ("NA", "NB", "NC", "ND", "NF", "NG", "NH", "NJ", "NK", "NL", "NM", "NN", "NO", "NR", "NS", "NW", "SH", "SM", "SN", "SR")
NEAR_ROAD = 100  # a site further than this from every road gets no answer
DRY, UNKNOWN, WET, NO_MAP = 0, 1, 2, 9
COST = np.array([1e-6, 1e-3, 1.0])  # a metre of each: flooded road counts first, then river crossings, then distance
FIELDS = ("x", "y", "zone", "surface", "crossing", "link")


def flood_classes(x, y, folder: Path):
    """Class of the flood maps under each point: zones 0, 1 (zone 3), 2 (zone 2); surface water 0, 1, 2, 3; NO_MAP where there is no square."""
    zone, surface = np.full(len(x), NO_MAP, np.uint8), np.full(len(x), NO_MAP, np.uint8)
    square = (x // SIDE).astype(int) * 1000 + (y // SIDE).astype(int)
    order = np.argsort(square, kind="stable")
    keys, first = np.unique(square[order], return_index=True)
    for k, i in zip(keys, np.split(order, first[1:])):
        f = folder / f"{k // 1000 * SIDE}_{k % 1000 * SIDE}.npz"
        if not f.exists():
            continue
        z = np.load(f)
        col, row = (x[i] % SIDE // PIXEL).astype(int), SIDE // PIXEL - 1 - (y[i] % SIDE // PIXEL).astype(int)
        for out, name in ((zone, "zones"), (surface, "surface")):
            out[i] = np.where(z[name + "_cover"][row, col] >= 128, z[name][row, col], 0)
    return zone, surface


def abroad(raw: Path):
    """Wales and Scotland. The flood maps stop at the border, so a road there must not read as dry."""
    x = json.loads((raw / "countries.json").read_text())["features"]
    return shapely.union_all([shape(f["geometry"]) for f in x if f["properties"]["CTRY23NM"] in ("Wales", "Scotland")])


def tiles(raw: Path) -> list[str]:
    """Letters of the 100 km squares of OS Open Roads that reach England."""
    return [k for k in sorted(Path(n).stem[:2] for n in zipfile.ZipFile(raw / "open_roads.zip").namelist() if n.endswith("RoadLink.shp")) if k[0] in "NOST" and k not in NOT_ENGLAND]


def cut_roads(raw: Path, tile: str) -> dict:
    """The roads on foot in one 100 km square, as steps, without the flood classes. Kept in a file of its own, because this is the slow part."""
    f = raw / "road_steps" / f"{tile}.npz"
    if f.exists():
        z = np.load(f)
        return {k: z[k] for k in z.files}
    want, far = set(squares()), abroad(raw)
    shapely.prepare(far)
    d = gpd.read_file(f"/vsizip/{raw / 'open_roads.zip'}/data/{tile}_RoadLink.shp", columns=["identifier", "class", "roadNumber", "name1", "formOfWay", "startNode", "endNode", "structure"])
    d = d[(d["class"] != "Motorway") & (d["formOfWay"] != "Guided Busway")]
    mid = shapely.line_interpolate_point(d.geometry.values, 0.5, normalized=True)
    mx, my = shapely.get_x(mid), shapely.get_y(mid)
    d = d[np.array([(int(a // SIDE * SIDE), int(b // SIDE * SIDE)) in want for a, b in zip(mx, my)], bool) & ~shapely.contains_xy(far, mx, my)]
    g = shapely.force_2d(d.geometry.values)
    length = shapely.length(g)
    n = np.maximum(np.round(length / STEP).astype(int), 1)
    link = np.repeat(np.arange(len(d)), n)
    k = np.arange(len(link)) - np.repeat(np.cumsum(n) - n, n)
    p = shapely.line_interpolate_point(g[link], (k + 0.5) / n[link], normalized=True)
    x, y = shapely.get_x(p), shapely.get_y(p)
    crossing = (d["structure"] == "Road In Tunnel").to_numpy()[link]
    if len(d):
        rivers = gpd.read_file(f"/vsizip/{raw / 'open_rivers.zip'}/data/WatercourseLink.shp", columns=["form"], bbox=tuple(shapely.total_bounds(g)))
        i, j = shapely.STRtree(rivers.geometry.values).query(g, predicate="intersects")
        parts, whose = shapely.get_parts(shapely.intersection(g[i], rivers.geometry.values[j]), return_index=True)
        c = shapely.centroid(parts)
        reach = rivers.form.map(CROSSING).fillna(30).to_numpy()[j][whose]
        for far_ in np.unique(reach):
            near = cKDTree(np.c_[shapely.get_x(c), shapely.get_y(c)][reach == far_])
            crossing |= np.isfinite(near.query(np.c_[x, y], distance_upper_bound=far_)[0])
    node = [pd.util.hash_array(d[c_].to_numpy(object)) >> np.uint64(1) for c_ in ("startNode", "endNode")]
    label = d["name1"].fillna(d["roadNumber"]).fillna("").astype(str).to_numpy()
    r = dict(x=x.astype("f4"), y=y.astype("f4"), crossing=crossing, link=link.astype("i4"), a=node[0], b=node[1], step=(length / n).astype("f4"), label=label.astype("U40"), name=pd.util.hash_array(d.identifier.to_numpy(object)))
    f.parent.mkdir(exist_ok=True)
    np.savez_compressed(f, **r)
    print(f"  {tile}: {len(d):,} links, {len(x):,} steps, {crossing.sum():,} of them at a river crossing", flush=True)
    return r


def read_roads(raw: Path, only=None) -> dict:
    """All roads on foot, as steps with their flood classes. ``only``: letters of 100 km squares, for a trial."""
    f = raw / "road_steps.npz"
    if f.exists() and not only:
        z = np.load(f)
        return {k: z[k] for k in z.files}
    steps, links, seen, base = [], [], np.empty(0, np.uint64), 0
    for tile in only or tiles(raw):
        r = cut_roads(raw, tile)
        # a road on the edge of two squares is in both files: it is kept once
        keep = ~np.isin(r["name"], seen)
        seen = np.concatenate([seen, r["name"][keep]])
        s = keep[r["link"]]
        steps.append({k: r[k][s] for k in ("x", "y", "crossing")} | {"link": (np.cumsum(keep) - 1)[r["link"][s]].astype("i4") + base})
        links.append({k: r[k][keep] for k in ("a", "b", "step", "label")})
        base += int(keep.sum())
    r = {k: np.concatenate([s[k] for s in steps]) for k in ("x", "y", "crossing", "link")} | {k: np.concatenate([s[k] for s in links]) for k in ("a", "b", "step", "label")}
    r["zone"], r["surface"] = flood_classes(r["x"], r["y"], raw / "flood")
    if not only:
        missing = [k for k in squares() if not (raw / "flood" / f"{k[0]}_{k[1]}.npz").exists()]
        if missing:
            raise SystemExit(f"{len(missing)} squares of flood map are missing. Run scripts/fetch_ways_out.py --only maps.")
        np.savez(f, **r)
    return r


def roads_abroad(raw: Path) -> dict:
    """The roads on foot in Wales and Scotland, in the 100 km squares that also reach England, each as one step. No flood map of them is held."""
    f = raw / "roads_abroad.npz"
    if not f.exists():
        far, found = abroad(raw), []
        shapely.prepare(far)
        for tile in tiles(raw):
            i, j = "ABCDEFGHJKLMNOPQRSTUVWXYZ".index(tile[1]), "STNO".index(tile[0])
            x0, y0 = j % 2 * 500_000 + i % 5 * 100_000, (j > 1) * 500_000 + (4 - i // 5) * 100_000
            if not far.intersects(shapely.box(x0, y0, x0 + 100_000, y0 + 100_000)):
                continue
            d = gpd.read_file(f"/vsizip/{raw / 'open_roads.zip'}/data/{tile}_RoadLink.shp", columns=["identifier", "class", "formOfWay", "startNode", "endNode"])
            d = d[(d["class"] != "Motorway") & (d["formOfWay"] != "Guided Busway")]
            mid = shapely.line_interpolate_point(shapely.force_2d(d.geometry.values), 0.5, normalized=True)
            d = pd.DataFrame(d.drop(columns="geometry")).assign(x=shapely.get_x(mid), y=shapely.get_y(mid), metres=shapely.length(d.geometry.values))
            found.append(d[shapely.contains_xy(far, d.x, d.y)])
            print(f"  {tile}: {len(found[-1]):,} links in Wales or Scotland", flush=True)
        d = pd.concat(found).drop_duplicates("identifier")
        a, b = [pd.util.hash_array(d[c].to_numpy(object)) >> np.uint64(1) for c in ("startNode", "endNode")]
        np.savez_compressed(f, x=d.x.to_numpy("f4"), y=d.y.to_numpy("f4"), a=a, b=b, step=d.metres.to_numpy("f4"))
    z = np.load(f)
    return {k: z[k] for k in z.files}


def with_abroad(r: dict, raw: Path) -> dict:
    """The same steps with the roads in Wales and Scotland after them, counted as dry: the kindest case. An answer that this makes better is not known."""
    o = roads_abroad(raw)
    n = len(o["x"])
    zero = np.zeros(n, np.uint8)
    more = o | {"link": np.arange(n, dtype="i4") + len(r["a"]), "crossing": zero.astype(bool), "zone": zero, "surface": zero}
    return r | {k: np.concatenate([r[k], more[k]]) for k in (*FIELDS, "a", "b", "step")}  # no labels: a way never meets water there


def part(r: dict, keep) -> dict:
    """Only some of the steps. The links keep their numbers."""
    return r | {k: r[k][keep] for k in FIELDS}


class Network:
    """Roads with a class for each step (DRY, UNKNOWN, WET, NO_MAP), and from every point the best way out."""

    def __init__(self, r: dict, kind, out_km: float = OUT_KM):
        self.kind, link = kind, r["link"]
        new_link = np.r_[True, link[1:] != link[:-1]]
        self.first = np.flatnonzero(new_link | np.r_[True, kind[1:] != kind[:-1]])
        self.last = np.r_[self.first[1:], len(link)] - 1
        self.piece = np.repeat(np.arange(len(self.first)), self.last - self.first + 1)
        self.step = r["step"][link[self.first]].astype(float)
        self.k = kind[self.first]
        self.length = (self.last - self.first + 1) * self.step
        inner = np.uint64(1) << np.uint64(63)  # points between two pieces of one link; real junctions are below this
        whole = np.r_[new_link, True]
        a = np.where(whole[self.first], r["a"][link[self.first]], inner + self.first.astype(np.uint64))
        b = np.where(whole[self.last + 1], r["b"][link[self.last]], inner + (self.last + 1).astype(np.uint64))
        _, ab = np.unique(np.r_[a, b], return_inverse=True)
        m = len(a)
        a, b = ab[:m], ab[m:]
        n = ab.max() + 1
        dry = self.k == DRY
        _, comp = connected_components(coo_matrix((np.ones(dry.sum(), np.int8), (a[dry], b[dry])), (n, n)), directed=False)
        total = np.bincount(comp[a[dry]], self.length[dry], comp.max() + 1)
        self.around = np.where(dry, total[comp[a]], 0)  # metres of dry road that hang together with each dry piece
        self.joints, self.size = (a, b, dry), np.zeros(n)  # size: metres of dry road that hang together with each point
        self.size[a[dry]] = self.size[b[dry]] = 1
        self.size *= total[comp]
        self._ways(out_km)

    def at(self, out_km: float) -> Network:
        """The same roads with another size of dry network that counts as out."""
        other = copy.copy(self)
        other._ways(out_km)
        return other

    def _ways(self, out_km: float):
        a, b, dry = self.joints
        big = self.size >= max(out_km * 1000, 1e-9)
        # every junction on the main dry network becomes one point, number 0
        number = np.where(big, 0, np.cumsum(~big))
        self.a, self.b, self.main = number[a], number[b], dry & big[a]
        use = (self.k != NO_MAP) & (self.a != self.b)
        e = np.flatnonzero(use)
        lo, hi = np.minimum(self.a[e], self.b[e]).astype(np.int64), np.maximum(self.a[e], self.b[e]).astype(np.int64)
        w = self.length[e] * COST[np.minimum(self.k[e], 2)]
        self.n = int(number.max()) + 1
        code = lo * self.n + hi
        o = np.lexsort((w, code))
        o = o[np.r_[True, code[o][1:] != code[o][:-1]]] if len(o) else o  # of two roads between the same points, the better one
        self.code, self.edge = code[o], e[o]
        graph = coo_matrix((w[o], (lo[o], hi[o])), (self.n, self.n)).tocsr()
        self.cost, self.before = dijkstra(graph, directed=False, indices=0, return_predecessors=True)

    def leave(self, i):
        """Cost of the best way out from the middle of steps i, and which end of the piece it takes (0 the start, 1 the end)."""
        p = self.piece[i]
        rate = np.where(self.k[p] == NO_MAP, np.inf, COST[np.minimum(self.k[p], 2)]) * self.step[p]
        left = self.cost[self.a[p]] + rate * (i - self.first[p] + 0.5)
        right = self.cost[self.b[p]] + rate * (self.last[p] - i + 0.5)
        return np.where(self.main[p], 0, np.minimum(left, right)), (right < left).astype(int)

    def walk(self, i: int, end: int) -> tuple[np.ndarray, int]:
        """Metres of dry, unknown and flooded road on the best way out from step i, and the step where it first meets either of the last two, or -1."""
        metres, meet = np.zeros(3), -1
        p = self.piece[i]
        if self.main[p]:
            return metres, -1
        metres[self.k[p]] += self.step[p] * ((self.last[p] - i if end else i - self.first[p]) + 0.5)
        if self.k[p] != DRY:
            meet = i
        at = self.b[p] if end else self.a[p]
        while at != 0:
            at, to = int(at), int(self.before[at])
            if to < 0:
                return np.full(3, np.nan), -1
            q = self.edge[np.searchsorted(self.code, min(at, to) * self.n + max(at, to))]
            metres[self.k[q]] += self.length[q]
            if self.k[q] != DRY and meet < 0:
                meet = self.first[q] if self.a[q] == at else self.last[q]
            at = to
        return metres, int(meet)


def starts(r: dict, d: pd.DataFrame):
    """The steps of road that each site can start from: all that its circle touches, otherwise the nearest within NEAR_ROAD of the circle."""
    radius = np.sqrt(d.hectares.fillna(d.hectares.median()).clip(0.05, 60).to_numpy() * 10_000 / np.pi)
    cell = lambda e, n: (e // 1000).astype(np.int64) * 10_000 + (n // 1000).astype(np.int64)  # noqa: E731
    e, n = d.e.to_numpy(float), d.n.to_numpy(float)
    wanted = np.unique(np.concatenate([cell(e + a, n + b) for a in (-1000, 0, 1000) for b in (-1000, 0, 1000)]))
    near = np.flatnonzero(np.isin(cell(r["x"], r["y"]), wanted))
    tree = cKDTree(np.c_[r["x"][near], r["y"][near]])
    away, one = tree.query(np.c_[e, n])
    touch = tree.query_ball_point(np.c_[e, n], radius + STEP)
    out = [near[t] if len(t) else (near[[o]] if a <= rad + NEAR_ROAD else np.empty(0, int)) for t, a, o, rad in zip(touch, away, one, radius)]
    return out, np.maximum(away - radius, 0)


def nearest_only(r: dict, d: pd.DataFrame, start: list) -> list:
    """Of the steps each site can start from, only the one nearest to its point. Used to see how much the choice of start matters."""
    x, y = d.e.to_numpy(float), d.n.to_numpy(float)
    return [s if len(s) < 2 else s[[np.argmin(np.hypot(r["x"][s] - x[i], r["y"][s] - y[i]))]] for i, s in enumerate(start)]


def best(net: Network, start: list) -> pd.DataFrame:
    """For every site, from its best starting step: metres of each class on the way out, the step where the trouble begins, and the metres of dry road around the start."""
    rows = np.full((len(start), 5), np.nan)
    size = np.array([len(s) for s in start])
    if size.sum():
        i, site = np.concatenate(start).astype(int), np.repeat(np.arange(len(start)), size)
        cost, end = net.leave(i)
        o = np.lexsort((cost, site))
        o = o[np.r_[True, site[o][1:] != site[o][:-1]]]
        for s, j, c, e in zip(site[o], i[o], cost[o], end[o]):
            if np.isfinite(c):
                rows[s, :3], rows[s, 3] = net.walk(j, e)
                rows[s, 4] = net.around[net.piece[j]]
    return pd.DataFrame(rows, columns=["dry", "unknown", "flooded", "meets", "around"])


def river_kinds(r: dict, zones=(1, 2)):
    """Class of every step for flooding from rivers and the sea. ``zones``: 1 is Flood Zone 3 and 2 is Flood Zone 2."""
    wet = np.isin(r["zone"], zones)
    return np.where(r["zone"] == NO_MAP, NO_MAP, np.where(wet, np.where(r["crossing"], UNKNOWN, WET), DRY)).astype(np.uint8)


def surface_kinds(r: dict, classes=(1, 2)):
    wet = np.isin(r["surface"], classes)
    return np.where(r["surface"] == NO_MAP, NO_MAP, np.where(wet, np.where(r["crossing"], UNKNOWN, WET), DRY)).astype(np.uint8)


def answer(z3: pd.DataFrame, z23: pd.DataFrame, far: pd.DataFrame | None = None) -> np.ndarray:
    """One word for each site. See WAYS in src/drier_sites/tool.py. ``far``: the ways to a dry network of PATCH_KM, to tell the patches apart."""
    way = np.select(
        [z23.flooded.isna() | z3.flooded.isna(), z3.flooded > 0, z23.flooded > 0, z23.unknown > 0],
        ["no answer", "crosses zone 3", "crosses zone 2", "bridge"], "dry").astype(object)
    if far is not None:
        way[(way == "dry") & ~((far.flooded == 0) & (far.unknown == 0)).to_numpy()] = "dry patch"
    return way


def settle(home: np.ndarray, both: np.ndarray) -> np.ndarray:
    """``home``: the answers on roads in England alone. ``both``: with the roads in Wales and Scotland as if they were dry. More roads can only make an answer better, and where they do, it is not known."""
    return np.where(home == both, home, "border").astype(object)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--cut", nargs="*", help="only cut the roads of these 100 km squares into steps and stop, so that two runs can share the work")
    a = ap.parse_args()
    raw = a.raw / "planning"
    if a.cut is not None:
        for tile in a.cut or tiles(raw):
            cut_roads(raw, tile)
        return
    d = pd.read_csv(ROOT / "data/sites.csv.gz", usecols=["entity", "e", "n", "hectares"])
    r = read_roads(raw)
    print(f"{len(r['x']):,} steps of road", flush=True)
    start, gap = starts(r, d)  # always from a road in England
    print("starts found", flush=True)

    def solve(r):
        z3 = best(Network(r, river_kinds(r, (1,))), start)
        net = Network(r, river_kinds(r))
        z23, far = best(net, start), best(net.at(PATCH_KM), start)
        way = answer(z3, z23, far)
        return way, z3, z23, far, np.array([net.around[net.piece[s]].max() if w == "dry patch" else np.nan for s, w in zip(start, way)])

    home, _, in_england, _, around = solve(r)
    print("roads in England done", flush=True)
    r = with_abroad(r, raw)
    both, z3, z23, far, _ = solve(r)
    way = settle(home, both)
    known = way != "border"
    print("answers that Wales or Scotland would change:", pd.Series(home[~known] + " to " + both[~known]).value_counts().to_dict(), flush=True)
    fewer = known & (in_england.flooded - z23.flooded > 0.5).to_numpy()
    print("same answer, fewer metres over the border:", int(fewer.sum()), pd.Series(way[fewer]).value_counts().to_dict(), flush=True)
    # metres are those with the roads over the border counted as dry, so they are the least that any way has to cross
    for x in (z3, z23, far):
        x.loc[~known] = np.nan
    # place, crossings and dry road before the water are for both zones together: a road in Zone 2 is not dry
    out = pd.DataFrame({"entity": d.entity, "way_out": way, "zone3_m": z3.flooded, "zones_m": z23.flooded, "crossing_m": z23.unknown, "zone3_crossing_m": z3.unknown, "road_gap_m": gap})
    at = z23.meets.fillna(-1).astype(int).to_numpy()
    lon, lat = Transformer.from_crs(27700, 4326, always_xy=True).transform(r["x"][at].astype(float), r["y"][at].astype(float))
    ok = at >= 0
    out["meets_lat"], out["meets_lon"] = np.where(ok, np.round(lat, 5), np.nan), np.where(ok, np.round(lon, 5), np.nan)
    patch = way == "dry patch"
    # how much dry road in England there is before the water, or in the patch. Rounded down, so that a patch of 99.96 km does not read as 100
    out["dry_road_km"] = np.floor(np.where(ok, in_england.around, np.where(patch, around, np.nan)) / 100) / 10
    out["beyond_m"], out["beyond_crossing_m"] = far.flooded.where(patch), far.unknown.where(patch)
    out["meets_road"] = [r["label"][r["link"][i]] if i >= 0 else "" for i in at]
    for c in ("zone3_m", "zones_m", "crossing_m", "zone3_crossing_m", "road_gap_m", "beyond_m", "beyond_crossing_m"):
        out[c] = out[c].round().astype("Int64")
    out.to_csv(ROOT / "data/ways_out.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})  # the same file every time
    print(out.way_out.value_counts(normalize=True).round(3).to_string())
    print(out.describe().round(1).to_string())


if __name__ == "__main__":
    main()
