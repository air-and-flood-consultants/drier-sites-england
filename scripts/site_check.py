"""The check by hand: 60 sites against what councils and site reports say about their access. Adds "site_check" to results/metrics.json.

    python scripts/site_check.py --draw <file>     writes the 60 sites in mixed order, without the tool's answer
    python scripts/site_check.py                   compares results/site_check.csv with the tool

Drawn at random from sites with 20 homes or more, because small ones rarely have a published report: 30 that had to cross a flood zone by the tool's
answers when they were drawn, and 30 with a dry way out although Zone 2 or 3 lies on the site (the others would be too easy). A few answers have changed
since, so --draw gives other sites now. The 60 that were checked are in results/site_check.csv.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from drier_sites import tables

ROOT = Path(__file__).resolve().parents[1]


def draw() -> pd.DataFrame:
    d = tables.sites()
    d = d[(d.homes >= 20) & d.address.notna()]
    yes = d[d.way_out.isin(["crosses zone 2", "crosses zone 3"])].sample(30, random_state=20261223)
    no = d[(d.way_out == "dry") & (d.zone3 + d.zone2 > 0)].sample(30, random_state=20261223)
    return pd.concat([yes, no]).sample(frac=1, random_state=7)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--draw", type=Path)
    a = ap.parse_args()
    if a.draw:
        draw()[["entity", "council", "address", "homes", "hectares", "lat", "lon"]].to_csv(a.draw, index=False)
        return
    c = pd.read_csv(ROOT / "results/site_check.csv").merge(tables.sites()[["entity", "way_out"]], on="entity", validate="1:1")
    c["tool"] = c.way_out.map({"dry": "dry"}).fillna("flooded")
    clear = c[c.access.isin(["dry", "flooded"])]
    out = {"sites": len(c), "unclear": int((c.access == "unclear").sum()), "clear": len(clear), "same": int((clear.access == clear.tool).sum()),
           "flagged": {"clear": int((clear.tool == "flooded").sum()), "same": int(((clear.tool == "flooded") & (clear.access == "flooded")).sum())},
           "not_flagged": {"clear": int((clear.tool == "dry").sum()), "same": int(((clear.tool == "dry") & (clear.access == "dry")).sum())}}
    f = ROOT / "results/metrics.json"
    f.write_text(json.dumps(json.loads(f.read_text()) | {"site_check": out}, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
