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
EXAMPLES = ("Runnymede Borough Council", "Somerset Council")
DRY, NO_WAY =["dry", "dry patch"], ["crosses zone 2", "crosses zone 3"]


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
        "crossings_counted_as_flooded": score((m > 0) | (d.zone3_crossing_m > 0), c), "check_at_least_50_m": score(m >= 50, c),
        **{f"dry_network_of_{k}_km": score(v.flooded[seen] > 0, c) for k, v in sizes.items()},
    }
    out["check_minus_any_zone_3_range"] = spread(d, m > 0, (d.zone3 > 0).to_numpy(), c)
    lost = c & (m == 0) & (d.zone3 > 0.1).to_numpy()
    out["missed_but_the_own_level_found"] = {"sites": int(lost.sum()), "site_itself_in_the_flood": int((lost & ~dry).sum()), "answered_dry": int((lost & d.way_out.isin(DRY).to_numpy()).sum())}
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
    q = d[(lv == 0) & d.way_out.isin(NO_WAY)]
    place = q.groupby(["meets_lat", "meets_lon"]).size()
    res["low_risk_without_a_dry_way"] = {"sites": len(q), "places_first_met": len(place), "sites_that_share_a_place": int(place[place > 1].sum()), "most_at_one_place": int(place.max()),
                                         "up_to_20_m": int((q.zones_m <= 20).sum()), "up_to_50_m": int((q.zones_m <= 50).sum()), "less_than_100_m_of_dry_road_first": int((q.dry_road_km == 0).sum()), "island_of_3_km_or_more": int((q.dry_road_km >= 3).sum()), "median_island_km": round(float(q.dry_road_km.median()), 1)}
    print(res["low_risk_without_a_dry_way"], place.sort_values(ascending=False).head(8), flush=True)
    patch, dry = d[d.way_out == "dry patch"], d[d.way_out.isin(DRY)]
    f = lambda p: {"sites": len(p), "further_only_through_a_flood_zone": int((p.beyond_m > 0).sum()), "further_depends_on_a_crossing": int(((p.beyond_m == 0) & (p.beyond_crossing_m > 0)).sum()), "up_to_30_km": int((p.dry_road_km < 30).sum())}  # noqa: E731
    res["dry_patches"] = f(patch) | {"at_low_risk": f(patch[lv[patch.index] == 0])}
    res["answered_dry_but_the_site_itself_in_a_zone"] = {"sites": len(dry), "more_than_a_tenth_in_zones_2_or_3": int((dry.zone3 + dry.zone2 > 0.1).sum()), **{f"zone_3_on_{k}": int(v.sum()) for k, v in (("more_than_half", dry.zone3 > 0.5), ("90_percent_or_more", dry.zone3 >= 0.9))}}
    print(res["dry_patches"], res["answered_dry_but_the_site_itself_in_a_zone"], flush=True)
    # other sizes of the dry network, and a start from the nearest road only
    # each on roads in England alone, then with the roads in Wales and Scotland as if they were dry: where the two differ, it is not known
    nearest, got = w.nearest_only(r, d, start), []
    for over in (False, True):
        r = w.with_abroad(r, raw) if over else r
        nets = [w.Network(r, w.river_kinds(r, z)) for z in ((1,), (1, 2))]
        got.append({km: [w.best(n.at(km) if km != w.OUT_KM else n, start) for n in nets] for km in (w.OUT_KM, 3, 30, 100)} | {"nearest": [w.best(n, nearest) for n in nets]})
        del nets
        got[-1]["surface"] = w.best(w.Network(r, w.surface_kinds(r)), start).flooded
        print("solved", "with the roads over the border" if over else "on roads in England", flush=True)
    settled = {k: w.settle(*[w.answer(*g[k]) for g in got]) for k in got[0] if k != "surface"}
    plain, sizes = settled[w.OUT_KM], {k: got[1][k][0] for k in (3, 30, 100)}
    in_words = d.way_out.replace("dry patch", "dry").to_numpy()
    if ((plain != in_words) & (in_words != "border")).any():
        raise SystemExit("data/ways_out.csv.gz is not from these roads and maps. Run scripts/ways_out.py again.")
    told = lambda a: pd.Series(a).value_counts().to_dict() | {"answers_that_change": int((a != plain).sum()), "low_risk_without_a_dry_way": int(np.isin(a[lv == 0], NO_WAY).sum()), "low_risk_not_known": int((a[lv == 0] == "bridge").sum()), "low_risk_not_known_at_the_border": int((a[lv == 0] == "border").sum())}  # noqa: E731
    res["other_sizes_of_dry_network"] = {f"{km} km": told(settled[km]) for km in (3, 30, 100)}
    # the same range for the two councils that are shown as examples
    res["example_councils"] = {k: {"low_risk_sites": int(q.sum()), "low_risk_without_a_dry_way": {f"{km} km": int(np.isin(settled[km][q], NO_WAY).sum()) for km in (3, w.OUT_KM, 30, 100)}}
                               for k, q in ((k, (lv == 0) & (d.council == k).to_numpy()) for k in EXAMPLES)}
    print(res["example_councils"], flush=True)
    res["start_from_the_nearest_road_only"] = told(settled["nearest"])
    print(res["other_sizes_of_dry_network"], "nearest", res["start_from_the_nearest_road_only"], flush=True)
    surface = got[1]["surface"].mask((got[0]["surface"] > 0) & (got[1]["surface"] == 0))
    t = pd.read_csv(raw / "cut_off.csv")
    res["test"] = json.loads((raw / "cut_off_about.json").read_text())
    folder = raw / "flood"
    for kind, m, own, classes, name in (("rivers", d.zone3_m, d.zone3 > 0.1, (1,), "zone"), ("surface", surface, d.surface_high + d.surface_medium > 0.1, (1, 2), "surface")):
        x = t[t.kind == kind]
        cut = (x.flooded_m > 0) & ~x.border  # with a way over the border nobody can say from these records
        x = x.assign(cut=cut, soft=x.border | ((x.flooded_m == 0) & (x.crossing_m > 0)), cut_dry=cut & ~x.site_inside, far=cut & (x.flooded_m >= 50))
        g = x.groupby("entity")[["cut", "soft", "cut_dry", "far", "border"]].any().reindex(d.entity).reset_index(drop=True)
        near = g.cut.notna().to_numpy()
        g = g.eq(True)
        seen = near & m.notna().to_numpy() & (g.cut | ~g.soft).to_numpy()
        share = ground(d[seen], folder, classes, name).reindex(d.index)
        only = near & m.notna().to_numpy() & (~g.cut & g.soft).to_numpy()
        out = {"sites_near": int(near.sum()), "left_out_no_route_answer": int((near & m.isna().to_numpy()).sum()), "of_which_not_known_at_the_border": int((near & m.isna().to_numpy() & (d.way_out == "border").to_numpy()).sum()),
               "left_out_only_at_a_crossing": int((only & ~g.border).sum()), "left_out_the_flood_leaves_a_way_over_the_border": int((only & g.border).sum()),
               "all": test(d, m, own, share, g.cut, seen), "site_itself_outside_the_flood": test(d, m, own, share, g.cut_dry, seen & (g.cut_dry | ~g.cut).to_numpy()), "cut_by_50_m_or_more": test(d, m, own, share, g.far, seen)}
        if kind == "rivers":
            out["with_zone_2_marked_with_its_own_answers"] = test(d, d.zones_m, d.zone3 + d.zone2 > 0.1, ground(d[seen], folder, (1, 2)).reindex(d.index), g.cut, seen)
            out["added_after_the_first_look"] = later(d, g.cut, g.cut_dry, seen, lv, sizes)
            s = d[seen].assign(cut=g.cut[seen], london=d.council[seen].str.contains("London Borough|Royal Borough of (?:Kens|Green|King)|Westminster|City of London"))
            out["by_part"] = {k: {"cut_off": int(q.cut.sum()), "check": score(q.zone3_m > 0, q.cut), "own_level": score(q.zone3 > 0.1, q.cut)} for k, q in (("London", s[s.london]), ("rest of England", s[~s.london]))}
            by = s.assign(check=s.cut & (s.zone3_m > 0), own=s.cut & (s.zone3 > 0.1)).groupby("council")[["cut", "check", "own"]].sum()
            by = by[by.cut >= 5]
            out["councils_with_5_or_more_cut_off"] = {"councils": len(by), "own_level_found_more": int((by.own > by.check).sum()), "check_found_more": int((by.check > by.own).sum()), "own_level_ahead": {k: [int(x) for x in v] for k, v in by[by.own > by.check].assign(gap=lambda b: b.own - b.check).sort_values(["gap"], ascending=False, kind="stable")[["cut", "check", "own"]].iterrows()}}
            print(out["councils_with_5_or_more_cut_off"], flush=True)
        res["test"][kind] = out
    # Zone 2 once more, on the recorded floods that did not go into it
    g = t[t.kind == "rivers, not in Flood Zone 2"]
    g = g.assign(cut=(g.flooded_m > 0) & ~g.border, soft=g.border | ((g.flooded_m == 0) & (g.crossing_m > 0))).groupby("entity")[["cut", "soft"]].any().reindex(d.entity).reset_index(drop=True)
    seen = (g.cut.notna() & d.zones_m.notna() & (g.cut.eq(True) | ~g.soft.eq(True))).to_numpy()
    res["test"]["floods_not_in_zone_2"] = {
        "zone_3_only": test(d, d.zone3_m, d.zone3 > 0.1, ground(d[seen], folder).reindex(d.index), g.cut.eq(True), seen),
        "zones_2_and_3": test(d, d.zones_m, d.zone3 + d.zone2 > 0.1, ground(d[seen], folder, (1, 2)).reindex(d.index), g.cut.eq(True), seen)}
    f = ROOT / "results/metrics.json"
    f.write_text(json.dumps(json.loads(f.read_text()) | {"ways_out": res}, indent=1))
    print(json.dumps(res["test"]["rivers"]["added_after_the_first_look"], indent=1))


if __name__ == "__main__":
    main()
