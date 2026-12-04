"""Compare existing black-box optimizers under an exact objective-call budget.

These synthetic functions validate adapters, not the cold-atom experiment or
the ranking in arXiv:2312.13397. Replace the objective only after calibration.
"""
import argparse
import json
from pathlib import Path
import time

import numpy as np
from optimization import BudgetExhausted, Objective, run


def main():
    """运行两种函数×两个 seed×六种算法，检查已用预算与最优值单调性后保存轨迹。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    rows = []
    for name in ('rosenbrock', 'rastrigin'):
        known_minimum = np.ones(10) if name == 'rosenbrock' else np.zeros(10)
        assert abs(Objective(name).value(known_minimum)) < 1e-12
        for seed in (901, 902):
            for method in ('random', 'simplex', 'differential_evolution', 'cma_es',
                           'particle_swarm', 'bayesian'):
                objective = Objective(name)
                started = time.perf_counter()
                try:
                    run(method, objective, seed)
                except BudgetExhausted:
                    pass
                assert len(objective.trace) == objective.budget
                assert all(a['best'] >= b['best'] for a, b in zip(objective.trace, objective.trace[1:]))
                rows.append(dict(function=name, method=method, seed=seed,
                    calls=len(objective.trace), best=objective.trace[-1]['best'],
                    elapsed_seconds=time.perf_counter()-started, trace=objective.trace))
    args.output.write_text(json.dumps(dict(
        scope='synthetic adapter validation; not experimental cold-atom ranking',
        dimension=10, bounds=[-3, 3], budget=64, noise='none', records=rows,
        checks=['known function minima', 'exact shared budget', 'finite bounded inputs', 'best-so-far monotonicity'],
        missing=['LILDE', 'AX', 'commercial JCM', 'experimental objective and calibration'],
        differences=['64 evaluations vs paper 400', '2 seeds vs paper 10 repetitions',
                     'library settings differ from paper', 'synthetic functions instead of measured molasses']), indent=2)+'\n')
    print(f'{len(rows)} optimizer/function/seed runs completed.')


if __name__ == '__main__':
    main()
