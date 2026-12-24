"""The questions this tool answers, as plain functions that return plain dictionaries.

``search``   which register sites in my area of search could hold the homes, at lower mapped flood risk than my site?
``council``  how does this council's register rank by flood risk?
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from . import tables

LEVELS = ("low", "medium", "high")
MEANING = {
    "high": "Flood Zone 3, or surface water high or medium: about 1 in 100 a year or more (1 in 200 for the sea)",
    "medium": "Flood Zone 2, or surface water low: between 1 in 1,000 and 1 in 100 a year",
    "low": "none of these on more than the allowed share of the site",
}
NOTE = (
    "Candidates to check, not sites found to be reasonably available: that is for the council to decide. Registers hold previously developed land "
    "only: they leave out greenfield sites, and most small permissions and sites for sale. In {reports} published documents on sequential tests that we read, only {share} "
    "entries were on a register. So a short or empty list does not show that there is no drier site. The three levels of risk are our own scale: a council may rank differently. Mapped risk is for a circle as large as the site around the register's point, for today's climate, ignores flood defences, and does not cover "
    "groundwater, sewers or reservoirs. The council's strategic flood risk assessment comes first."
)


ROW_NOTE = "To check only: not found to be reasonably available, and most possible sites are on no register. Risk levels are Air & Flood Consultants' own scale, with up to {limit:.0%} of a site allowed at risk. Register data of {date}."


WAYS = {
    "dry": "a dry way out is mapped from a road at or near the site",
    "dry patch": "a dry way is mapped from a road at or near the site, but only within a patch of 10 to 100 km of dry road",
    "crosses zone 2": "no dry way out mapped, crosses Flood Zone 2",
    "crosses zone 3": "no dry way out mapped, crosses Flood Zone 3",
    "bridge": "not known, depends on a bridge or river crossing",
    "border": "not known, a way out may go through Wales or Scotland, where these flood maps stop",
    "no answer": "no answer, no mapped road at the site or none that leads to the main roads",
}
WAY_NOTE = (
    "Way out: on foot, along roads in OS Open Roads, for flooding from rivers and the sea only, defences ignored. Dry means outside Flood Zones 2 and 3. Out means that 10 km or more of dry road hang together: "
    "that size is our own choice, and with a larger one more sites have no dry way out. It starts from the best mapped road at the site, or the nearest within 100 m, and does not look at the ground between the site and that road. "
    "Metres are the least that any way has to cross. It does not change the site's risk level. Whether a bridge or a raised road stands above the water is not known. Roads in Wales and Scotland are not checked, because these flood maps stop at the border: where they could make the answer better, it is given as not known. It does not show safe access for a planning application: that needs flood depths, speeds and a professional."
)


OUTSIDE = "This point is not in England: it is in Wales or Scotland, or out at sea. The registers and flood maps here cover England only, so only sites in England can be listed, and finding none says nothing about the place."


class NotFound(ValueError):
    """No such place or council."""


def _note():
    a = tables.about()["reports"]
    return NOTE.format(reports=a["reports"], share=f"{a['on_register']} of {a['sites']}")


def row_note(limit: float = 0.1) -> str:
    """The warning that goes on every row of a spreadsheet, because rows get copied without the page around them."""
    return ROW_NOTE.format(limit=limit, date=tables.about()["register_nice"]) + " " + WAY_NOTE


def level(high, medium, limit: float = 0.1) -> np.ndarray:
    """0 low, 1 medium, 2 high. ``high`` and ``medium`` are shares of the site; ``limit`` is the share that is allowed to be at risk."""
    high, medium = np.asarray(high, float), np.asarray(medium, float)
    return np.where(high > limit, 2, np.where(high + medium > limit, 1, 0))


def locate(place: str) -> tuple[float, float]:
    """Latitude and longitude of a "latitude, longitude" or of the middle of an English postcode's sector (half of postcodes are within 0.7 km of it, nine in ten within 3 km)."""
    text = place.strip()
    at = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*[, ]\s*(-?\d+(?:\.\d+)?)", text)
    if at:
        lat, lon = float(at[1]), float(at[2])
        if not (49.8 < lat < 55.9 and -6.5 < lon < 1.9):
            raise NotFound("That point is outside England.")
        return lat, lon
    if re.fullmatch(r"[A-Za-z]{1,2}\d[A-Za-z\d]?", text):  # PE13 is a whole district, not the sector PE1 3
        raise NotFound(f"{text.upper()} covers a wide area. Give the whole postcode.")
    code = re.fullmatch(r"([A-Za-z]{1,2}\d[A-Za-z\d]?)\s*(\d)(?:[A-Za-z]{2})?", text)
    s = tables.sectors()
    key = f"{code[1].upper()} {code[2]}" if code else ""
    if key not in s.index:
        raise NotFound(f"{text!r} is not an English postcode or a latitude and longitude.")
    return float(s.lat[key]), float(s.lon[key])


