"""Summarize the 100-configuration SNAP MLP search on development MSE.

Uses only the Python standard library; test physics never selects the frontier.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import platform

# arXiv:2506.03323v1 Table 1 (fine-tuned mean / max squared trace infidelity).
PAPER_TABLE_1 = {514: (0.014049, 0.066427), 4308: (0.005083, 0.010809)}


def frontier(records):
    out = []
    for r in sorted(records, key=lambda r: (r['parameters'], r['dev_mse'], r['index'])):
        if not out or r['dev_mse'] < out[-1]['dev_mse']:
            out.append(r)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--metrics', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    data = json.loads(args.metrics.read_text())
    if data['configurations'] != 100:
        raise ValueError('expected the 100-configuration search')
    front = frontier(data['records'])
    rows = []
    for rank, r in enumerate(front):
        t = r['test']['squared_trace_infidelity']
        rows.append({
            'pareto_rank': rank, 'config_index': r['index'],
            'widths': '-'.join(map(str, r['widths'])),
            'parameters': r['parameters'], 'dev_mse': r['dev_mse'],
            'test_mean_infidelity': t['mean'], 'test_max_infidelity': t['maximum'],
        })
    with args.output.with_name('comparison.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    result = {
        'scope': '100 random MLP configurations, 50-epoch smoothed-label MSE pretraining, development-selected Pareto frontier',
        'configuration_count': len(data['records']),
        'pareto_count': len(front),
        'seconds': data['seconds'],
        'dataset_sha256': data['dataset_sha256'],
        'best_dev': data['best_dev'],
        'paper_table_1_finetuned': {str(k): list(v) for k, v in PAPER_TABLE_1.items()},
        'frontier': rows,
        'source_metrics_sha256': hashlib.sha256(args.metrics.read_bytes()).hexdigest(),
        'versions': {'python': platform.python_version()},
        'paper_reproduced': False,
        'limitations': [
            'Architecture distribution is a local choice (depth 1-3, widths {8,12,16,24,32,48,64,96}); the paper did not publish its generator.',
            'Supervised labels are smoothed coefficients rather than the authors unrounded labels; supervised MSE is not directly comparable across scales.',
            'Pareto points here are pre-fine-tuning; the 11-point fine-tuning comparison is reported separately.',
        ],
    }
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'configurations': len(data['records']), 'pareto_count': len(front),
                      'best_dev': data['best_dev'], 'seconds': data['seconds']}))


if __name__ == '__main__':
    main()
