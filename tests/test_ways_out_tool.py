"""The walking way out in the table, the tool, the command line, the spreadsheet, the assistant server and the page."""

import csv
import json
from pathlib import Path

import numpy as np
import pytest

from drier_sites import cli, tables, tool

ROOT = Path(__file__).resolve().parents[1]


def test_table_is_sound():
    d = tables.sites()
    assert set(d.way_out) == set(tool.WAYS)  # every site has an answer, if only "no answer"
    by = {k: d[d.way_out == k] for k in tool.WAYS}
    assert (by["dry"][["zone3_m", "zones_m", "crossing_m"]] == 0).all().all() and by["dry"].meets_lat.isna().all()
    assert (by["crosses zone 3"].zone3_m > 0).all() and (by["crosses zone 3"].zones_m > 0).all()
    assert (by["crosses zone 2"].zone3_m == 0).all() and (by["crosses zone 2"].zones_m > 0).all()
    assert (by["bridge"].zone3_m == 0).all() and (by["bridge"].crossing_m > 0).any()
    trouble = d[d.way_out.isin(["crosses zone 2", "crosses zone 3", "bridge"])]
    assert trouble.meets_lat.notna().all() and trouble.meets_lat.between(49.8, 55.9).all() and trouble.meets_lon.between(-6.5, 1.9).all()
    assert trouble.dry_road_km.between(0, 10).all() and by["dry"].dry_road_km.isna().all()  # 10 km of dry road or more would be out
    # both zones hold at least as much flooded road as zone 3 alone, apart from what lies at crossings
    assert (trouble.zones_m + 1 >= trouble.zone3_m).all()


def test_the_level_of_a_site_does_not_change():
    """The way out stands beside the risk level. It never moves a site from one list to another."""
    d = tables.sites()
    r = tool.search("CB1 2AB", 8, homes=12, most=10**6)
    lv = {(x["register_reference"], x["lat"], x["lon"]): x["mapped_flood_risk"] for x in r["candidates"] + r["same_level_compare_by_hand"]}
    want = {(s.reference if isinstance(s.reference, str) else None, s.lat, s.lon): tool.LEVELS[int(tool.level([s.high], [s.medium])[0])] for s in d.itertuples()}
    assert lv and all(want[k] == v for k, v in lv.items())


def test_answers_add_up():
    r = tool.council("Bexley")
    assert list(r["by_way_out"]) == list(tool.WAYS.values()) and sum(r["by_way_out"].values()) == r["register_sites"]
    assert sum(r["low_risk_sites_by_way_out"].values()) == r["by_risk"]["low"]["sites"]
    s = tool.search("CB1 2AB", 8, homes=12, most=10**6)
    assert sum(s["candidates_by_way_out"].values()) == s["candidates_found"]
    assert all(x["way_out"]["answer"] in tool.WAYS.values() for x in s["candidates"] + s["ruled_out"])


def test_caution_in_every_row(tmp_path):
    f = tmp_path / "x.csv"
    for ask in (["search", "HU1 1AA", "--km", "3", "--homes", "5"], ["council", "Bexley"], ["search", "51.48, -3.18"]):
        assert cli.main([*ask, "--csv", str(f)]) == 0
        rows = list(csv.DictReader(f.open(encoding="utf-8-sig")))
        assert rows and all("does not show safe access for a planning application" in x["note"] and "not known" in x["note"] for x in rows)
    cli.main(["search", "HU1 1AA", "--km", "3", "--homes", "5", "--csv", str(f)])
    rows = list(csv.DictReader(f.open(encoding="utf-8-sig")))
    assert {x["way_out"] for x in rows} <= set(tool.WAYS.values()) and any(x["way_out_first_met_lat"] for x in rows)


def test_words_on_the_command_line(capsys):
    assert cli.main(["council", "Hull"]) == 0
    out = capsys.readouterr().out
    assert "Walking way out of the sites at low risk" in out and "flood depths, speeds and a professional" in out