def _km(lat, lon, d):
    x = np.radians(d.lon.to_numpy() - lon) * np.cos(np.radians((d.lat.to_numpy() + lat) / 2))
    return 6371 * np.hypot(x, np.radians(d.lat.to_numpy() - lat))


def in_england(lat: float, lon: float) -> bool:
    """Whether a point is in England, to within a few hundred metres of the coast and the border."""
    y, x, y2, x2 = tables.england_edges()
    k = np.flatnonzero((y > lat) != (y2 > lat))
    return bool((lon < x[k] + (lat - y[k]) * (x2[k] - x[k]) / (y2[k] - y[k])).sum() % 2)  # an odd number of edges to the east


def _words(name):
    """The words of a council's name that tell it from others."""
    return [w for w in re.split(r"\W+", name.lower()) if w not in ("", "council", "borough", "city", "district", "of", "london", "the", "and", "royal", "metropolitan", "county")]


def _councils(names):
    """Exact names of councils from what the user typed: the full name first, then the one council with just these words, then the one that has them among others."""
    known = sorted(tables.sites().council.dropna().unique())
    out = []
    for n in names:
        typed, words = " ".join(n.lower().split()), _words(n)
        hit = [k for k in known if k.lower() == typed] or [k for k in known if words and all(w in re.split(r"\W+", k.lower()) for w in words)]
        if typed not in ("", "council") and not words and not hit:  # "City of London" has none but common words
            start = [k for k in known if k.lower().startswith(typed + " ")]
            hit = start if " " in typed or len(start) > 1 else []  # one such word alone never picks a council: "Borough" is not King's Lynn, and "London" gets the list
        if len(hit) > 1:
            just = [k for k in hit if sorted(_words(k)) == sorted(words)]
            hit = just if len(just) == 1 else hit
        if not hit:
            raise NotFound(f"No council called {n!r} has a register in the national data.")
        if len(hit) > 1:
            raise NotFound(f"{n!r} fits several councils: {'; '.join(hit[:8])}. Give the full name.")
        out.append(hit[0])
    return out


def site_in_zones(r, limit: float = 0.1) -> str:
    """Words for a site that is itself in the flood zones on more than the allowed share, or nothing. Whole per cents, so that the page says the same."""
    z3, z2 = round(100 * float(r.zone3)), round(100 * float(r.zone2))
    if z3 + z2 <= round(100 * limit):
        return ""
    return "; " + " and ".join(f"{v}% in Flood Zone {k}" for v, k in ((z3, 3), (z2, 2)) if v).replace("% in", "% of the site itself is in", 1)


