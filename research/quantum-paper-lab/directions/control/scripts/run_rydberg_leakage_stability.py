"""固定新增种子，复用末端泄漏训练，并把发现阶段与新增结果分开汇总。"""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import binomtest
from threadpoolctl import threadpool_limits

from run_rydberg_leakage import ROOT, REFERENCES, run, write_json, source_record

NEW_SEEDS = [2, 3, 4, 5]
PREVIOUS = ROOT/'results/rydberg-leakage-20261030/metrics.json'
PROTOCOL = ROOT/'RYDBERG_LEAKAGE_STABILITY_PROTOCOL.md'
KEYS = ('haar_fidelity', 'leakage', 'penalty')


def paired_results(records, initial, seeds):
    """按起点/种子配对，不依赖存储顺序；拒绝缺失或重复配对。"""
    index = {(r['origin'], r['seed'], r['leakage_weight']): r for r in records}
    if len(index) != len(records):
        raise ValueError('Duplicate origin/seed/weight')
    pairs, summaries = [], {}
    for origin in initial:
        group = []
        for seed in seeds:
            base, changed = [index[origin, seed, weight]['exact'] for weight in (0, 10)]
            delta = {key: changed[key]-base[key] for key in KEYS}
            kept = (delta['haar_fidelity'] >= -.002 and
                    changed['haar_fidelity'] >= initial[origin]['exact']['haar_fidelity']-.002)
            row = dict(origin=origin, seed=seed, delta=delta,
                       relative_leakage_reduction=1-changed['leakage']/base['leakage'],
                       leakage_improved=bool(delta['leakage'] < -1e-6),
                       fidelity_preserved=bool(kept),
                       fidelity_nondecreased=bool(delta['haar_fidelity'] >= 0),
                       joint_improvement=bool(delta['leakage'] < -1e-6 and kept))
            pairs.append(row)
            group.append(row)
        wins = sum(p['joint_improvement'] for p in group)
        interval = binomtest(wins, len(group)).proportion_ci(method='exact')
        summaries[origin] = dict(n=len(group), joint_improvements=wins,
            joint_frequency_exact95=list(interval),
            leakage_improvements=sum(p['leakage_improved'] for p in group),
            fidelity_nondecreases=sum(p['fidelity_nondecreased'] for p in group),
            delta={key: dict(mean=float(np.mean(v)), median=float(np.median(v)),
                            minimum=float(np.min(v)), maximum=float(np.max(v)))
                   for key in KEYS for v in [[p['delta'][key] for p in group]]},
            halving_successes={str(weight): sum(index[origin, seed, weight]['success'] for seed in seeds)
                              for weight in (0, 10)})
    return dict(pairs=pairs, by_origin=summaries,
                all_pairs_improved=all(p['joint_improvement'] for p in pairs))


def plot_pairs(folder, primary, historical):
    """所有配对差值均展示；旧数据灰色、新数据蓝色，零线表示无变化。"""
    fig, axes = plt.subplots(2, 3, figsize=(12, 6), squeeze=False)
    for row, origin in enumerate(REFERENCES):
        for col, (key, label, scale) in enumerate([
                ('haar_fidelity', 'Gate fidelity change (percentage points)', 100),
                ('leakage', 'Leakage change (percentage points)', 100),
                ('penalty', 'Occupation cost P change', 1)]):
            ax = axes[row, col]
            for data, color, name in [(historical, 'gray', 'Previous seeds'),
                                       (primary, '#0072B2', 'New seeds')]:
                points = [p for p in data['pairs'] if p['origin'] == origin]
                ax.scatter([p['seed'] for p in points], [scale*p['delta'][key] for p in points],
                           color=color, label=name)
            ax.axhline(0, color='black', lw=.7)
            if key == 'haar_fidelity':
                ax.axhline(-.2, color='#D55E00', ls=':', label='Allowed F decrease')
            ax.set(title=origin, xlabel='Training seed', ylabel=label, xticks=range(6))
            ax.grid(alpha=.2)
        axes[row, 0].legend(fontsize=7)
    fig.suptitle('Paired final exact Lindblad results: lambda 10 minus lambda 0')
    fig.tight_layout()
    fig.savefig(folder/'paired-stability.png', dpi=180)
    plt.close(fig)


def main():
    """先完成16条新增训练，再只读归档；不重跑发现阶段或用途中峰值替换。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=lambda s: Path(s).resolve())
    output = parser.parse_args().output
    if output.exists():
        raise FileExistsError('Use the completed result')
    new_path = output.parent/'new-seeds.json'
    if not new_path.exists():
        run(new_path, seeds=NEW_SEEDS, protocol=PROTOCOL)
    new = json.loads(new_path.read_text())
    old = json.loads(PREVIOUS.read_text())
    # 旧结果只补充展示；起点与物理设置必须相同，不混入其他实验。
    assert new['parameters'] == old['parameters']
    assert new['sources'] == old['sources']
    for origin in REFERENCES:
        for key in KEYS:
            assert new['initial'][origin]['exact'][key] == old['initial'][origin]['exact'][key]
    primary = paired_results(new['records'], new['initial'], NEW_SEEDS)
    historical = paired_results(old['records'], old['initial'], [0, 1])
    combined = paired_results(old['records']+new['records'], new['initial'], list(range(6)))
    plot_pairs(output.parent, primary, historical)
    write_json(output, dict(new, primary=primary, historical=historical,
        combined_descriptive=combined, reused_source=source_record(PREVIOUS),
        new_training_steps=sum(r['training_steps'] for r in new['records']),
        reused_training_steps=sum(r['training_steps'] for r in old['records']),
        scope='New-seed repeatability of local terminal-leakage penalty; not paper reproduction.',
        limitations=new['limitations']+[
            'Primary inference uses only seeds 2-5; discovery seeds 0-1 are descriptive.',
            'Origins share a source pulse and seeds; no pooled independent-task inference.',
            'Exact binomial intervals are conditional on IID seeds at each fixed origin; n=4 is small.']))
    print(json.dumps(dict(primary=primary['by_origin'],
                          all_new_pairs_improved=primary['all_pairs_improved'])), flush=True)


if __name__ == '__main__':
    with threadpool_limits(limits=1):
        main()
