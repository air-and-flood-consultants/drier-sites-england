"""Make data/sites.csv.gz (every live register site with its flood shares) and the table the test uses.

    python scripts/build_data.py --raw <folder>
"""

from __future__ import annotations

import argparse
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import shapely
from pyproj import Transformer
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
SIDE, PIXEL = 20_000, 10
SHARES = ("zone3", "zone2", "surface_high", "surface_medium", "surface_low", "high", "medium")
PERMITTED = {"permissioned", "completed", "Planning Permission", "Other Commitment"}
DATES = ["start-date", "end-date", "entry-date", "planning-permission-date"]


def owner(v):
    v = str(v).lower()
    if "not-owned" in v or "private" in v:
        return "private"
    if "mixed" in v:
        return "mixed"
    return "public" if "public" in v else "not known"


ONS = "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/{}/FeatureServer/0/query"
AREAS = ("Local_Planning_Authorities_April_2019_UK_BUC_2022", "Local_Planning_Authorities_April_2022_UK_BUC_2022")  # before and after most councils merged

# councils formed in 2023, after those outlines: the districts they replaced
MERGED = {
    "Cumberland Council": (19, 21, 22), "Westmorland and Furness Council": (20, 23, 24),
    "North Yorkshire Council": (57, 58, 59, 60, 61, 62, 63), "Somerset Council": (314, 315, 316, 317),
}


def areas(raw: Path) -> dict:
    """Outline of every planning authority in England, old and new, by its code (E60...). Downloaded once."""
    f = raw / "planning_authorities.json"
    if not f.exists():
        got = {}
        for name in AREAS:
            r = requests.get(ONS.format(name), params={"where": "1=1", "outFields": "*", "outSR": 27700, "f": "geojson"}, timeout=120)
            r.raise_for_status()
            for x in r.json()["features"]:
                code = next(v for k, v in x["properties"].items() if k.upper().startswith("LPA") and k.upper().endswith("CD"))
                if code.startswith("E"):
                    got.setdefault(code, []).append(x["geometry"])
        f.write_text(json.dumps(got))
    return {k: shapely.union_all([shape(g).buffer(1000) for g in v]) for k, v in json.loads(f.read_text()).items()}


def misplaced(d: pd.DataFrame, raw: Path) -> pd.Series:
    """Entries more than a kilometre outside the council that filed them: another council's site, or a wrong position."""
    a = areas(raw)
    for name, old in MERGED.items():
        a[name] = shapely.union_all([a[f"E60{k:06d}"] for k in old])
    bad = pd.Series(False, index=d.index)
    for code, rows in d.groupby(np.where(d.council.isin(MERGED), d.council, d.area_code)).groups.items():
        if code in a:
            bad[rows] = ~shapely.contains_xy(a[code], d.e[rows].to_numpy(), d.n[rows].to_numpy())
    return bad


def read(raw: Path) -> pd.DataFrame:
    d = pd.read_csv(raw / "brownfield-land.csv", low_memory=False)
    for c in DATES:
        d[c] = pd.to_datetime(d[c], errors="coerce")
    org = pd.read_csv(raw / "organisation.csv", low_memory=False).drop_duplicates("entity").set_index("entity")
    d["council"] = d["organisation-entity"].map(org["name"])
    d["area_code"] = d["organisation-entity"].map(org["local-planning-authority"])
    ll = d.point.str.extract(r"POINT\s*\(([-\d.]+) ([-\d.]+)\)").astype(float)
    d["lon"], d["lat"] = ll[0], ll[1]
    e, n = Transformer.from_crs(4326, 27700, always_xy=True).transform(d.lon.fillna(0).to_numpy(), d.lat.fillna(0).to_numpy())
    d["e"], d["n"] = e, n
    d = d[(d.e > 80_000) & (d.e < 660_000) & (d.n > 0) & (d.n < 660_000) & d.lon.notna()].copy()
    out, live_ = misplaced(d, raw), d["end-date"].isna()
    print(f"{out.sum()} of {len(d)} entries left out: outside the council that filed them;", d.council[out].value_counts().head(5).to_dict(), "; no outline for", sorted(set(d.council[~d.area_code.isin(areas(raw)) & ~d.council.isin(MERGED)])))
    d = d[~out].copy()
    d.attrs["left_out"] = int((out & live_).sum())
    # some councils give hectares in square metres; nothing on a register is larger than 400 ha
    big = d.hectares > 400
    d.loc[big, "hectares"] = np.where(d.hectares[big] / 10_000 < 400, d.hectares[big] / 10_000, np.nan)
    d.loc[d.hectares <= 0.001, "hectares"] = np.nan
    d["homes"] = d[["maximum-net-dwellings", "minimum-net-dwellings"]].max(axis=1)
    d["owner"] = d["ownership-status"].map(owner)
    d["permitted"] = d["planning-permission-status"].isin(PERMITTED)
    d["address"] = d["site-address"].fillna("").str.replace(r"\s+", " ", regex=True).str.strip().str[:160]
    return d


