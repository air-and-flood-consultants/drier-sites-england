"""What the register holds, and whether anything can say which sites come forward.  Writes results/metrics.json.

    python scripts/evaluate.py --raw <folder> [--train-only]

The split was fixed before any score was seen: trained on sites first listed up to 2017, tested on those first listed in 2021 and 2022.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import KFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from drier_sites import tables
from drier_sites.tool import level

ROOT = Path(__file__).resolve().parents[1]
YEARS = 3
SHRINK = 20  # a council's own rate counts fully only with many sites: (permits + SHRINK * national) / (sites + SHRINK)
RNG = np.random.default_rng(20261223)


def register():
    """How many of today's sites are at each level of mapped risk, and which of the low ones look free."""
    d, old = tables.sites(), tables.about()["old_permission_before"]
    lv, asked = level(d.high, d.medium), d.permitted.astype(bool)
    low = lv == 0
    return {
        "sites": len(d), "councils": int(d.council.nunique()), "high_share": round(float((lv == 2).mean()), 3), "medium_share": round(float((lv == 1).mean()), 3), "low_share": round(float(low.mean()), 3),
        "low_without_permission": int((low & ~asked).sum()), "low_with_old_permission": int((low & asked & (d.permission_date.fillna("9999") < old)).sum()),
        "zone3_share": round(float((d.zone3 > 0.1).mean()), 3), "surface_share": round(float((d.surface_high + d.surface_medium > 0.1).mean()), 3),
    }


def cohort(d):
    """Sites that had no permission when they were first listed, and whether they got one within three years."""
    already = d.permission_date <= d.first_listed
    unknown = d.permitted & d.permission_date.isna()
    c = d[d.first_listed.notna() & ~already & ~unknown & (d.first_listed >= "2016-06-01")].drop_duplicates(["council", "e", "n", "address"]).copy()
    c["got"] = ((c.permission_date - c.first_listed).dt.days <= YEARS * 365.25).astype(int)
    return c


def table(c, rate, national):
    x = pd.DataFrame(index=c.index)
    x["log_ha"] = np.log(c.hectares.fillna(c.hectares.median()).clip(0.01, 100))
    x["log_homes"] = np.log1p(c.homes.fillna(0).clip(0, 3000))
    x["homes_missing"] = c.homes.isna().astype(int)
    x["density"] = x.log_homes - x.log_ha
    for o in ("private", "public", "mixed"):
        x[f"owner_{o}"] = (c.owner == o).astype(int)
    x["zone3"], x["zone2"] = c.zone3, c.zone2
    x["surface"] = c.surface_high + c.surface_medium
    x["council_rate"] = c.council.map(rate).fillna(national)
    x["north"], x["east"] = c.n / 1e5, c.e / 1e5
    return x


def rates(c):
    national = c.got.mean()
    g = c.groupby("council").got.agg(["sum", "size"])
    return ((g["sum"] + SHRINK * national) / (g["size"] + SHRINK)).to_dict(), national


def own_rate_inside(c):
    """The council's rate for a training site, from the other half of that council's sites, so that no site helps to describe itself."""
    national = c.got.mean()
    half = pd.Series(np.random.default_rng(1).integers(0, 2, len(c)), index=c.index)
    out = pd.Series(national, index=c.index)
    for h in (0, 1):
        r, _ = rates(c[half != h])
        out[half == h] = c.council[half == h].map(r).fillna(national)
    return out


def models():
    return {
        "logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
        "trees": HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=120, min_samples_leaf=80, l2_regularization=5, random_state=0),
    }


def score(tr, te, kind):
    """Brier scores of the three methods on the sites in te."""
    rate, national = rates(tr)
    x = table(tr, rate, national)
    x["council_rate"] = own_rate_inside(tr)
    y = te.got.to_numpy()
    p = {"national": np.full(len(te), national), "council": te.council.map(rate).fillna(national).to_numpy(), "model": models()[kind].fit(x, tr.got).predict_proba(table(te, rate, national))[:, 1]}
    return {"sites": len(te), **{k: round(float(((v - y) ** 2).mean()), 3) for k, v in p.items()}}


