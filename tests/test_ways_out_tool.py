"""The walking way out in the table, the tool, the command line, the spreadsheet, the assistant server and the page."""

import csv
import json
import shutil
import subprocess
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
    # "not known" only where nothing but a crossing is in the way: a road in Zone 2 is not dry whatever the bridge does
    assert (by["bridge"][["zone3_m", "zones_m"]] == 0).all().all() and (by["bridge"].crossing_m > 0).all()
    patch = by["dry patch"]
    assert (patch[["zone3_m", "zones_m", "crossing_m"]] == 0).all().all() and patch.meets_lat.isna().all() and patch.dry_road_km.between(10, 99.9).all()
    assert (patch.beyond_m + patch.beyond_crossing_m > 0).all() and d[d.way_out != "dry patch"].beyond_m.isna().all()  # closed in on every side
    assert by["border"][["zone3_m", "zones_m", "crossing_m", "meets_lat", "dry_road_km", "beyond_m"]].isna().all().all()  # no number that a road over the border could make smaller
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
    assert all(x["way_out"]["answer"].split(";")[0] in tool.WAYS.values() for x in s["candidates"] + s["ruled_out"])


def test_caution_in_every_row(tmp_path):
    f = tmp_path / "x.csv"
    for ask in (["search", "HU1 1AA", "--km", "3", "--homes", "5"], ["council", "Bexley"], ["search", "51.48, -3.18"]):
        assert cli.main([*ask, "--csv", str(f)]) == 0
        rows = list(csv.DictReader(f.open(encoding="utf-8-sig")))
        assert rows and all("does not show safe access for a planning application" in x["note"] and "not known" in x["note"] for x in rows)
    cli.main(["search", "HU1 1AA", "--km", "3", "--homes", "5", "--csv", str(f)])
    rows = list(csv.DictReader(f.open(encoding="utf-8-sig")))
    assert all(x["way_out"].split(";")[0] in tool.WAYS.values() for x in rows) and any(x["way_out_first_met_lat"] for x in rows)


def test_words_on_the_command_line(capsys):
    assert cli.main(["council", "Hull"]) == 0
    out = capsys.readouterr().out
    assert "Walking way out of the sites at low risk" in out and "flood depths, speeds and a professional" in out


@pytest.mark.parametrize("kind", list(tool.WAYS))
def test_one_site_of_each_kind(kind):
    d = tables.sites()
    r = d[d.way_out == kind].iloc[0]
    w = tool.way_out(r)
    text = cli._way({"way_out": w})
    assert w["answer"].startswith(tool.WAYS[kind]) and text.startswith(w["answer"]) and "nan" not in text.lower() and "None" not in text
    assert (w["first_met"] is None) == (kind in ("dry", "dry patch", "border", "no answer"))
    ten = lambda v: f"{max(10, int(v / 10 + 0.5) * 10):,} m"  # noqa: E731
    if kind == "crosses zone 3":
        assert f"about {ten(r.zones_m)} or more of road in Flood Zones 2 and 3, of which {ten(r.zone3_m)} or more in Zone 3" in text
    if kind == "dry patch":
        assert f"(here {r.dry_road_km} km; to go further: about " in text
    assert "safe" not in text  # it never calls a way out safe


def test_every_number_of_metres_names_its_zone():
    d = tables.sites()
    for r in d[d.way_out != "dry"].itertuples():
        text = cli._way({"way_out": tool.way_out(r)})
        assert "road in the flood zones" not in text and "()" not in text and "further: )" not in text
        assert (" of road in " in text) == (" of road in Flood Zones 2 and 3" in text)


def test_a_site_that_is_itself_in_the_zone_says_so():
    """Gainsborough, a housing zone with half its ground in Flood Zone 3 and a dry road at its edge."""
    d = tables.sites()
    r = d[d.way_out.isin(["dry", "dry patch"]) & (d.zone3 > 0.5)].iloc[0]
    assert f"{round(100 * r.zone3)}% of the site itself is in Flood Zone 3" in tool.way_out(r)["answer"]
    for r in d.itertuples():
        own = round(100 * r.zone3) + round(100 * r.zone2)
        assert ("of the site itself is in Flood Zone" in tool.way_out(r)["answer"]) == (own > 10)
    r = d[(d.zone3 > 0.12) & (d.zone3 < 0.2) & (d.zone2 == 0)].iloc[0]
    assert "site itself" in tool.way_out(r)["answer"] and "site itself" not in tool.way_out(r, 0.25)["answer"]  # the share the user allows