@pytest.mark.parametrize("kind", ["crosses zone 3", "crosses zone 2", "bridge", "no answer", "dry"])
def test_one_site_of_each_kind(kind):
    d = tables.sites()
    r = d[d.way_out == kind].iloc[0]
    w = tool.way_out(r)
    text = cli._way({"way_out": w})
    assert w["answer"] == tool.WAYS[kind] and text.startswith(tool.WAYS[kind]) and "nan" not in text.lower() and "None" not in text
    assert (w["first_met"] is None) == (kind in ("dry", "no answer"))
    if kind == "crosses zone 3":
        assert f"about {max(10, int(r.zone3_m / 10 + 0.5) * 10):,} m of road" in text
    assert "safe" not in text  # it never calls a way out safe


def test_assistant_gets_the_way_out():
    pytest.importorskip("mcp")
    from drier_sites import mcp_server
    r = mcp_server.find_lower_risk_sites("CB1 2AB", 3)
    assert r["way_out_note"] == tool.WAY_NOTE and "way_out" in r["candidates"][0]
    json.dumps(r, allow_nan=False)


def test_page_holds_the_same_ways():
    t = (ROOT / "docs/index.html").read_text()
    data = json.JSONDecoder().raw_decode(t[t.index("const DATA=") + 11:].replace("<\\/", "</"))[0]
    d, kinds = tables.sites(), list(tool.WAYS)
    assert data["ways"] == list(tool.WAYS.values()) and [s[16] for s in data["sites"]] == [kinds.index(k) for k in d.way_out]
    met = [(s, r) for s, r in zip(data["sites"], d.itertuples()) if len(s) > 17]
    assert len(met) == int(d.meets_lat.notna().sum()) and all((s[17], s[18], s[19], s[20], s[21]) == (r.zone3_m, r.zones_m, r.crossing_m, r.meets_lat, r.meets_lon) for s, r in met)
    assert np.isfinite([s[20] for s, _ in met]).all()