def other_splits(c, kind):
    """Added after the first test was seen, in a check before publication: is the answer the same for other years, and for sites left out at random?"""
    c = c[c.first_listed + pd.Timedelta(days=int(YEARS * 365.25)) <= tables.about()["register_date"]]
    year, out = c.first_listed.dt.year, {}
    for y in (2021, 2022, 2023):  # here every site used for fitting had its three years before the test year began
        out[f"listed in {y}"] = score(c[year <= y - 4], c[year == y], kind)
    parts = [score(c.iloc[i], c.iloc[j], kind) for i, j in KFold(5, shuffle=True, random_state=0).split(c)]
    out["a fifth at random, five times"] = {"sites": len(c), **{k: round(float(np.average([p[k] for p in parts], weights=[p["sites"] for p in parts])), 3) for k in ("national", "council", "model")}}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--train-only", action="store_true")
    a = ap.parse_args()
    c = cohort(pd.read_pickle(a.raw / "planning/register_all.pkl"))
    year = c.first_listed.dt.year
    tr, te = c[year <= 2017], c[year.isin([2021, 2022])]
    rate, national = rates(tr)
    x = table(tr, rate, national)
    x["council_rate"] = own_rate_inside(tr)
    # which kind of model: by leaving a fifth of the training sites out, five times
    cv = {}
    for name in models():
        p = np.zeros(len(tr))
        for i, j in KFold(5, shuffle=True, random_state=0).split(x):
            r_, n_ = rates(tr.iloc[i])
            xi, xj = table(tr.iloc[i], r_, n_), table(tr.iloc[j], r_, n_)
            xi["council_rate"] = own_rate_inside(tr.iloc[i])
            p[j] = models()[name].fit(xi, tr.got.iloc[i]).predict_proba(xj)[:, 1]
        cv[name] = float(((p - tr.got) ** 2).mean())
    p = np.zeros(len(tr))
    for i, j in KFold(5, shuffle=True, random_state=0).split(x):
        r_, n_ = rates(tr.iloc[i])
        p[j] = tr.council.iloc[j].map(r_).fillna(n_)
    cv["council's own rate"] = float(((p - tr.got) ** 2).mean())
    cv["one national rate"] = float(((national - tr.got) ** 2).mean())
    print(len(tr), "training sites,", round(national, 3), "got permission;", {k: round(v, 4) for k, v in cv.items()})
    if a.train_only:
        return
    best = min(models(), key=cv.get)
    m = models()[best].fit(x, tr.got)
    xt = table(te, rate, national)
    y = te.got.to_numpy()
    guess = {"national": np.full(len(te), national), "council": te.council.map(rate).fillna(national).to_numpy(), "model": m.predict_proba(xt)[:, 1]}
    loss = {k: (v - y) ** 2 for k, v in guess.items()}
    names = te.council.to_numpy()
    groups = {k: np.flatnonzero(names == k) for k in np.unique(names)}
    gains = {"model_vs_council": [], "model_vs_national": [], "council_vs_national": []}
    keys = list(groups)
    for _ in range(3000):
        i = np.concatenate([groups[keys[k]] for k in RNG.integers(0, len(keys), len(keys))])
        for g in gains:
            p, q = g.split("_vs_")
            gains[g].append(1 - loss[p][i].mean() / loss[q][i].mean())
    top = np.argsort(-guess["model"])[: len(te) // 4]
    res = {
        "train_sites": len(tr), "test_sites": len(te), "test_councils": len(keys), "train_share": round(float(national), 3), "test_share": round(float(y.mean()), 3), "kind": best,
        "brier": {k: round(float(v.mean()), 4) for k, v in loss.items()},
        **{g: {"better_by": round(float(1 - loss[g.split("_vs_")[0]].mean() / loss[g.split("_vs_")[1]].mean()), 3), "range": [round(float(v), 3) for v in np.quantile(s, [0.025, 0.975])]} for g, s in gains.items()},
        "share_in_top_quarter": round(float(y[top].mean()), 3), "expected_in_test": round(float(guess["model"].mean()), 3),
        "by_owner": {o: {"sites": int((c.owner == o).sum()), "got": round(float(c.got[c.owner == o].mean()), 3)} for o in ("private", "public", "mixed", "not known")},
    }
    f = ROOT / "results/metrics.json"
    old = json.loads(f.read_text()) if f.exists() else {}
    f.write_text(json.dumps(old | {"register": register(), "permission": res, "other_splits_added_later": other_splits(c, best)}, indent=1))
    print(f.read_text())


if __name__ == "__main__":
    main()