def way_out(r, limit: float = 0.1) -> dict:
    """The walking way out of one site: the answer in words, the metres of road it has to cross, and where it first meets them.

    The place, the crossings and the dry road before them are for Flood Zones 2 and 3 together.
    """
    m = lambda v: None if pd.isna(v) else int(v)  # noqa: E731
    kind = r.way_out if isinstance(r.way_out, str) else "no answer"
    out = {"answer": WAYS[kind] + site_in_zones(r, limit), "road_in_flood_zone_3_m": m(r.zone3_m), "road_in_flood_zones_2_and_3_m": m(r.zones_m), "not_known_at_river_crossings_m": m(r.crossing_m), "first_met": None, "dry_road_before_that_km": None,
           "dry_patch_km": None, "road_in_flood_zones_beyond_the_patch_m": m(r.beyond_m), "not_known_at_river_crossings_beyond_the_patch_m": m(r.beyond_crossing_m)}
    if kind == "dry patch":
        out["dry_patch_km"] = float(r.dry_road_km)
    if kind != "no answer" and not pd.isna(r.meets_lat):
        out["first_met"] = {"lat": float(r.meets_lat), "lon": float(r.meets_lon), "road": r.meets_road if isinstance(r.meets_road, str) else None}
        out["dry_road_before_that_km"] = float(r.dry_road_km)
    return out


def _count_ways(d) -> dict:
    """How many of these sites have each answer."""
    n = d.way_out.fillna("no answer").value_counts()
    return {WAYS[k]: int(n.get(k, 0)) for k in WAYS}


def _site(r, lv, limit) -> dict:
    n = lambda v, k=None: None if pd.isna(v) else (int(v) if k is None else round(float(v), k))  # noqa: E731
    out = {
        "address": r.address if isinstance(r.address, str) else None, "council": r.council, "register_reference": r.reference if isinstance(r.reference, str) else None,
        "lat": r.lat, "lon": r.lon, "homes": n(r.homes), "hectares": n(r.hectares, 2), "owner": r.owner,
        "permission": ("over three years old: probably lapsed or begun" if isinstance(r.permission_date, str) and r.permission_date < tables.about()["old_permission_before"] else "yes") if r.permitted else "not recorded", "permission_date": r.permission_date if isinstance(r.permission_date, str) else None,
        "first_listed": r.first_listed if isinstance(r.first_listed, str) else None, "entry_updated": r.updated if isinstance(r.updated, str) else None,
        "mapped_flood_risk": LEVELS[lv],
        "share_of_site": {"flood_zone_3": r.zone3, "flood_zone_2": r.zone2, "surface_water_high": r.surface_high, "surface_water_medium": r.surface_medium, "surface_water_low": r.surface_low},
        "way_out": way_out(r, limit),
    }
    if "km" in r.index:
        out["km_away"] = round(float(r.km), 1)
    return out


