"""Does the route check find the sites that recorded floods really cut off, and does it find more than the site's own flood level? Adds "ways_out" to results/metrics.json.

    python scripts/evaluate_ways_out.py --raw <folder>

Run scripts/ways_out.py and scripts/recorded_floods.py first. The headline uses Flood Zone 3 only, because Flood Zone 2 contains recorded floods.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

import ways_out as w
from drier_sites.tool import level

ROOT = Path(__file__).resolve().parents[1]
AROUND = (100, 250, 500)  # metres of ground around the site, for the rival without roads
BLOCK = 20_000  # the range comes from drawing whole squares of 20 km again


def ground(d: pd.DataFrame, folder: Path, classes=(1,), name="zone") -> pd.DataFrame:
    """Share of the ground within some metres of the site's circle that is in the flood area. No roads in it: the plain rival."""
    radius = np.sqrt(d.hectares.fillna(d.hectares.median()).clip(0.05, 60).to_numpy() * 10_000 / np.pi)
    out = {}
    for m in AROUND:
        g = np.linspace(-1, 1, 25)
        gx, gy = [v[np.hypot(*np.meshgrid(g, g)) <= 1] for v in np.meshgrid(g, g)]
        x, y = d.e.to_numpy()[:, None] + gx * (radius + m)[:, None], d.n.to_numpy()[:, None] + gy * (radius + m)[:, None]
        c = w.flood_classes(x.ravel(), y.ravel(), folder)[0 if name == "zone" else 1].reshape(x.shape)
        out[m] = np.isin(c, classes).mean(1)
    return pd.DataFrame(out, index=d.index)


def score(flag, cut) -> dict:
    flag, cut = np.asarray(flag, bool), np.asarray(cut, bool)
    return {"flagged": int(flag.sum()), "found": int((flag & cut).sum()), "found_share": round(float(flag[cut].mean()), 3), "missed_share": round(float(1 - flag[cut].mean()), 3),
            "falsely_flagged": int((flag & ~cut).sum()), "falsely_flagged_share": round(float(flag[~cut].mean()), 3), "right_when_flagged": round(float(cut[flag].mean()), 3) if flag.any() else None}


