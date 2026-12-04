"""复用全部已看过的种子基线，研究拒绝退步更新能否保住门效果和泄漏改善。"""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
from threadpoolctl import threadpool_limits

from run_rydberg_leakage import ROOT, run, write_json, source_record

SEEDS = [2, 3, 4, 5]
BASELINE = ROOT/'results/rydberg-leakage-stability-20261030/metrics.json'
PROTOCOL = ROOT/'RYDBERG_FIDELITY_GUARD_PROTOCOL.md'
KEYS = ('haar_fidelity', 'leakage', 'penalty')


def compare(new, baseline):
    """所有比较都取最终完整传播；容差沿用上一轮，拒绝更新也不删除种子。"""
    old = {(r['origin'], r['seed'], r['leakage_weight']): r for r in baseline['records']}
    pairs = []
    for record in new['records']:
        origin, seed, value = record['origin'], record['seed'], record['exact']
        base, unguarded = [old[origin, seed, weight]['exact'] for weight in (0, 10)]
        delta = {key: value[key]-base[key] for key in KEYS}
        pairs.append(dict(origin=origin, seed=seed, exact=value,
            delta_from_lambda0=delta,
            delta_from_unguarded={key: value[key]-unguarded[key] for key in KEYS},
            joint_improvement=bool(delta['leakage'] < -1e-6 and delta['haar_fidelity'] >= -.002
                and value['haar_fidelity'] >= new['initial'][origin]['exact']['haar_fidelity']-.002),
            fidelity_nondecreased=bool(delta['haar_fidelity'] >= 0),
            leakage_improved=bool(delta['leakage'] < -1e-6),
            halving_success=record['success'], guard=record['guard']))
    return pairs


def plot_comparison(folder, new, baseline):
    """展示三种方法的所有最终点，同源起点分行，不能用均值盖住失败。"""
    fig, axes = plt.subplots(2, 3, figsize=(12, 6), squeeze=False)
    for row, origin in enumerate(new['initial']):
        for col, (key, label) in enumerate(zip(KEYS, ['Haar gate fidelity', 'Terminal leakage', 'Occupation cost P'])):
            ax = axes[row, col]
            for records, weight, label2 in [(baseline['records'], 0, 'lambda 0'),
                    (baseline['records'], 10, 'lambda 10'), (new['records'], 10, 'lambda 10 + F guard')]:
                selected = sorted([r for r in records if r['origin'] == origin and r['leakage_weight'] == weight],
                                  key=lambda r: r['seed'])
                ax.plot([r['seed'] for r in selected], [r['exact'][key] for r in selected], 'o-', label=label2)
            ax.axhline(new['initial'][origin]['exact'][key], color='gray', ls=':', label='Initial pulse')
            ax.set(title=origin, xlabel='Previously examined training seed', ylabel=label, xticks=SEEDS)
            ax.grid(alpha=.25)
        axes[row, 0].legend(fontsize=7)
    fig.suptitle('Final exact Lindblad replay; identical training steps, extra guard evaluations')
    fig.tight_layout()
    fig.savefig(folder/'fidelity-guard.png', dpi=180)
    plt.close(fig)


def main():
    """八次新训练；旧的16次训练只读复用，保存配对结果和额外成本。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=lambda s: Path(s).resolve())
    output = parser.parse_args().output
    if output.exists():
        raise FileExistsError('Use the completed result')
    result = output.parent/'guarded-runs.json'
    if not result.exists():
        run(result, seeds=SEEDS, protocol=PROTOCOL, weights=[10.], fidelity_guard=True)
    new, old = [json.loads(p.read_text()) for p in (result, BASELINE)]
    assert new['parameters'] == old['parameters'] and new['sources'] == old['sources']
    pairs = compare(new, old)
    plot_comparison(output.parent, new, old)
    summary = {origin: {key: sum(p[key] for p in pairs if p['origin'] == origin)
               for key in ('joint_improvement', 'fidelity_nondecreased', 'leakage_improved', 'halving_success')}
               for origin in new['initial']}
    write_json(output, dict(new, pairs=pairs, by_origin=summary, reused_source=source_record(BASELINE),
        new_training_steps=sum(r['training_steps'] for r in new['records']),
        reused_training_steps=sum(r['training_steps'] for r in old['records']),
        extra_guard_rollouts=sum(r['guard']['evaluation_rollouts'] for r in new['records']),
        extra_guard_seconds=sum(r['guard']['evaluation_seconds'] for r in new['records']),
        scope='Local deterministic fidelity acceptance rule on previously examined seeds; not CPO or paper reproduction.',
        limitations=new['limitations']+[
            'Seeds were examined before method design; this is a diagnostic comparison, not a held-out stability test.',
            'Guard ensures nondecreasing split-propagation F only; it does not constrain stochastic training episodes.',
            'Additional deterministic rollouts increase compute; equal training steps are not equal total compute.',
            'Rejecting actor updates can prevent leakage improvement; no guarantee relative to a separately trained baseline.']))
    print(json.dumps(dict(pairs=pairs, by_origin=summary)), flush=True)


if __name__ == '__main__':
    with threadpool_limits(limits=1):
        main()
