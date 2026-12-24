"""Command line: drier-sites search | council"""

from __future__ import annotations

import argparse
import csv
import json
import sys

from . import __version__
from .tool import MEANING, NotFound, council, row_note, search


def _flat(s, decision="", reasons=""):
    w = s["way_out"]
    at = w["first_met"] or {}
    way = {"way_out": w["answer"], **{f"way_out_{k}": w[k] for k in ("road_in_flood_zones_2_and_3_m", "road_in_flood_zone_3_m", "not_known_at_river_crossings_m")}, **{f"way_out_first_met_{k}": at.get(k) for k in ("lat", "lon", "road")}, "way_out_dry_road_before_that_km": w["dry_road_before_that_km"],
           **{f"way_out_{k}": w[k] for k in ("dry_patch_km", "road_in_flood_zones_beyond_the_patch_m", "not_known_at_river_crossings_beyond_the_patch_m")}}
    return {**{k: v for k, v in s.items() if k not in ("share_of_site", "way_out")}, **s.get("share_of_site", {}), **way, "result": decision, "reasons": reasons}


def _ways(n):
    return "; ".join(f"{v} {'site' if v == 1 else 'sites'}: {k}" for k, v in n.items() if v)


def _metres(zones, z3, soft):
    """Metres of road in words, always with the flood zone they are for. A step of road is about 10 m."""
    ten = lambda v: f"{max(10, int(v / 10 + 0.5) * 10):,} m"  # noqa: E731
    return ", ".join(x for x in (
        f"about {ten(zones)} or more of road in Flood Zones 2 and 3" + (f", of which {ten(z3)} or more in Zone 3" if z3 else "") if zones else "",
        f"about {ten(soft)} at a river crossing, not known" if soft else "") if x)


def _way(s):
    """The way out in a few words, with the metres and the place."""
    w = s["way_out"]
    t, at = w["answer"], w["first_met"]
    if w["dry_patch_km"] is not None:
        on = _metres(w["road_in_flood_zones_beyond_the_patch_m"], 0, w["not_known_at_river_crossings_beyond_the_patch_m"])
        return f"{t} (here {w['dry_patch_km']} km; to go further: {on})"
    if at is None:
        return t
    m = _metres(w["road_in_flood_zones_2_and_3_m"], w["road_in_flood_zone_3_m"], w["not_known_at_river_crossings_m"])
    dry = w["dry_road_before_that_km"]
    return f"{t}{f' ({m})' if m else ''}, first met at {at['lat']}, {at['lon']}" + (f" ({at['road']})" if at["road"] else "") + (f", after an area with {dry} km of dry road" if dry else ", with less than 100 m of dry road before it")


def _write(path, rows, note=None):
    rows = [{**r, "note": note} for r in rows or [{"result": "no register sites in the area of search"}]] if note else rows
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        # a cell that starts like a formula would run in a spreadsheet, and register text is written by others
        w.writerows({k: ("'" + v if isinstance(v, str) and v and v[0] in "=+-@" else v) for k, v in r.items()} for r in rows)
    print(f"{sum('address' in r for r in rows)} sites written to {path}")