def spread(d, a, b, cut, times=2000, seed=20261223):
    """95% range of (share found by a) minus (share found by b), drawing whole squares again."""
    block = (d.e // BLOCK).astype(int).to_numpy() * 1000 + (d.n // BLOCK).astype(int).to_numpy()
    _, g = np.unique(block, return_inverse=True)
    s = lambda v: np.bincount(g, v, g.max() + 1)  # noqa: E731
    fa, fb, c = s(np.asarray(a & cut, float)), s(np.asarray(b & cut, float)), s(np.asarray(cut, float))
    k = np.random.default_rng(seed).integers(0, len(c), (times, len(c)))
    x = (fa[k].sum(1) - fb[k].sum(1)) / c[k].sum(1)
    return [round(float(v), 3) for v in np.quantile(x, [0.025, 0.975])]


def test(d, way_m, own, share, cut, seen) -> dict:
    """All methods on the same sites. ``share``: ground around the site, cut so that it flags as many sites as the check."""
    d, check, own, cut = d[seen], (way_m > 0)[seen].to_numpy(), own[seen].to_numpy(), cut[seen].to_numpy()
    out = {"sites": len(d), "cut_off": int(cut.sum()), "check": score(check, cut), "own_level": score(own, cut), "either": score(check | own, cut)}
    out["check_minus_own_level_range"] = spread(d, check, own, cut)
    rivals = {}
    for m in AROUND:
        v = share[m][seen].to_numpy() + np.random.default_rng(0).random(len(d)) * 1e-9  # ties broken at random
        rivals[m] = v >= np.sort(v)[-check.sum()] if check.any() else np.zeros(len(d), bool)
        out[f"ground_{m}_m"] = score(rivals[m], cut)
    top = max(AROUND, key=lambda m: out[f"ground_{m}_m"]["found"])
    out["best_ground"] = top
    out["check_minus_ground_range"] = spread(d, check, rivals[top], cut)
    low = ~own
    out["own_level_not_high"] = {"sites": int(low.sum()), "cut_off": int(cut[low].sum()), "check": score(check[low], cut[low])}
    # the plain rival for the same question: as many flags among these sites, by the ground around them
    v = share[top][seen].to_numpy()[low] + np.random.default_rng(0).random(low.sum()) * 1e-9
    n = int(check[low].sum())
    out["own_level_not_high"]["ground"] = score(v >= np.sort(v)[-n], cut[low]) if n else None
    return out


def later(d, cut, cut_dry, seen, lv, sizes) -> dict:
    """Added after the test was first seen: harder rivals, the sites that the tool shows as low, short crossings, and other settings."""
    d, c, dry = d[seen], cut[seen].to_numpy(), cut_dry[seen].to_numpy()
    m, lv = d.zone3_m.to_numpy(float), lv[seen]
    out = {
        "any_zone_3_on_the_site": score(d.zone3 > 0, c), "level_high_from_any_source": score(lv == 2, c), "level_high_or_medium": score(lv >= 1, c),
        "crossings_counted_as_flooded": score((m > 0) | ((d.way_out == "bridge") & (d.crossing_m > 0)), c), "check_at_least_50_m": score(m >= 50, c),
        **{f"dry_network_of_{k}_km": score(v.flooded[seen] > 0, c) for k, v in sizes.items()},
    }
    low = lv == 0
    out["sites_shown_as_low"] = {"sites": int(low.sum()), "cut_off": int(c[low].sum()), "cut_off_while_the_site_was_dry": int(dry[low].sum()), "check": score(m[low] > 0, c[low])}
    out["by_metres"] = {k: {"flagged": int(q.sum()), "cut_off": int(c[q].sum()), "right": round(float(c[q].mean()), 3)} for k, q in (("no crossing", m == 0), ("up to 20 m", (m > 0) & (m <= 20)), ("21 to 100 m", (m > 20) & (m <= 100)), ("more than 100 m", m > 100))}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, required=True)
    raw = ap.parse_args().raw / "planning"
    d = pd.read_csv(ROOT / "data/sites.csv.gz", usecols=["entity", "council", "e", "n", "hectares", "zone3", "zone2", "surface_high", "surface_medium", "high", "medium"])
    d = d.merge(pd.read_csv(ROOT / "data/ways_out.csv.gz"), on="entity", validate="1:1")
    r = w.read_roads(raw)
    start, _ = w.starts(r, d)
    lv, res = level(d.high, d.medium), {}
    count = lambda q: d.way_out[q].value_counts().to_dict()  # noqa: E731
    river = level(d.zone3, d.zone2)
    res["register"] = {"sites": len(d), "by_answer": count(d.index), "by_answer_at_low_risk": count(lv == 0), "low_risk_sites": int((lv == 0).sum()),
                       "by_answer_at_low_river_and_sea_risk": count(river == 0), "low_river_and_sea_risk_sites": int((river == 0).sum()), "median_zone3_m": float(d.zone3_m[d.zone3_m > 0].median())}
    q = d[(lv == 0) & d.way_out.isin(["crosses zone 2", "crosses zone 3"])]
    place = q.groupby(["meets_lat", "meets_lon"]).size()
    res["low_risk_without_a_dry_way"] = {"sites": len(q), "places_first_met": len(place), "sites_that_share_a_place": int(place[place > 1].sum()), "most_at_one_place": int(place.max()),
                                         "up_to_20_m": int((q.zones_m <= 20).sum()), "up_to_50_m": int((q.zones_m <= 50).sum()), "water_at_the_site_itself": int((q.dry_road_km == 0).sum()), "island_of_3_km_or_more": int((q.dry_road_km >= 3).sum()), "median_island_km": round(float(q.dry_road_km.median()), 1)}
    print(res["low_risk_without_a_dry_way"], place.sort_values(ascending=False).head(8), flush=True)
    res["other_sizes_of_dry_network"], sizes = {}, {}
    for km in (3, 30):
        sizes[km] = w.best(w.Network(r, w.river_kinds(r, (1,)), km), start)
        a = w.answer(sizes[km], w.best(w.Network(r, w.river_kinds(r), km), start))
        res["other_sizes_of_dry_network"][f"{km} km"] = pd.Series(a).value_counts().to_dict() | {"answers_that_change": int((a != d.way_out.to_numpy()).sum())}
        print(km, res["other_sizes_of_dry_network"][f"{km} km"], flush=True)
    surface = w.best(w.Network(r, w.surface_kinds(r)), start).flooded
    t = pd.read_csv(raw / "cut_off.csv")
    res["test"] = json.loads((raw / "cut_off_about.json").read_text())
    folder = raw / "flood"
    for kind, m, own, classes, name in (("rivers", d.zone3_m, d.zone3 > 0.1, (1,), "zone"), ("surface", surface, d.surface_high + d.surface_medium > 0.1, (1, 2), "surface")):
        x = t[t.kind == kind]
        x = x.assign(cut=x.flooded_m > 0, soft=(x.flooded_m == 0) & (x.crossing_m > 0), cut_dry=(x.flooded_m > 0) & ~x.site_inside, far=x.flooded_m >= 50)
        g = x.groupby("entity")[["cut", "soft", "cut_dry", "far"]].any().reindex(d.entity).reset_index(drop=True)
        near = g.cut.notna().to_numpy()
        g = g.eq(True)
        seen = near & m.notna().to_numpy() & (g.cut | ~g.soft).to_numpy()
        share = ground(d[seen], folder, classes, name).reindex(d.index)
        out = {"sites_near": int(near.sum()), "left_out_no_route_answer": int((near & m.isna().to_numpy()).sum()), "left_out_only_at_a_crossing": int((near & m.notna().to_numpy() & (~g.cut & g.soft).to_numpy()).sum()),
               "all": test(d, m, own, share, g.cut, seen), "site_itself_outside_the_flood": test(d, m, own, share, g.cut_dry, seen & (g.cut_dry | ~g.cut).to_numpy()), "cut_by_50_m_or_more": test(d, m, own, share, g.far, seen)}
        if kind == "rivers":
            out["with_zone_2_marked_with_its_own_answers"] = test(d, d.zones_m, d.zone3 + d.zone2 > 0.1, ground(d[seen], folder, (1, 2)).reindex(d.index), g.cut, seen)
            out["added_after_the_first_look"] = later(d, g.cut, g.cut_dry, seen, lv, sizes)
            s = d[seen].assign(cut=g.cut[seen], london=d.council[seen].str.contains("London Borough|Royal Borough of (?:Kens|Green|King)|Westminster|City of London"))
            out["by_part"] = {k: {"cut_off": int(q.cut.sum()), "check": score(q.zone3_m > 0, q.cut), "own_level": score(q.zone3 > 0.1, q.cut)} for k, q in (("London", s[s.london]), ("rest of England", s[~s.london]))}
        res["test"][kind] = out
    # Zone 2 once more, on the recorded floods that did not go into it
    g = t[t.kind == "rivers, not in Flood Zone 2"]
    g = g.assign(cut=g.flooded_m > 0, soft=(g.flooded_m == 0) & (g.crossing_m > 0)).groupby("entity")[["cut", "soft"]].any().reindex(d.entity).reset_index(drop=True)
    seen = (g.cut.notna() & d.zones_m.notna() & (g.cut.eq(True) | ~g.soft.eq(True))).to_numpy()
    res["test"]["floods_not_in_zone_2"] = {
        "zone_3_only": test(d, d.zone3_m, d.zone3 > 0.1, ground(d[seen], folder).reindex(d.index), g.cut.eq(True), seen),
        "zones_2_and_3": test(d, d.zones_m, d.zone3 + d.zone2 > 0.1, ground(d[seen], folder, (1, 2)).reindex(d.index), g.cut.eq(True), seen)}
    f =ROOT / "results/metrics.json"
    f.write_text(json.dumps(json.loads(f.read_text()) | {"ways_out": res}, indent=1))
    print(json.dumps(res["test"]["rivers"]["added_after_the_first_look"], indent=1))


if __name__ == "__main__":
    main()