def search(place: str | None = None, km: float = 5.0, councils: list[str] | None = None, homes: int = 1, own_risk: str = "high", min_hectares: float = 0.0, limit: float = 0.1, most: int = 50) -> dict:
    """Register sites in the area of search at lower mapped flood risk than the proposal, and not said to be too small for the homes.

    The area of search is a circle (``place`` and ``km``), one or more ``councils``, or both together. ``own_risk`` is the mapped risk of the proposed
    site: "high" or "medium" (see MEANING). Sites at the same level come back apart, for the user to compare: the guidance looks for the lowest risk within
    medium and high areas too, and three levels cannot rank them. ``limit`` is the share of a site that may be at risk before it counts, on the view that homes can stand on the rest.
    """
    if own_risk not in ("high", "medium"):
        raise ValueError('own_risk must be "high" or "medium". A site at low risk from every source does not need alternatives at lower risk.')
    if place is None and not councils:
        raise ValueError("Give a place and a distance, or a council, or both.")
    if homes < 1 or km <= 0 or not 0 <= limit < 1:
        raise ValueError("homes must be 1 or more, km more than zero, and limit between 0 and 1.")
    d = tables.sites()
    if councils:
        d = d[d.council.isin(_councils(councils))]
    centre = outside = None
    if place is not None:
        lat, lon = locate(place)
        outside = None if in_england(lat, lon) else OUTSIDE
        centre = {"lat": lat, "lon": lon, "exact": place.strip()[:1] in "-0123456789"}  # a postcode is read as the middle of its sector
        d = d.assign(km=_km(lat, lon, d))
        d = d[d.km <= km]
    d = d.assign(level=level(d.high, d.medium, limit))
    own = LEVELS.index(own_risk)
    reasons = {i: [] for i in d.index}
    for i in d.index[d.level > own]:
        reasons[i].append(f"mapped flood risk is {LEVELS[d.level[i]]}, above the proposal's")
    small = (d.homes < homes) & (d.homes > 0)
    for i in d.index[small]:
        reasons[i].append(f"the register gives {int(d.homes[i])} homes, fewer than {homes}")
    for i in d.index[d.hectares < min_hectares]:
        reasons[i].append(f"{d.hectares[i]:.2f} ha, smaller than {min_hectares}")
    fits = np.array([not reasons[i] for i in d.index], bool)
    good, same = d[fits & (d.level < own)], d[fits & (d.level == own)]
    same = same.assign(share=same.high if own == 2 else same.high + same.medium).sort_values("share")
    order = ["level", "km"] if "km" in d else ["level", "council", "address"]
    good = good.sort_values(order)
    # sites that fail only on size may do together
    little = d[(d.level < own) & small]
    unknown = ~(good.homes > 0)
    return {
        "area_of_search": {"place": place, "km": km if place is not None else None, "centre": centre, "councils": sorted(d.council.dropna().unique()) if councils else None, "outside_england": outside},
        "asked": {"homes": homes, "own_risk": own_risk, "min_hectares": min_hectares, "share_of_a_site_that_may_be_at_risk": limit},
        "register_sites_in_the_area": len(d), "candidates_found": len(good), "of_which_without_a_number_of_homes": int(unknown.sum()), "candidates_by_way_out": _count_ways(good),
        "candidates": [_site(r, int(r.level), limit) for _, r in good.head(most).iterrows()],
        "same_level_found": len(same), "same_level_compare_by_hand": [_site(r, int(r.level), limit) for _, r in same.head(most).iterrows()],
        "smaller_sites_at_lower_risk": {"sites": len(little), "homes_together": int(little.homes.sum()), "examples": [_site(r, int(r.level), limit) for _, r in little.sort_values("homes", ascending=False).head(5).iterrows()]},
        "ruled_out": [{"address": d.address[i], "council": d.council[i], "register_reference": d.reference[i], "mapped_flood_risk": LEVELS[d.level[i]], "way_out": way_out(d.loc[i], limit), "reasons": reasons[i]} for i in d.index if reasons[i]],
        "risk_scale": MEANING, "register_data_of": tables.about()["register_date"], "note": _note(), "way_out_note": WAY_NOTE,
    }


def council(name: str, limit: float = 0.1) -> dict:
    """A council's register ranked by mapped flood risk, lowest first, with the totals in each class."""
    d = tables.sites()
    full = _councils([name])[0]
    d = d[d.council == full]
    d = d.assign(level=level(d.high, d.medium, limit)).sort_values(["level", "high", "medium", "homes"], ascending=[True, True, True, False])
    return {
        "council": full, "register_sites": len(d),
        "by_risk": {LEVELS[k]: {"sites": int((d.level == k).sum()), "homes": int(d.homes[d.level == k].sum()), "sites_without_recorded_permission": int(((d.level == k) & (d.permitted == 0)).sum())} for k in range(3)},
        "by_way_out": _count_ways(d), "low_risk_sites_by_way_out": _count_ways(d[d.level == 0]),
        "sites": [_site(r, int(r.level), limit) for _, r in d.iterrows()], "risk_scale": MEANING, "register_data_of": tables.about()["register_date"], "note": _note(), "way_out_note": WAY_NOTE,
    }
