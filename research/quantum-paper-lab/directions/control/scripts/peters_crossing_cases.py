"""Replay only the three differing crossing counts from the pinned Peters release."""
import argparse
from pathlib import Path
import csv
import sys
import numpy as np

CASES = [(33, 'nominal', 2, 375), (11, 'hot_delta12p5', 1, 209), (55, 'hot_delta12p5', 1, 390)]


def replay(source, output):
    sys.path.insert(0, str(source.resolve()))
    import torch
    from scripts.evaluate_friction import (run_episode, selected_policies, load_controller,
                                            SCENARIOS, FAMILIES)
    from src.evaluation.benchmark_controllers import BenchmarkEnv
    torch.set_num_threads(1)
    with np.load(source/'data/source_data_fig4/friction_crossings.npz') as ref, \
            output.open('w', newline='') as stream:
        w = csv.writer(stream, lineterminator='\n')
        w.writerow(['actor','temperature_uK','episode_seed','archive_pairs','rerun_pairs','delta'])
        for policy, scenario, k, i in CASES:
            name = f'mlp_large_{policy}_{scenario}'
            temperature = (500,900,1300,1700)[k]
            actor = next(p for p in selected_policies(None, scenario, FAMILIES) if p['id']==name)
            ctrl = load_controller(actor)
            env = BenchmarkEnv(**{**SCENARIOS[scenario], 'temperature_input':temperature*1e-6})
            seed = 7000000 + 100000*k + (policy//11-1)*400 + i
            try:
                pairs = run_episode(env, ctrl, seed, 45)
            finally:
                env.close()
            expected = int((ref[f'{name}_T{temperature}/episode']==i).sum())
            w.writerow([name, temperature, seed, expected, len(pairs), len(pairs)-expected])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    replay(args.source, args.output)
