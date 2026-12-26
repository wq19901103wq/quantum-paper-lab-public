"""Guard the two vertical scales, strict ordering, and the 120-bit membership partition."""
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from yan_scale import HERE, above_matching, compare, summarize
from yan_scale_overlap import contributions, keys, membership


def test_distance_specific_axis_and_samples():
    rows = compare(500000, [2.54, 2.55, 2.61], 1.358, 5)
    assert [r['paper_pct'] for r in rows] == pytest.approx(
        [2.56789437, 2.46200841, 2.65202381, 1.36999767])
    assert rows[0]['tolerance_pp'] == pytest.approx(.328453, abs=1e-6)
    assert rows[0]['within'] and rows[-1]['within']
    assert not compare(100000, [8.928]*3, 1.358, 5)[0]['within']
    with pytest.raises(ValueError, match='different data'):
        summarize(HERE, distance=5)


def test_both_inequalities_are_strict():
    for change in [-1, 0, 1]:
        for relative in [-1, 0, 1]:
            pair = {'500k_minus_100k': {'error_count_delta': change},
                    '500k_minus_mwpm': {'error_count_delta': relative}}
            assert above_matching(pair) == (change < 0 < relative)


def test_non_nested_training_sets_keep_high_bits_and_group_denominator():
    x = np.zeros((5, 120), dtype=bool)
    x[1, 119] = x[2, 63] = x[3, 24] = x[4, 119] = True
    k = keys(x)
    group = membership(k, {k[1], k[3]}, {k[2], k[3]})
    assert group.tolist() == [0, 1, 2, 3, 1]
    a = np.tile([1, 0, 0, 1, 0], (3, 1))
    b = np.tile([0, 1, 0, 1, 0], (3, 1))
    b[0, 1] = 0
    rows = contributions(group, [a, b], np.zeros(5))
    assert rows['neither']['reduction_pp'] == 20
    assert rows['only_100k']['reduction_pp'] == pytest.approx(-200/15)
    assert sum(r['reduction_pp'] for r in rows.values()) == pytest.approx(100/15)
