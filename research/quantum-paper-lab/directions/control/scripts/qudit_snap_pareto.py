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
    ap.add_argument('--finetune', type=Path, help='optional metrics.json of the 11-Pareto 10-round fine-tuning')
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
    if args.finetune:
        ft = json.loads(args.finetune.read_text())
        if ft['search_metrics_sha256'] != hashlib.sha256(args.metrics.read_bytes()).hexdigest():
            raise ValueError('fine-tuning used a different search metrics file')
        frows = []
        for r in ft['results']:
            h = r['final_holdout']
            t = r['final']
            frows.append({
                'config_index': r['index'], 'widths': '-'.join(map(str, r['widths'])),
                'parameters': r['parameters'], 'dev_mse': r['dev_mse'],
                'holdout_mean_infidelity': h['squared_trace_infidelity']['mean'],
                'holdout_max_infidelity': h['squared_trace_infidelity']['maximum'],
                'holdout_mean_ancilla_leakage': h['mean_ancilla_leakage']['mean'],
                'holdout_max_ancilla_leakage': h['mean_ancilla_leakage']['maximum'],
                'test_mean_infidelity': t['squared_trace_infidelity']['mean'],
                'test_max_infidelity': t['squared_trace_infidelity']['maximum'],
            })
        with args.output.with_name('finetune-comparison.csv').open('w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(frows[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(frows)
        best = min(frows, key=lambda r: r['holdout_mean_infidelity'])
        ft_out = {
            'scope': ft['scope'], 'selection': ft['selection'],
            'selected_count': len(frows), 'seconds': ft['seconds'],
            'paper_table_1_finetuned': {str(k): list(v) for k, v in PAPER_TABLE_1.items()},
            'best_holdout_mean': best,
            'mean_of_11_holdout_mean_infidelity': sum(r['holdout_mean_infidelity'] for r in frows) / len(frows),
            'min_holdout_max_infidelity': min(r['holdout_max_infidelity'] for r in frows),
            'rows': frows,
            'source_finetune_sha256': hashlib.sha256(args.finetune.read_bytes()).hexdigest(),
        }
        args.output.with_name('finetune-summary.json').write_text(json.dumps(ft_out, indent=2) + '\n')
        print(json.dumps({'finetuned': len(frows), 'seconds': ft['seconds'], 'best': best}))


if __name__ == '__main__':
    main()