def test_numbers_in_the_words():
    """Every number about the way out in the README, METHOD and page comes from results/metrics.json."""
    w = json.loads((ROOT / "results/metrics.json").read_text())["ways_out"]
    d = tables.sites()
    lv = tool.level(d.high, d.medium)
    reg, low, r = w["register"], w["register"]["by_answer_at_low_risk"], w["test"]["rivers"]
    assert reg["by_answer"] == d.way_out.value_counts().to_dict() and low == d.way_out[lv == 0].value_counts().to_dict()
    a, later, new, s = r["all"], r["added_after_the_first_look"], w["test"]["floods_not_in_zone_2"], w["test"]["surface"]["all"]
    p = lambda v: f"{100 * v:.0f}%"  # noqa: E731
    points = lambda x: round(100 * (x["check"]["found_share"] - x["own_level"]["found_share"]))  # noqa: E731
    span = lambda x: [round(100 * v) for v in x["check_minus_own_level_range"]]  # noqa: E731
    row = lambda x: f"{x['found']} ({p(x['found_share'])}) | {x['flagged']:,} | {p(x['right_when_flagged'])} |"  # noqa: E731
    readme, method, page = [(ROOT / f).read_text() for f in ("README.md", "docs/METHOD.md", "docs/index.html")]
    stuck = low["crosses zone 3"] + low["crosses zone 2"]
    metres, shown, part = later["by_metres"], later["sites_shown_as_low"], r["by_part"]["London"]
    want = [
        f"Of the {reg['low_risk_sites']:,} sites at low risk, {stuck} have no such way out:** {low['crosses zone 3']} have to cross Flood Zone 3, and {low['crosses zone 2']} cross only Zone 2. For another {low['bridge']} it",
        f"{low['no answer']} have no answer", f"We took {a['sites']:,} sites", f"In {a['cut_off']:,} of them", row(a["check"]), row(a["own_level"]), row(later["any_zone_3_on_the_site"]), row(a["ground_100_m"]),
        f"finds {points(a)} more in a hundred than the site's own level (range {span(a)[0]} to {span(a)[1]})", f"{shown['cut_off']} were cut off. The check had flagged {shown['check']['found']} of them, and another {shown['check']['falsely_flagged']} with",
        f"{part['own_level']['found']} of {part['cut_off']} found, against {part['check']['found']}", f"{points(new['zone_3_only'])} in a hundred (range {-span(new['zone_3_only'])[0]} fewer to {span(new['zone_3_only'])[1]} more)",
        f"{metres['no crossing']['cut_off']} sites where", f"for up to 20 m of road, {p(metres['up to 20 m']['right'])} were", f"more than 100 m, {p(metres['more than 100 m']['right'])}",
    ]
    q, hand = w["low_risk_without_a_dry_way"], json.loads((ROOT / "results/metrics.json").read_text())["site_check"]
    assert q["sites"] == stuck and hand["sites"] == 60 and (hand["clear"], hand["same"]) == (3, 1)
    want += [f"The {stuck} sites meet the water at {q['places_first_met']} different places", f"{q['up_to_50_m']} of the {stuck} have 50 m or less", f"And {q['island_of_3_km_or_more']} are on a dry area", f"For {hand['unclear']} we found no clear statement"]
    assert q["most_at_one_place"] == 10  # the ten in Gloucester
    assert not [x for x in want if x not in readme]
    of = lambda x, k: p(x[k]["found"] / x["cut_off"])  # noqa: E731  (from the counts: the shares in the file are rounded already)
    ground = lambda x: of(x, f"ground_{x['best_ground']}_m")  # noqa: E731
    line = lambda x: f"| {x['sites']:,} | {x['cut_off']:,} | {of(x, 'check')} | {of(x, 'own_level')} | {ground(x)} |"  # noqa: E731
    n = s["check"], s["own_level"]
    want = [line(x) for x in (a, r["site_itself_outside_the_flood"], r["cut_by_50_m_or_more"], new["zone_3_only"], new["zones_2_and_3"], r["with_zone_2_marked_with_its_own_answers"])]
    want += [f"{w['test']['outlines']:,} of them", f"{w['test']['by_kind']['not known']:,} are left out", f"{w['test']['in_flood_zone_2']:,} outlines", f"{r['left_out_only_at_a_crossing']} sites where it touched"]
    want += [f"by {points(x)} (range {span(x)[0]} to {span(x)[1]}) in the {k}" for x, k in ((new["zone_3_only"], "fourth"), (new["zones_2_and_3"], "fifth"))]
    want += [f"flagged {100 * a['check']['falsely_flagged_share']:.1f}% of the sites", f"own level {100 * a['own_level']['falsely_flagged_share']:.1f}%"]
    want += [f"found {n[0]['found']} of {s['cut_off']}, against {n[1]['found']}, but flagged {n[0]['flagged']} sites against {n[1]['flagged']}"]
    k3, k30, wet = later["dry_network_of_3_km"], later["dry_network_of_30_km"], later["crossings_counted_as_flooded"]
    want += [f"3 km ({p(k3['found_share'])}, {k3['flagged']:,}) and 30 km ({p(k30['found_share'])}, {k30['flagged']:,})", f"({p(wet['found_share'])} found, {wet['flagged']:,} flagged)"]
    want += [f"With 3 km instead of 10, {w['other_sizes_of_dry_network']['3 km']['answers_that_change']} sites", f"with 30 km also {w['other_sizes_of_dry_network']['30 km']['answers_that_change']}"]
    want += [f"{q['water_at_the_site_itself']} have the water at the site itself, {q['island_of_3_km_or_more']} are on", f"middle value is {q['median_island_km']} km", f"at {q['places_first_met']} different places. {q['up_to_20_m']} have 20 m or less", f"For {hand['unclear']} sites the result is unclear"]
    assert not [x for x in want if x not in method]
    assert f"Of the {reg['low_risk_sites']:,} sites at low risk, {stuck} have no such way" in page and f"<b>{p(a['check']['found_share'])}</b>" in page and f"<b>{stuck}</b>" in page


def test_surface_water_stays_out_by_the_rule():
    s = json.loads((ROOT / "results/metrics.json").read_text())["ways_out"]["test"]["surface"]["all"]
    assert not (s["check"]["found"] > s["own_level"]["found"] and s["check"]["flagged"] <= s["own_level"]["flagged"])
    assert "Surface water" in (ROOT / "docs/index.html").read_text()