def test_a_village_ringed_by_the_flood_zone_is_not_plainly_dry():
    """Barmby on the Marsh: 10.2 km of dry road, and every road off it is in Flood Zone 3."""
    r = tool.search("53.7489, -0.9514", 0.6)
    ways = [s["way_out"] for s in r["candidates"] + r["same_level_compare_by_hand"] + r["ruled_out"]]
    assert ways and all(tool.WAYS["dry patch"] in w["answer"] and w["dry_patch_km"] < 11 and w["road_in_flood_zones_beyond_the_patch_m"] > 0 for w in ways)


def test_a_way_over_the_border_is_not_known():
    """Berwick, where the roads north lead into Scotland, and Knighton, on the border with Wales. In England alone Berwick looked like a patch and Knighton closed in."""
    berwick = tool.search("55.769, -2.005", 1)
    ways = [s["way_out"] for s in berwick["candidates"] + berwick["same_level_compare_by_hand"] + berwick["ruled_out"] if any(x in s["address"] for x in ("9-13 West Street", "77 Marygate", "Walkergate", "Wallace Green"))]
    assert len(ways) == 4 and all(w["answer"].startswith("not known, a way out may go through Wales or Scotland") for w in ways)
    assert all(w["dry_patch_km"] is None and w["road_in_flood_zones_2_and_3_m"] is None and w["first_met"] is None for w in ways)
    d = tables.sites()
    assert (d.way_out[d.address.str.contains("Mill Green, Knighton", na=False)] == "border").all()
    assert set(d.council[d.way_out == "border"]) <= {"Northumberland County Council", "Shropshire Council", "Herefordshire Council"}


def test_a_place_further_down_the_road_is_not_at_the_site():
    d = tables.sites()
    q = d[(d.dry_road_km == 0) & d.meets_lat.notna()]
    away = 111_200 * np.hypot(q.lat - q.meets_lat, (q.lon - q.meets_lon) * np.cos(np.radians(q.lat)))
    radius = np.sqrt(q.hectares.fillna(d.hectares.median()).clip(0.05, 60) * 10_000 / np.pi)
    assert (away - radius).max() < 200  # a road within 100 m of the site's circle, and under 100 m of dry road
    for r in q.itertuples():
        text = cli._way({"way_out": tool.way_out(r)})
        assert "at the site itself" not in text and text.endswith(", with less than 100 m of dry road before it")


