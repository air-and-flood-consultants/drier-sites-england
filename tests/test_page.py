"""The page finds the same sites as the tool, and the README gives the numbers in results/metrics.json."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from drier_sites import tables, tool

ROOT = Path(__file__).resolve().parents[1]


def page_data():
    t = (ROOT / "docs/index.html").read_text()
    a = t.index("const DATA=") + len("const DATA=")
    return json.JSONDecoder().raw_decode(t[a:].replace("<\\/", "</"))[0]


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_page_and_tool_agree(tmp_path):
    data = page_data()
    (tmp_path / "sites.json").write_text(json.dumps(data["sites"]))
    asked = [("CB1 2AB", 5, 10, "high", 0.1), ("CB1 2AB", 12, 40, "medium", 0.1), ("M1 1AA", 3, 1, "high", 0.25), ("HU1 1AA", 6, 5, "high", 0.0)]
    js = f"const {{search}}=require({json.dumps(str(ROOT / 'scripts/search.js'))}),S=require({json.dumps(str(tmp_path / 'sites.json'))});console.log(JSON.stringify({json.dumps([[data['sectors'][p.rsplit(' ', 1)[0] + ' ' + p.rsplit(' ', 1)[1][0]], k, h, 2 if o == 'high' else 1, x] for p, k, h, o, x in asked])}.map(q=>{{const r=search(S,{{lat:q[0][0],lon:q[0][1],km:q[1]}},q[2],q[3],q[4]);return [r.good.length,r.out.length,r.small.length,r.same.map(x=>S[x.i][15])]}})))"
    got = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    for (p, k, h, o, x), (good, out, small, same) in zip(asked, got):
        r = tool.search(p, k, homes=h, own_risk=o, limit=x, most=10**6)
        assert (good, out, small) == (r["candidates_found"], len(r["ruled_out"]), r["smaller_sites_at_lower_risk"]["sites"])
        assert sorted(same) == sorted(s["register_reference"] or "" for s in r["same_level_compare_by_hand"])


def test_page_knows_where_england_ends():
    data = page_data()
    assert data["outside"] == tool.OUTSIDE and data["england"] == [r.tolist() for r in tables.england()]


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_page_and_tool_agree_on_england(tmp_path):
    t = (ROOT / "docs/index.html").read_text()
    (tmp_path / "e.json").write_text(json.dumps(page_data()["england"]))
    at = [(49.9 + i * 0.31, -6.4 + j * 0.43) for i in range(20) for j in range(20)]
    code = t[t.index("const inEngland="):t.index("let abroad=")]
    (tmp_path / "x.js").write_text(f"const DATA={{england:require({json.dumps(str(tmp_path / 'e.json'))})}};{code};console.log(JSON.stringify({json.dumps(at)}.map(p=>inEngland(p[0],p[1]))))")
    got = json.loads(subprocess.run(["node", str(tmp_path / "x.js")], capture_output=True, text=True, check=True).stdout)
    assert got == [tool.in_england(*p) for p in at] and 50 < sum(got) < 350


def test_readme_numbers():
    m, text = json.loads((ROOT / "results/metrics.json").read_text()), (ROOT / "README.md").read_text()
    a, d = tables.about()["reports"], tables.sites()
    want = [f"{len(d):,}", f"{a['sites']} entries, of which {a['on_register']} were", f"{m['register']['high_share']:.0%}", f"{m['permission']['test_sites']:,}"]
    want += [f"{m['permission']['brier'][k]:.3f}" for k in ("national", "council", "model")]
    missing = [w for w in want if w not in text]
    assert not missing, missing


def test_public_text():
    for f in [*ROOT.glob("*.md"), *(ROOT / "docs").glob("*.md"), *(ROOT / "src").rglob("*.py")]:
        t = f.read_text()
        assert "\u2014" not in t and "\u2013" not in t, f
        assert not re.search(r"[\w.]+@[\w.]+\.(com|net|uk)", t), f


def test_report_counts():
    pd = pytest.importorskip("pandas")
    a, r, m = tables.about()["reports"], pd.read_csv(ROOT / "results/reports.csv"), pd.read_csv(ROOT / "results/report_matches.csv")
    whole = r[r.whole_list_read == "yes"]
    assert (a["read"], a["reports"], a["sites"], a["on_register"], a["accepted"]) == (len(r), len(whole), whole.entries_read.sum(), whole.on_a_register.sum(), whole.accepted.sum())
    assert len(m) == a["on_register"] and set(m.report) <= set(whole.report_id) and r.entries_read[r.whole_list_read == "no"].isna().all()


def test_map_label_wraps():
    """Leaflet keeps a label on one line, and the way out is too long for that: it ran off the map."""
    t = (ROOT / "docs/index.html").read_text()
    assert t.index("leaflet.css") < t.index(".leaflet-tooltip{white-space:normal;width:max-content;max-width:")


def test_page_warns_above_the_list():
    t = (ROOT / "docs/index.html").read_text()
    assert t.index("not sites found to be reasonably available") < t.index('id="list"') < t.index('id="csv"')
    assert page_data()["note"] == tool.row_note()
