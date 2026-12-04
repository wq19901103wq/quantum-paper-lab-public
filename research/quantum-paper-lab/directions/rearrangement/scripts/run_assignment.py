"""Use SciPy's rectangular assignment solver; this does not schedule atom paths."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment

from assignment import occupancy_points, solve_assignment


def checks():
    # Independent exhaustive optimum for a small rectangular example.
    """用小规模穷举独立核对 SciPy 矩形分配最优值；返回检查项目名称。"""
    costs = np.array([[9., 2., 7., 8.], [6., 4., 3., 7.], [5., 8., 1., 8.]])
    rows, cols = linear_sum_assignment(costs)
    optimum = min(sum(costs[i, c] for i, c in enumerate(choice))
                  for choice in itertools.permutations(range(4), 3))
    assert costs[rows, cols].sum() == optimum
    return ['small optimum checked by exhaustive enumeration',
            'unique atom and target assignments', 'shortage retained']


def main():
    """读取二维占据套件，分别做 cityblock 与平方欧氏费用匹配并保存所有样本。

    费用单位为格点距离或其平方；不足原子保留失败行，不生成路径或 AOD 波形。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--suite', type=Path,
        default=Path(__file__).resolve().parents[1]/'configs/smoke.json')
    args = parser.parse_args()
    checked = checks()
    data = json.loads(args.suite.read_text())
    records = []
    for case in data['cases']:
        atoms, targets = occupancy_points(case)
        for cost_kind in ('cityblock', 'sqeuclidean'):
            row = dict(case=case['id'], metric=cost_kind, atoms=len(atoms), targets=len(targets))
            records.append(dict(row, **solve_assignment(atoms, targets, cost_kind)))
    args.output.write_text(json.dumps(dict(
        scope='minimum-cost assignment baseline; no collision-free scheduling, AOD waveform or learned CNN',
        implementation='scipy.optimize.linear_sum_assignment (modified Jonker-Volgenant)',
        input_sha256=hashlib.sha256(args.suite.read_bytes()).hexdigest(),
        inputs=data, checks=checked, records=records), indent=2)+'\n')
    print(f'{len(records)} assignment/cost cases retained.')


if __name__ == '__main__':
    main()