def test_the_rules_go_with_every_answer():
    assert all(x in tool.WAY_NOTE for x in ("Roads in Wales and Scotland are not checked","10 km or more of dry road", "our own choice", "does not look at the ground between", "defences ignored", "outside Flood Zones 2 and 3"))
    assert tool.WAY_NOTE in tool.row_note()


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
    met = [(s, r) for s, r in zip(data["sites"], d.itertuples()) if len(s) > 17 and s[20]]
    assert len(met) == int(d.meets_lat.notna().sum()) and all((s[17], s[18], s[19], s[20], s[21]) == (r.zone3_m, r.zones_m, r.crossing_m, r.meets_lat, r.meets_lon) for s, r in met)
    assert np.isfinite([s[20] for s, _ in met]).all()
    patch = [(s, r) for s, r in zip(data["sites"], d.itertuples()) if r.way_out == "dry patch"]
    assert patch and all((s[23], s[24], s[25]) == (r.dry_road_km, r.beyond_m, r.beyond_crossing_m) for s, r in patch)


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_page_and_command_line_say_the_same(tmp_path):
    t = (ROOT / "docs/index.html").read_text()
    data = json.JSONDecoder().raw_decode(t[t.index("const DATA=") + 11:].replace("<\\/", "</"))[0]
    (tmp_path / "d.json").write_text(json.dumps({"ways": data["ways"], "sites": data["sites"]}))
    code = t[t.index("const PATCH="):t.index("const wayCount=")]
    js = f"const DATA=require({json.dumps(str(tmp_path / 'd.json'))}),$=()=>({{value:'10'}});{code};console.log(JSON.stringify(DATA.sites.map(wayText)))"
    (tmp_path / "x.js").write_text(js)
    got = json.loads(subprocess.run(["node", str(tmp_path / "x.js")], capture_output=True, text=True, check=True).stdout)
    want = [cli._way({"way_out": tool.way_out(r)}) for r in tables.sites().itertuples()]
    differ = [(g, w) for g, w in zip(got, want) if g != w]  # the whole sentence, with the place and the km
    assert len(got) == len(want) and not differ, (len(differ), differ[:3])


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
        f"Of the {reg['low_risk_sites']:,} sites at low risk, {stuck} have no such way out:** {low['crosses zone 3']} have to cross Flood Zone 3, and {low['crosses zone 2']} can keep out of mapped Zone 3 road but not out of Zone 2. For another {low['bridge']} it",
        f"{low['no answer']} have no answer", f"We took {a['sites']:,} sites", f"In {a['cut_off']:,} of them", row(a["check"]), row(a["own_level"]), row(later["any_zone_3_on_the_site"]), row(a["ground_100_m"]),
        f"finds {points(a)} more in a hundred than the site's own level (range {span(a)[0]} to {span(a)[1]})", f"{shown['cut_off']} were cut off. The check had flagged {shown['check']['found']} of them, and another {shown['check']['falsely_flagged']} with",
        f"{part['own_level']['found']} of {part['cut_off']} found, against {part['check']['found']}", f"{points(new['zone_3_only'])} in a hundred (range {-span(new['zone_3_only'])[0]} fewer to {span(new['zone_3_only'])[1]} more)",
        f"{metres['no crossing']['cut_off']} sites where", f"for up to 20 m of road, {p(metres['up to 20 m']['right'])} were", f"more than 100 m, {p(metres['more than 100 m']['right'])}",
    ]
    q, hand = w["low_risk_without_a_dry_way"], json.loads((ROOT / "results/metrics.json").read_text())["site_check"]
    size, patch, own, near = w["other_sizes_of_dry_network"], w["dry_patches"], w["answered_dry_but_the_site_itself_in_a_zone"], w["start_from_the_nearest_road_only"]
    n3, n30, n100 = [size[f"{k} km"]["low_risk_without_a_dry_way"] for k in (3, 30, 100)]
    pl, lost, councils = patch["at_low_risk"], later["missed_but_the_own_level_found"], r["councils_with_5_or_more_cut_off"]
    lo, hi = [round(100 * v) for v in later["check_minus_any_zone_3_range"]]
    ahead = ", ".join(f"{k.split(' City')[0].split(' District')[0].split(' Council')[0]} ({v[2]} of {v[0]} found, against {v[1]})" for k, v in ((k, councils["own_level_ahead"][k]) for k in ("Norwich City Council", "West Lindsey District Council", "Wiltshire Council")))
    assert pl["sites"] == low["dry patch"] == int(((d.way_out == "dry patch") & (lv == 0)).sum()) == pl["further_only_through_a_flood_zone"] + pl["further_depends_on_a_crossing"]
    want += [f"With 3 km, {n3} low risk sites have no dry way out. With 30 km it is {n30}, and with 100 km {n100}. So {pl['sites']} low risk sites", f"For {pl['further_only_through_a_flood_zone']} of them every way on crosses a flood zone, and for the other {pl['further_depends_on_a_crossing']} it"]
    for (name, x), start in zip(w["example_councils"].items(), ("In Runnymede {} of {} low risk sites have no dry way out", "In Somerset it is {} of {}")):
        k = x["low_risk_without_a_dry_way"]
        here = (lv == 0) & (d.council == name)
        assert (x["low_risk_sites"], k["10 km"]) == (int(here.sum()), int((here & d.way_out.isin(["crosses zone 2", "crosses zone 3"])).sum()))
        want.append(start.format(k["10 km"], x["low_risk_sites"]) + f": {k['3 km']} with 3 km, and {k['100 km']} with 100 km.")
    want += [f"goes from {n3} to {n100} if", f"{own['zone_3_on_more_than_half']} sites have a dry way out from a road at their edge", f"counted, {stuck} would be {near['low_risk_without_a_dry_way']}", f"range {-lo} fewer to {hi} more), so it", f"flags {later['any_zone_3_on_the_site']['flagged']:,} sites to the check's {a['check']['flagged']:,}"]
    want += [ahead, f"Of {councils['councils']} councils with five or more cut-off sites, the check found more in {councils['check_found_more']} and the site's own level in {councils['own_level_found_more']}", f"own level found {lost['sites']} cut-off sites that the check had missed. In {lost['site_itself_in_the_flood']} of them"]
    ten = d[(d.meets_lat == 51.86394) & (lv == 0)]
    assert len(ten) == 10 and set(ten.zones_m) == {113} and set(ten.zone3_m) == {25}  # "about 110 m of road or more", of which 30 m
    assert q["sites"] == stuck and hand["sites"] == 60 and (hand["clear"], hand["same"]) == (3, 1)
    want += [f"The {stuck} sites first meet a flood zone at {q['places_first_met']} different places", f"{q['up_to_50_m']} of the {stuck} have 50 m or less", f"And {q['island_of_3_km_or_more']} are on a dry area", f"For {hand['unclear']} we found no clear statement"]
    assert q["most_at_one_place"] == 10  # the ten in Gloucester
    edge = d[d.way_out == "border"]
    assert edge[lv[edge.index] == 0].address.str.contains("berwick", case=False).all()
    want += [f"For {low['border']}, all in Berwick-upon-Tweed, a way out may go through Scotland", f"For {len(edge)} sites, in Berwick-upon-Tweed, Shropshire and Herefordshire"]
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
    want += [f"3 km ({p(k3['found_share'])}, {k3['flagged']:,}), 30 km ({p(k30['found_share'])}, {k30['flagged']:,})", f"({p(wet['found_share'])} found, {wet['flagged']:,} flagged)"]
    want += [f"| {k} km | {x['low_risk_without_a_dry_way']} | {x['low_risk_not_known']} | {x['answers_that_change']} |" for k, x in ((k, size[f"{k} km"]) for k in (3, 30, 100))] + [f"| 10 km (used) | {stuck} | {low['bridge']} | |"]
    want += [f"{patch['sites']:,} sites have it, {pl['sites']} of them at low risk. {patch['up_to_30_km']} are on patches", f"Of the {own['sites']:,} sites with a dry way out or a dry patch, {own['more_than_a_tenth_in_zones_2_or_3']:,} are", f"{own['zone_3_on_more_than_half']} are in Zone 3 on more than half, and {own['zone_3_on_90_percent_or_more']} on 90%", f"{near['answers_that_change']} answers would change, and {stuck} would be {near['low_risk_without_a_dry_way']}"]
    want += [ahead, f"found {lost['sites']} that the check had missed. In {lost['site_itself_in_the_flood']} of them", f"{lost['answered_dry']} of the {lost['sites']} are answered dry", f"from 536 to {stuck}", f"range {lo} to {hi})"]
    k100 = later["dry_network_of_100_km"]
    want += [f"100 km ({p(k100['found_share'])}, {k100['flagged']:,})", f"{q['less_than_100_m_of_dry_road_first']} have less than 100 m of dry road before the first flood zone, {q['island_of_3_km_or_more']} are on", f"middle value is {q['median_island_km']} km", f"first meet a flood zone at {q['places_first_met']} different places. {q['up_to_20_m']} have 20 m or less", f"For {hand['unclear']} sites the result is unclear"]
    want += [f"For {patch['further_only_through_a_flood_zone']} of the {patch['sites']:,} every way on crosses a flood zone, and for {patch['further_depends_on_a_crossing']} it", f"That is so for {reg['by_answer']['border']} sites, {low['border']} of them at low risk", f"So are {r['of_which_not_known_at_the_border']} near the border"]
    assert r["left_out_no_route_answer"] == r["of_which_not_known_at_the_border"] and r["left_out_the_flood_leaves_a_way_over_the_border"] == 0
    assert not [x for x in want if x not in method]
    assert f"Of the {reg['low_risk_sites']:,} sites at low risk, {stuck} have no such way" in page and f"<b>{p(a['check']['found_share'])}</b>" in page and f"<b>{stuck}</b>" in page
    assert f"for {len(edge)} sites a way out may go over it, so their answer is not known" in page
    assert f"With 3 km, {n3} sites have no dry way out, and with 100 km {n100}. So {pl['sites']} low risk sites" in page and f"at all ({later['any_zone_3_on_the_site']['flagged']:,} sites flagged)" in page


def test_the_sixty_sites_as_they_are_today():
    ids = [int(x["entity"]) for x in csv.DictReader((ROOT / "results/site_check.csv").open(encoding="utf-8"))]
    d = tables.sites()
    n = d.way_out[d.entity.isin(ids)].value_counts()
    assert len(set(ids)) == 60 == n.sum() and (n["dry"], n["dry patch"], n["border"]) == (29, 1, 1)
    assert f"it is {n['crosses zone 2'] + n['crosses zone 3']} and {n['dry']}, one dry patch and one not known at the border" in (ROOT / "docs/METHOD.md").read_text()


def test_surface_water_stays_out_by_the_rule():
    s = json.loads((ROOT / "results/metrics.json").read_text())["ways_out"]["test"]["surface"]["all"]
    assert not (s["check"]["found"] > s["own_level"]["found"] and s["check"]["flagged"] <= s["own_level"]["flagged"])
    assert "Surface water" in (ROOT / "docs/index.html").read_text()
