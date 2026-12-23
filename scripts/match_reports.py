"""How many of the sites in published sequential tests are on the brownfield registers?  Writes a list to check by eye.

    python scripts/match_reports.py --raw <folder> --sites sites.csv --reports reports.csv --out matches.csv

A site matches when the same council's register has the same postcode with a similar address, or a very similar address.
"""

from __future__ import annotations

import argparse
import difflib
import re
from pathlib import Path

import pandas as pd

from build_data import read

POST = re.compile(r"\b([A-Z]{1,2}\d[A-Z\d]?)\s*(\d[A-Z]{2})\b")
DULL = set("land at the of to rear adjacent adj off and road street lane avenue close drive site former former north south east west side on in between near plot kent".split())
COUNCIL = {"Windsor and Maidenhead": "Windsor", "Bexley (London)": "Bexley", "Southwark (London)": "Southwark"}


def words(s):
    return [w for w in re.sub(r"[^a-z0-9 ]", " ", str(s).lower()).split()]


def key(s):
    return {w for w in words(s) if w not in DULL}


def score(a, b):
    """Share of the telling words of the shorter address found in the other, and overall likeness."""
    ka, kb = key(a), key(b)
    if not ka or not kb:
        return 0.0
    small = min(ka, kb, key=len)
    share = len(ka & kb) / len(small) if len(small) > 1 else 0
    return 0.6 * share + 0.4 * difflib.SequenceMatcher(None, " ".join(words(a)), " ".join(words(b))).ratio()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for x in ("raw", "sites", "reports", "out"):
        ap.add_argument(f"--{x}", type=Path, required=True)
    a = ap.parse_args()
    reg = read(a.raw / "planning")
    reg["pc"] = reg.address.str.upper().str.extract(POST.pattern).fillna("").agg("".join, axis=1)
    sites, reports = pd.read_csv(a.sites), pd.read_csv(a.reports).set_index("report_id")
    out = []
    for _, s in sites.iterrows():
        c = reports.council[s.report_id]
        r = reg[reg.council.fillna("").str.contains(COUNCIL.get(c, c), case=False)]
        pc = re.sub(r"\s", "", str(s.postcode).upper()) if isinstance(s.postcode, str) else ""
        best = None
        for _, x in r.iterrows():
            v = score(s.site_name_or_address, x.address) + (0.25 if pc and pc == x.pc else 0)
            if best is None or v > best[0]:
                best = (v, x.address, x.reference, x["end-date"], x["start-date"])
        out.append([s.report_id, s.site_name_or_address, s.reference, s.postcode, *(best or (0, "", "", "", "")), len(r)])
    d = pd.DataFrame(out, columns="report site reference postcode score register_address register_reference ended listed on_register".split())
    d.to_csv(a.out, index=False)
    print(d.groupby("report").agg(sites=("site", "size"), register=("on_register", "first"), likely=("score", lambda v: (v >= 0.75).sum()), maybe=("score", lambda v: ((v >= 0.55) & (v < 0.75)).sum())).to_string())
    print(d[d.score >= 0.55].sort_values("score", ascending=False)[["report", "site", "postcode", "score", "register_address", "ended"]].to_string(max_colwidth=62))


if __name__ == "__main__":
    main()
