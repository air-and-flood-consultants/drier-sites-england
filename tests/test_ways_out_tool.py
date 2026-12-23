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
        assert f"{int(r.zone3_m)} m of road" in text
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