def shares(d: pd.DataFrame, raw: Path) -> pd.DataFrame:
    """Share of a circle as large as the site, around the point on the register, in each class. Mean over 10 m pixels.

    The maps are saved in squares of 20 km. A circle that crosses an edge is put together from up to four of them.
    """
    n_ = SIDE // PIXEL

    @lru_cache(maxsize=8)
    def square(x, y):
        f = raw / "flood" / f"{x * SIDE}_{y * SIDE}.npz"
        if not f.exists():
            return None
        z = np.load(f)
        return np.stack([z["zones"], z["zones_cover"], z["surface"], z["surface_cover"]])[:, ::-1]  # row 0 is now the south

    out = np.full((len(d), len(SHARES)), np.nan, np.float32)
    k = np.sqrt(d.hectares.fillna(d.hectares.median()).clip(0.05, 60).to_numpy() * 10_000 / np.pi) / PIXEL
    col, row = d.e.to_numpy() / PIXEL, d.n.to_numpy() / PIXEL
    whole = np.maximum(np.ceil(k).astype(int), 1)
    for i in np.lexsort((row // n_, col // n_)):
        if square(int(col[i] // n_), int(row[i] // n_)) is None:
            continue
        c0, r0, size = int(col[i]) - whole[i], int(row[i]) - whole[i], 2 * whole[i] + 1
        part = np.zeros((4, size, size), np.uint8)
        for x in range(c0 // n_, (c0 + size - 1) // n_ + 1):
            for y in range(r0 // n_, (r0 + size - 1) // n_ + 1):
                s = square(x, y)
                if s is None:
                    continue
                a0, a1, b0, b1 = max(c0, x * n_), min(c0 + size, (x + 1) * n_), max(r0, y * n_), min(r0 + size, (y + 1) * n_)
                part[:, b0 - r0 : b1 - r0, a0 - c0 : a1 - c0] = s[:, b0 - y * n_ : b1 - y * n_, a0 - x * n_ : a1 - x * n_]
        yy, xx = np.mgrid[r0 : r0 + size, c0 : c0 + size]
        inside = (xx + 0.5 - col[i]) ** 2 + (yy + 0.5 - row[i]) ** 2 <= max(k[i], 0.71) ** 2
        if not inside.any():
            continue
        m = inside.sum() * 255.0
        a, ac, b, bc = part[:, inside]
        # one scale for all sources, by yearly chance: 1 in 100 or more, then 1 in 1,000 to 1 in 100
        hi = np.maximum(np.where(a == 1, ac, 0), np.where((b == 1) | (b == 2), bc, 0)).astype(float)
        any_ = np.maximum(ac, bc).astype(float)
        out[i] = [ac[a == 1].sum() / m, ac[a == 2].sum() / m, bc[b == 1].sum() / m, bc[b == 2].sum() / m, bc[b == 3].sum() / m, hi.sum() / m, (any_ - hi).sum() / m]
    return pd.DataFrame(out.round(3), columns=SHARES, index=d.index)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, required=True)
    raw = ap.parse_args().raw / "planning"
    d = read(raw)
    left_out = d.attrs["left_out"]
    d = pd.concat([d, shares(d, raw)], axis=1)
    d = d[d.zone3.notna()]
    keep = ["entity", "reference", "council", "address", "e", "n", "lat", "lon", "hectares", "homes", "owner", "permitted", *SHARES]
    d["first_listed"], d["permission_date"], d["updated"] = d["start-date"], d["planning-permission-date"], d["entry-date"]
    all_ = d[keep + ["first_listed", "permission_date", "updated", "end-date"]].copy()
    all_.to_pickle(raw / "register_all.pkl")
    all_["e"], all_["n"] = all_.e.round().astype(int), all_.n.round().astype(int)
    live = all_[all_["end-date"].isna()].sort_values(["updated", "entity"]).drop_duplicates(["e", "n", "address"], keep="last").drop(columns="end-date").sort_values(["council", "reference", "entity"])
    live["lat"], live["lon"], live["hectares"] = live.lat.round(5), live.lon.round(5), live.hectares.round(3)
    live["permitted"] = live.permitted.astype(int)
    for c in ("first_listed", "permission_date", "updated"):
        live[c] = live[c].dt.strftime("%Y-%m-%d")
    live.to_csv(ROOT / "data/sites.csv.gz", index=False)
    about = json.loads((ROOT / "data/about.json").read_text())
    (ROOT / "data/about.json").write_text(json.dumps(about | {"left_out": left_out}) + "\n")
    print(len(all_), "register entries,", len(live), "live sites of", live.council.nunique(), "councils;", f"{(ROOT / 'data/sites.csv.gz').stat().st_size / 1e6:.1f} MB")
    print(live[list(SHARES)].gt(0.1).mean().round(3).to_string())


if __name__ == "__main__":
    main()
