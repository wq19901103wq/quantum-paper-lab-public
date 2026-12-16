"""Summarize the 139,264-step PPO 2x2 continuation against paper Table 3.

Reads archived metrics.json from run_ppo_method_comparison.py (no retraining).
Uses only the Python standard library.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import platform

# arXiv:2401.04893v1 Table 3: 50-site 1D array, mean +- std moves.
PAPER_TABLE_3_50 = {'PPO': (72.0, 26.0), 'A*': (75.0, None)}


def summarize_run(metrics_path):
    data = json.loads(Path(metrics_path).read_text())
    rows = []
    for name, branch in data['branches'].items():
        det = branch['comparisons']['deterministic']['summary']
        sto = branch['comparisons']['stochastic']['summary']
        sto_moves = sto['moves_successful_episodes']
        rows.append({
            'branch': name,
            'argmax_collection': branch['argmax_collection'],
            'one_step_critic': branch['one_step_critic'],
            'total_timesteps': branch['actual_timesteps'],
            'continuation_episodes': len(branch['completed_training_episodes']),
            'continuation_successes': sum(e['success'] for e in branch['completed_training_episodes']),
            'deterministic_successes': det['successes'],
            'deterministic_episodes': det['episodes'],
            'stochastic_successes': sto['successes'],
            'stochastic_episodes': sto['episodes'],
            'stochastic_moves_mean': sto_moves['mean'] if sto_moves else None,
            'stochastic_moves_std': sto_moves['std'] if sto_moves else None,
            'stochastic_moves_minus_paper_ppo': (sto_moves['mean'] - PAPER_TABLE_3_50['PPO'][0]) if sto_moves else None,
            'valid_action_fraction': sto['valid_action_fraction']['mean'],
        })
    return rows, data


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--metrics', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    rows, data = summarize_run(args.metrics)
    with args.output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    result = {
        'scope': 'Equal-budget 2x2 PPO continuation from 73,728 to 139,264 steps on 50-site 1D rearrangement',
        'paper_reference': {'table': 'arXiv:2401.04893v1 Table 3, N=50', 'ppo_moves': list(PAPER_TABLE_3_50['PPO']), 'astar_moves': 75.0},
        'rows': rows,
        'source_metrics_sha256': hashlib.sha256(args.metrics.read_bytes()).hexdigest(),
        'source_config': data['config'],
        'versions': {'python': platform.python_version()},
        'paper_reproduced': False,
        'limitations': [
            'Deterministic policies remain 0/1,000 across all four branches because of invalid-action loops.',
            'Stochastic evaluation uses 100 episodes with a larger denominator than the earlier 32-episode diagnostic; successful-subset moves are not the paper selection rule.',
            'Author reward aggregation, network and full 10,000-episode budget remain unconfirmed.',
        ],
    }
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    main()
