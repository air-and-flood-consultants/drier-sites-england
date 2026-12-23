"""The small tables in data/: the register sites with their flood shares, their ways out, and the postcode sectors."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import pandas as pd


def _data() -> Path:
    here = Path(__file__).resolve().parent
    return here / "data" if (here / "data").is_dir() else here.parents[1] / "data"


@lru_cache(maxsize=1)
def sites() -> pd.DataFrame:
    """Every live entry on a brownfield land register, with the share of the site in each flood class and the walking way out."""
    d = pd.read_csv(_data() / "sites.csv.gz", dtype={"reference": str}, keep_default_na=True)
    return d.merge(pd.read_csv(_data() / "ways_out.csv.gz", dtype={"meets_road": str}), on="entity", how="left", validate="1:1")


@lru_cache(maxsize=1)
def sectors() -> pd.DataFrame:
    """The middle of each postcode sector in England, for example "DA5 3"."""
    return pd.read_csv(_data() / "sectors.csv.gz").set_index("sector")


@lru_cache(maxsize=1)
def about() -> dict:
    """Dates of the data and the few test results the tool quotes."""
    return json.loads((_data() / "about.json").read_text())