def _line(s):
    p = s["share_of_site"]
    away = f"{s['km_away']:>5} km  " if "km_away" in s else ""
    risk = ", ".join(f"{n} {p[k]:.0%}" for k, n in (("flood_zone_3", "zone 3"), ("flood_zone_2", "zone 2"), ("surface_water_high", "surface high"), ("surface_water_medium", "medium"), ("surface_water_low", "low")) if p[k] >= 0.005)
    homes = f"{s['homes']} homes" if s["homes"] else "homes not given"
    perm = "no permission recorded" if s["permission"] == "not recorded" else f"permission {s['permission_date'] or 'date not given'}" + (" (lapsed or begun?)" if s["permission"] != "yes" else "")
    return f"{s['mapped_flood_risk']:<6} {away}{homes}, {s['hectares'] if s['hectares'] is not None else '?'} ha, {perm}. {s['address'] or 'no address'} ({s['council']}). At risk: {risk or 'none mapped'}. Way out: {_way(s)}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="drier-sites", description="Brownfield register sites at lower mapped flood risk than yours: a first list for a flood sequential test in England.")
    ap.add_argument("--version", action="version", version=__version__)
    ap.add_argument("--json", action="store_true", help="print the full answer as JSON")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search", help="register sites in your area of search at lower risk")
    s.add_argument("place", nargs="?", help='postcode or "latitude, longitude" of the proposal; leave out to search whole councils')
    s.add_argument("--km", type=float, default=5, help="distance around the place (5)")
    s.add_argument("--council", action="append", help="only this council's register; can be given more than once")
    s.add_argument("--homes", type=int, default=1, help="homes the site must be able to hold (1)")
    s.add_argument("--min-ha", type=float, default=0, help="smallest site, hectares")
    s.add_argument("--own-risk", choices=("high", "medium"), default="high", help=f"mapped risk of the proposal. high: {MEANING['high']}. medium: {MEANING['medium']}")
    s.add_argument("--limit", type=float, default=0.1, help="share of a site that may be at risk before it counts (0.1)")
    s.add_argument("--most", type=int, default=50, help="how many candidates to list (50)")
    s.add_argument("--csv", help="write every site looked at, with the result and the reasons, to this file")
    c = sub.add_parser("council", help="a council's register ranked by mapped flood risk")
    c.add_argument("name")
    c.add_argument("--limit", type=float, default=0.1)
    c.add_argument("--csv", help="write the ranked register to this file")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "search":
            r = search(a.place, a.km, a.council, a.homes, a.own_risk, a.min_ha, a.limit, 10**6 if a.csv else a.most)
        else:
            r = council(a.name, a.limit)
    except (NotFound, ValueError) as e:
        print(e, file=sys.stderr)
        return 2
    outside = r["area_of_search"]["outside_england"] if a.cmd == "search" else None
    if a.csv:
        if a.cmd == "search":
            _write(a.csv, [_flat(x, "candidate") for x in r["candidates"]] + [_flat(x, "same level: compare") for x in r["same_level_compare_by_hand"]] + [_flat({k: v for k, v in x.items() if k != "reasons"}, "ruled out", "; ".join(x["reasons"])) for x in r["ruled_out"]], (outside + " " if outside else "") + row_note(a.limit))
        else:
            _write(a.csv, [_flat(x) for x in r["sites"]], row_note(a.limit))
    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
        return 0
    if a.cmd == "search":
        if outside:
            print(outside)
        if a.place and not r["area_of_search"]["centre"]["exact"]:
            print("The postcode is read as the middle of its sector. For an exact start give a latitude and longitude.")
        k, n = r["of_which_without_a_number_of_homes"], r["candidates_found"]
        print(f"{r['register_sites_in_the_area']} register sites in the area of search. {n} at lower mapped flood risk than yours" + (f": {n - k} with room for {a.homes} homes or more, and {k} that do not say how many homes" if a.homes > 1 else "") + ".")
        if n:
            print("Walking way out of those: " + _ways(r["candidates_by_way_out"]) + ".")
        for x in r["candidates"][: a.most]:
            print(" ", _line(x))
        if r["same_level_found"]:
            print(f"{r['same_level_found']} more are at {a.own_risk} risk like yours. If no site at lower risk is available, the guidance says to look for the lowest risk among those too. Compare them by hand: --csv lists them.")
        t = r["smaller_sites_at_lower_risk"]
        if t["sites"]:
            print(f"{t['sites']} smaller sites at lower risk have {t['homes_together']} homes together on the register. The guidance allows a series of smaller sites.")
    else:
        print(f"{r['council']}: {r['register_sites']} sites on the register.")
        for k, v in r["by_risk"].items():
            print(f"  {k:<6} {v['sites']} sites, {v['homes']:,} homes, {v['sites_without_recorded_permission']} without a recorded permission. {MEANING[k]}")
        print("Walking way out of the sites at low risk: " + _ways(r["low_risk_sites_by_way_out"]) + ".")
    print(r["note"])
    print(r["way_out_note"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
