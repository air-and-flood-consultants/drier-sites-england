import csv

import numpy as np
import pytest

from drier_sites import cli, tables, tool


def test_levels():
    assert tool.level([0.5, 0.05, 0.05, 0.0], [0.0, 0.5, 0.04, 0.0]).tolist() == [2, 1, 0, 0]
    assert tool.level([0.05], [0.0], limit=0.0).tolist() == [2]
    assert tool.level([0.1], [0.0]).tolist() == [0]  # exactly the allowed share is allowed


def test_table_is_sound():
    d = tables.sites()
    s = d[["zone3", "zone2", "surface_high", "surface_medium", "surface_low", "high", "medium"]]
    assert s.notna().all().all() and (s >= 0).all().all() and (s <= 1).all().all()
    # one scale for all sources: never less than either source alone, never more than both together
    hi = d.surface_high + d.surface_medium
    assert (d.high >= np.maximum(d.zone3, hi) - 0.003).all() and (d.high <= d.zone3 + hi + 0.003).all()
    assert (d.high + d.medium <= 1.003).all()
    assert not d.duplicated(["e", "n", "address"]).any()
    assert d.lat.between(49.8, 55.9).all() and d.lon.between(-6.5, 1.9).all()


@pytest.mark.parametrize("own,allowed", [("high", {"low", "medium"}), ("medium", {"low"})])
def test_every_candidate_fits_and_every_other_site_has_a_reason(own, allowed):
    r = tool.search("CB1 2AB", 8, homes=12, own_risk=own, most=10**6)
    assert r["candidates_found"] == len(r["candidates"]) > 0
    assert r["candidates_found"] + r["same_level_found"] + len(r["ruled_out"]) == r["register_sites_in_the_area"]
    assert {c["mapped_flood_risk"] for c in r["same_level_compare_by_hand"]} == {own}
    share = [sum(c["share_of_site"][k] for k in ("flood_zone_3",)) for c in r["same_level_compare_by_hand"]]
    assert own == "medium" or share[0] <= share[-1]
    for c in r["candidates"]:
        assert c["mapped_flood_risk"] in allowed and (c["homes"] in (None, 0) or c["homes"] >= 12) and c["km_away"] <= 8
    assert all(x["reasons"] for x in r["ruled_out"])
    keys = [("low", "medium", "high").index(c["mapped_flood_risk"]) for c in r["candidates"]]
    assert keys == sorted(keys)


def test_a_stricter_search_never_finds_more():
    n = [tool.search("CB1 2AB", 5, homes=h)["candidates_found"] for h in (1, 10, 50, 500)]
    assert n == sorted(n, reverse=True)
    n = [tool.search("CB1 2AB", 5, homes=5, limit=x)["candidates_found"] for x in (0.5, 0.25, 0.1, 0)]
    assert n == sorted(n, reverse=True)


def test_council_and_place_together():
    both = tool.search("CB1 2AB", 8, ["Cambridge City"], most=10**6)
    assert {c["council"] for c in both["candidates"]} == {"Cambridge City Council"}


def test_smaller_sites():
    r = tool.search(councils=["Stockport"], homes=100)
    t = r["smaller_sites_at_lower_risk"]
    assert t["sites"] > 0 and all(0 < e["homes"] < 100 and e["mapped_flood_risk"] != "high" for e in t["examples"])


def test_council_ranking():
    r = tool.council("Bexley")
    assert sum(v["sites"] for v in r["by_risk"].values()) == r["register_sites"] == len(r["sites"])
    k = [("low", "medium", "high").index(s["mapped_flood_risk"]) for s in r["sites"]]
    assert k == sorted(k)


@pytest.mark.parametrize("bad", ["ZZ99 9ZZ", "56.5, -3.2", "Atlantis"])
def test_unknown_place(bad):
    with pytest.raises(tool.NotFound):
        tool.search(bad)


def test_no_site_in_the_sea():
    d = tables.sites()
    d = d[d.council.isin(["Somerset Council", "Cumberland Council"])]
    assert len(d) > 200 and (d.lon > -3.9).all() and (d.lat[d.council == "Somerset Council"] < 51.4).all()


def test_wrong_questions():
    with pytest.raises(ValueError):
        tool.search("CB1 2AB", own_risk="low")
    with pytest.raises(ValueError):
        tool.search()
    with pytest.raises(tool.NotFound):
        tool.council("Nowhere")
    with pytest.raises(tool.NotFound, match="several"):
        tool.council("Cheshire")


def test_every_council_can_be_chosen_by_its_name():
    known = sorted(tables.sites().council.dropna().unique())
    assert len(known) > 300 and tool._councils(known) == known
    assert tool._councils([k.upper() for k in known]) == known and tool._councils([f" {k.lower()} " for k in known]) == known
    short = {"York": "City of York Council", "Somerset": "Somerset Council", "North Somerset": "North Somerset Council", "City of London": "City of London Corporation", "Wyre": "Wyre Borough Council", "New Forest": "New Forest District Council"}
    assert {k: tool._councils([k])[0] for k in short} == short
    assert tool.council("Somerset Council")["council"] == "Somerset Council"
    assert set(c["council"] for c in tool.search(councils=["City of York Council"])["candidates"]) == {"City of York Council"}
    for wide in ("London", "Cheshire"):
        with pytest.raises(tool.NotFound, match="several"):
            tool._councils([wide])
    for none in ("", "council", "the", "Borough", " borough "):  # King's Lynn starts with "Borough Council of"
        with pytest.raises(tool.NotFound, match="No council"):
            tool._councils([none])


