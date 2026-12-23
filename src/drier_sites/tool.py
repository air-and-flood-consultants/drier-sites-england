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


class NotFound(ValueError):
    """No such place or council."""


def _note():
    a = tables.about()["reports"]
    return NOTE.format(reports=a["reports"], share=f"{a['on_register']} of {a['sites']}")


def row_note(limit: float = 0.1) -> str:
    """The warning that goes on every row of a spreadsheet, because rows get copied without the page around them."""
    return ROW_NOTE.format(limit=limit, date=tables.about()["register_nice"])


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


def _councils(names):
    """Exact names of councils from what the user typed."""
    known = tables.sites().council.dropna().unique()
    out = []
    for n in names:
        words = [w for w in re.split(r"\W+", n.lower()) if w not in ("", "council", "borough", "city", "district", "of", "london", "the", "and", "royal", "metropolitan", "county")]
        hit = [k for k in known if words and all(w in re.split(r"\W+", k.lower()) for w in words)]
        if not hit:
            raise NotFound(f"No council called {n!r} has a register in the national data.")
        if len(hit) > 1:
            raise NotFound(f"{n!r} fits several councils: {'; '.join(sorted(hit)[:8])}. Give the full name.")
        out.append(hit[0])
    return out


def _site(r, lv) -> dict:
    n = lambda v, k=None: None if pd.isna(v) else (int(v) if k is None else round(float(v), k))  # noqa: E731
    out = {
        "address": r.address if isinstance(r.address, str) else None, "council": r.council, "register_reference": r.reference if isinstance(r.reference, str) else None,
        "lat": r.lat, "lon": r.lon, "homes": n(r.homes), "hectares": n(r.hectares, 2), "owner": r.owner,
        "permission": ("over three years old: probably lapsed or begun" if isinstance(r.permission_date, str) and r.permission_date < tables.about()["old_permission_before"] else "yes") if r.permitted else "not recorded", "permission_date": r.permission_date if isinstance(r.permission_date, str) else None,
        "first_listed": r.first_listed if isinstance(r.first_listed, str) else None, "entry_updated": r.updated if isinstance(r.updated, str) else None,
        "mapped_flood_risk": LEVELS[lv],
        "share_of_site": {"flood_zone_3": r.zone3, "flood_zone_2": r.zone2, "surface_water_high": r.surface_high, "surface_water_medium": r.surface_medium, "surface_water_low": r.surface_low},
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
    centre = None
    if place is not None:
        lat, lon = locate(place)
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
        "area_of_search": {"place": place, "km": km if place is not None else None, "centre": centre, "councils": sorted(d.council.dropna().unique()) if councils else None},
        "asked": {"homes": homes, "own_risk": own_risk, "min_hectares": min_hectares, "share_of_a_site_that_may_be_at_risk": limit},
        "register_sites_in_the_area": len(d), "candidates_found": len(good), "of_which_without_a_number_of_homes": int(unknown.sum()),
        "candidates": [_site(r, int(r.level)) for _, r in good.head(most).iterrows()],
        "same_level_found": len(same), "same_level_compare_by_hand": [_site(r, int(r.level)) for _, r in same.head(most).iterrows()],
        "smaller_sites_at_lower_risk": {"sites": len(little), "homes_together": int(little.homes.sum()), "examples": [_site(r, int(r.level)) for _, r in little.sort_values("homes", ascending=False).head(5).iterrows()]},
        "ruled_out": [{"address": d.address[i], "council": d.council[i], "register_reference": d.reference[i], "mapped_flood_risk": LEVELS[d.level[i]], "reasons": reasons[i]} for i in d.index if reasons[i]],
        "risk_scale": MEANING, "register_data_of": tables.about()["register_date"], "note": _note(),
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
        "sites": [_site(r, int(r.level)) for _, r in d.iterrows()], "risk_scale": MEANING, "register_data_of": tables.about()["register_date"], "note": _note(),
    }
