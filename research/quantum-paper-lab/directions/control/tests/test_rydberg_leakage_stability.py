"""稳定性结论须按种子配对，保留门效果退步和泄漏失败。"""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from run_rydberg_leakage_stability import paired_results


def test_pairing_order_and_failures():
    """打乱存储顺序不改变配对；泄漏下降但 F 超容差仍是失败。"""
    records = []
    for seed, changed_f, changed_l in [(2, .98, .01), (3, .97, .01), (4, .98, .03)]:
        for weight, f, leakage in [(0, .98, .02), (10, changed_f, changed_l)]:
            records.append(dict(origin='origin0', seed=seed, leakage_weight=weight,
                                exact=dict(haar_fidelity=f, leakage=leakage, penalty=2.), success=False))
    result = paired_results(list(reversed(records)),
                            {'origin0': {'exact': {'haar_fidelity': .979}}}, [2, 3, 4])
    assert [p['joint_improvement'] for p in result['pairs']] == [True, False, False]
    assert not result['all_pairs_improved']
    assert result['by_origin']['origin0']['joint_improvements'] == 1
    low, high = result['by_origin']['origin0']['joint_frequency_exact95']
    assert low < 1/3 < high
    with pytest.raises(ValueError, match='Duplicate'):
        paired_results(records+[records[0]], {'origin0': {}}, [2, 3, 4])
    with pytest.raises(KeyError):
        paired_results(records[:-1], {'origin0': {'exact': {'haar_fidelity': .979}}}, [2, 3, 4])