def test_a_point_outside_england_says_so(tmp_path, capsys):
    s, p = tables.sites(), tables.sectors()
    assert all(tool.in_england(*x) for x in zip(s.lat, s.lon)) and all(tool.in_england(*x) for x in zip(p.lat, p.lon))
    for name, at in {"Cardiff": (51.48, -3.18), "Chepstow": (51.642, -2.675), "Wrexham": (53.046, -2.993), "Eyemouth": (55.871, -2.090), "the North Sea": (54.0, 1.0), "the Irish Sea": (54.0, -4.0)}.items():
        assert not tool.in_england(*at), name
    for name, at in {"Berwick": (55.769, -2.005), "Carlisle": (54.895, -2.934), "Chester": (53.19, -2.89), "Ryde": (50.73, -1.16), "St Mary's, Scilly": (49.915, -6.31), "Lowestoft": (52.48, 1.75), "Kielder": (55.234, -2.58)}.items():
        assert tool.in_england(*at), name
    f = tmp_path / "x.csv"
    assert cli.main(["search", "51.48, -3.18", "--csv", str(f)]) == 0
    assert tool.OUTSIDE in capsys.readouterr().out and next(csv.DictReader(f.open(encoding="utf-8-sig")))["note"].startswith(tool.OUTSIDE)
    assert tool.search("51.642, -2.675", 15)["register_sites_in_the_area"] > 0  # a circle around Chepstow reaches into England
    assert tool.search("51.642, -2.675", 15)["area_of_search"]["outside_england"] == tool.OUTSIDE
    assert tool.search("CB1 2AB", 2)["area_of_search"]["outside_england"] is None and tool.search(councils=["Bexley"])["area_of_search"]["outside_england"] is None


def test_never_called_available():
    note = tool.search("CB1 2AB")["note"]
    assert "not sites found to be reasonably available" in note


def test_csv_holds_every_site_and_no_formula(tmp_path):
    f = tmp_path / "x.csv"
    assert cli.main(["search", "CB1 2AB", "--km", "4", "--homes", "10", "--csv", str(f)]) == 0
    rows = list(csv.DictReader(f.open(encoding="utf-8-sig")))
    r = tool.search("CB1 2AB", 4, homes=10)
    assert len(rows) == r["register_sites_in_the_area"] and {x["result"] for x in rows} == {"candidate", "same level: compare", "ruled out"}
    assert all("not found to be reasonably available" in x["note"] and "2026" in x["note"] for x in rows)
    cli._write(tmp_path / "y.csv", [{"address": "=HYPERLINK(1)", "lon": -1.5}])
    line = (tmp_path / "y.csv").read_text(encoding="utf-8-sig").splitlines()[1]
    assert line == "'=HYPERLINK(1),-1.5"
    assert cli.main(["council", "Bexley", "--csv", str(f)]) == 0 and "'" not in {v for x in csv.DictReader(f.open(encoding="utf-8-sig")) for v in x.values()}
    assert cli.main(["search", "51.48, -3.18", "--csv", str(f)]) == 0
    rows = list(csv.DictReader(f.open(encoding="utf-8-sig")))
    assert len(rows) == 1 and rows[0]["result"].startswith("no register sites") and "most possible sites" in rows[0]["note"]


def test_postcode_district_is_refused():
    for t in ("PE13", "cb21", "M1"):
        with pytest.raises(tool.NotFound, match="whole postcode"):
            tool.locate(t)
    assert tool.locate("PE133AB") == tool.locate("PE13 3AB") != tool.locate("PE1 3AB")


def test_assistant_gets_the_reason():
    pytest.importorskip("mcp")
    from mcp.server.mcpserver.exceptions import ToolError

    from drier_sites import mcp_server
    with pytest.raises(ToolError, match="No council called"):
        mcp_server.rank_council_register("Atlantis")


@pytest.mark.parametrize("place,km", [("51.48, -3.18", 5), ("55.0, -2.0", 0.1)])
def test_no_sites_at_all(place, km, capsys):
    r = tool.search(place, km)
    assert r["register_sites_in_the_area"] == r["candidates_found"] == 0 and r["candidates"] == []
    assert "does not show that there is no drier site" in r["note"]
    assert cli.main(["search", place, "--km", str(km)]) == 0 and "0 register sites" in capsys.readouterr().out


def test_unknown_homes_are_counted():
    r = tool.search(councils=["Westminster"], homes=500, most=10**6)
    assert r["of_which_without_a_number_of_homes"] == sum(not c["homes"] for c in r["candidates"]) > 0


def test_centre_is_told():
    assert tool.search("CB1 2AB", 2)["area_of_search"]["centre"]["exact"] is False
    assert tool.search("52.2, 0.13", 2)["area_of_search"]["centre"] == {"lat": 52.2, "lon": 0.13, "exact": True}
