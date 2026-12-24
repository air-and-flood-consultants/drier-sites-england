"""The route search on small made-up road networks whose answer can be worked out by hand. Needs the build extras."""

import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("scipy")
pytest.importorskip("geopandas")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ways_out as w  # noqa: E402

D, U, W, N = w.DRY, w.UNKNOWN, w.WET, w.NO_MAP


def network(roads, out_km=1):
    """roads: (from, to, [class of each 10 m step])."""
    n = np.array([len(k) for _, _, k in roads])
    r = {"a": np.array([a for a, _, _ in roads], np.uint64), "b": np.array([b for _, b, _ in roads], np.uint64), "step": np.full(len(roads), 10.0), "link": np.repeat(np.arange(len(roads)), n)}
    return w.Network(r, np.concatenate([np.array(k, np.uint8) for _, _, k in roads]), out_km), np.cumsum(n) - n


def leave(net, *steps):
    return w.best(net, [np.array(steps)]).iloc[0]


BIG = (1, 2, [D] * 200)  # 2 km of dry road, enough to count as out here


def test_on_the_main_dry_network():
    net, _ = network([BIG])
    a = leave(net, 50)
    assert (a.dry, a.unknown, a.flooded, a.meets) == (0, 0, 0, -1)


def test_a_dry_island_has_to_cross():
    net, at = network([BIG, (2, 3, [W] * 7), (3, 4, [D] * 20)])
    a = leave(net, at[2] + 10)
    assert a.around == 200  # the island has 200 m of dry road
    assert a.flooded == 70 and a.unknown == 0 and a.meets == at[1] + 6  # it meets the water at the far end of road 2 to 3


def test_a_longer_dry_way_beats_a_short_wet_one():
    net, at = network([BIG, (2, 3, [W] * 1), (3, 4, [D] * 20), (4, 1, [U] * 2 + [D] * 5)])
    a = leave(net, at[2] + 1)
    assert a.flooded == 0 and a.unknown == 20 and a.meets == at[3]


def test_two_roads_between_the_same_points():
    net, at = network([BIG, (2, 3, [W] * 30), (3, 2, [W] * 4), (3, 4, [D] * 9)])
    assert leave(net, at[3]).flooded == 40


def test_start_inside_the_water_counts_from_the_gate():
    net, at = network([(1, 2, [D] * 200 + [W] * 10)])
    a = leave(net, 204)
    assert a.flooded == pytest.approx(45) and a.meets == 204
    assert leave(net, 204, 201).flooded == pytest.approx(15)  # the best of the roads at the site counts


def test_no_way_at_all_and_no_map():
    net, at = network([BIG, (8, 9, [D] * 5), (2, 7, [N] * 3), (7, 6, [D] * 5)])
    assert np.isnan(leave(net, at[1]).flooded) and np.isnan(leave(net, at[3]).flooded)
    assert np.isnan(w.best(net, [np.empty(0, int)]).flooded[0])


def test_a_patch_is_told_apart():
    """2 km of dry road is out, but every way on from it is flooded, so with a larger size it is not."""
    net, at = network([BIG, (2, 3, [W] * 6), (3, 4, [D] * 900)])
    near, far = w.best(net, [np.array([50])]), w.best(net.at(5), [np.array([50])])
    assert near.flooded[0] == 0 and far.flooded[0] == 60 and net.around[net.piece[50]] == 2000
    assert w.answer(near, near, far).tolist() == ["dry patch"] and w.answer(near, near).tolist() == ["dry"]
    assert w.best(net, [np.array([50])]).equals(near)  # another size leaves the first as it was


def test_the_place_is_the_first_zone_or_crossing_on_the_way():
    """A site on a river crossing, with dry road and then flooded road after it: the way meets a zone at the crossing, not further on."""
    net, at = network([BIG, (2, 3, [W] * 3), (3, 4, [D] * 30), (4, 5, [U] * 4), (5, 6, [D] * 6)])
    on_it, before_it = leave(net, at[3] + 1), leave(net, at[4] + 2)
    assert on_it.meets == at[3] + 1 and on_it.around == 0 and on_it.flooded == 30
    assert before_it.meets == at[3] + 3 and before_it.around == 60 and before_it.unknown == 40


def test_a_way_over_the_border_is_not_known(tmp_path):
    """A dry island in England whose only dry way on is a road in Scotland: neither closed in nor dry."""
    n = np.array([200, 7, 20])
    m = int(n.sum())
    r = {"a": np.array([1, 2, 3], np.uint64), "b": np.array([2, 3, 4], np.uint64), "step": np.full(3, 10.0), "link": np.repeat(np.arange(3), n).astype("i4"), "x": np.zeros(m, "f4"), "y": np.zeros(m, "f4"),
         "crossing": np.zeros(m, bool), "zone": np.repeat(np.array([0, 1, 0], np.uint8), n), "surface": np.zeros(m, np.uint8)}
    start = [np.array([210]), np.array([50])]

    def both_answers(ends):
        np.savez(tmp_path / "roads_abroad.npz", x=np.zeros(1, "f4"), y=np.zeros(1, "f4"), a=np.array([ends[0]], np.uint64), b=np.array([ends[1]], np.uint64), step=np.array([5000], "f4"))
        got = []
        for q in (r, w.with_abroad(r, tmp_path)):
            z3 = w.best(w.Network(q, w.river_kinds(q, (1,)), 1), start)
            got.append(w.answer(z3, z3))
        return got

    home, both = both_answers((4, 9))
    assert home.tolist() == ["crosses zone 3", "dry"] and w.settle(home, both).tolist() == ["border", "dry"]
    assert w.settle(*both_answers((7, 8))).tolist() == ["crosses zone 3", "dry"]  # a road that does not join changes nothing


def test_words():
    import pandas as pd
    f = lambda flooded, unknown: pd.DataFrame({"flooded": flooded, "unknown": unknown})  # noqa: E731
    a = w.answer(f([0, 0, 0, 5, 0, np.nan], [0, 0, 0, 0, 9, 0]), f([0, 8, 0, 9, 3, np.nan], [0, 0, 7, 0, 0, 0]))
    # the fifth crosses Zone 2 for certain, so it is not "not known" because of a bridge in Zone 3
    assert a.tolist() == ["dry", "crosses zone 2", "bridge", "crosses zone 3", "crosses zone 2", "no answer"]
