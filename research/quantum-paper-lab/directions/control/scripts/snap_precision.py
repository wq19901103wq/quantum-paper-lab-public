"""Score the Table 3 SNAP runs and compare the full precision sweep to Figs. 15–17."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]/'results/snap-student-20261221'
# Orange mean row, upper decade pixel (10^-1), lower pixel, number of decades.
PLOT = {4: (783.5, 354, 769, 1), 6: (784.5, 293, 898, 2), 8: (869.5, 291, 889, 2)}


def paper_mean(bits):
    """按嵌入图的对数坐标和橙线位置估算原文均值。"""
    y, top, bottom, decades = PLOT[bits]
    return 10**(-1-decades*(y-top)/(bottom-top))


def compare(data, output):
    """按角度重算蒸馏与微调差，逐档核对选轮与均值，分列首轮、符号位诊断和追加种子。"""
    training = json.loads((data/'training.json').read_text())
    splits = ('test', 'holdout', 'figure')
    for name in ('teacher_25', 'teacher_30', 'kd', 'mlp_before', 'mlp_10'):
        with np.load(data/f'{name}.npz') as raw:
            for key in splits[:2]:
                values = raw[key]
                if values.shape != (1000,):
                    raise ValueError(name)
                np.testing.assert_allclose([values.mean(), values.max()],
                    [training[name][key][m] for m in ('mean','maximum')], atol=1e-14, rtol=0)
    sizes = {}
    for n in (514, 1608, 4308):
        if n == 1608:
            with np.load(data/'kd.npz') as ka, np.load(data/'mlp_10.npz') as ma:
                kd, ft = ka['test'], ma['test']
        else:
            with np.load(data/f'kd_{n}.npz') as control:
                kd, ft = control['kd'], control['baseline']
        if kd.shape != (1000,) or ft.shape != kd.shape:
            raise ValueError(n)
        sizes[str(n)] = dict(distilled=float(kd.mean()), finetuned=float(ft.mean()),
                            difference=float((kd-ft).mean()), wins=int((kd < ft).sum()))
    rows = []
    for mode in ('bits', 'fractional', 'repeat'):
        for i in range(1, 5 if mode == 'repeat' else 9):
            k = 4 if mode == 'repeat' else i
            stem = f'bits-4-repeat{i}' if mode == 'repeat' else f'{mode}-{i}'
            r = json.loads((data/f'{stem}.json').read_text())
            if (r['bits'] != k or r['extra_sign'] != (mode == 'fractional')
                    or len(r['val_loss']) != 50 or r['best_epoch'] != 1+np.argmin(r['val_loss'])):
                raise ValueError(stem)
            row = dict(run=stem, bits=k, best_epoch=r['best_epoch'], ptq=r['ptq']['test']['mean'])
            with np.load(data/f'{stem}.npz') as raw:
                for method in ('ptq','qat'):
                    x = raw[method]
                    if x.shape != (2100,) or not np.all((x >= 0) & (x <= 1)):
                        raise ValueError(stem)
                    for key, values in zip(splits, np.split(x, [1000, 2000])):
                        np.testing.assert_allclose([values.mean(), values.max()],
                            [r[method][key][m] for m in ('mean','maximum')], atol=1e-14, rtol=0)
                        if method == 'qat':
                            row[key] = float(values.mean())
            row['paper_satisfied'] = row['test'] > .01 if k < 4 else row['test'] < .01
            row['paper_figure'] = paper_mean(k) if k in PLOT else None
            row['figure_delta'] = row['figure']-paper_mean(k) if k in PLOT else None
            rows.append(row)

    output.parent.mkdir(exist_ok=True, parents=True)
    with output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    four = [r for r in rows if r['bits']==4 and not r['run'].startswith('fractional')]
    metrics = dict(sizes=sizes, student_parameters=training['kd']['parameters'],
        teacher_parameters=training['teacher']['parameters'],
        kd_minus_finetuned={k:training['kd'][k]['mean']-training['mlp_10'][k]['mean']
                            for k in splits[:2]}, quantization=rows,
        primary_four_bit={key:dict(below=sum(r[key]<.01 for r in four),
            mean=float(np.mean([r[key] for r in four]))) for key in splits})
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')


def plot(data, path):
    """Plot average errors and the three traces on the inferred 100-angle grid."""
    import matplotlib.pyplot as plt

    fig = plt.figure(figsize=(11, 5.6), layout='constrained')
    gs = fig.add_gridspec(3, 2, width_ratios=(1.05, 1.45))
    main = fig.add_subplot(gs[:, 0])
    with path.with_suffix('.csv').open() as f:
        rows = list(csv.DictReader(f))
    x = np.arange(1, 9)
    for part, color, label in [(rows[:8], '#00695c', 'Total bits, first run'),
                                (rows[8:16], '#69789b', 'Extra sign bit (diagnostic)')]:
        main.semilogy(x, [float(r['test']) for r in part], 'o-', ms=5, color=color, label=label)
    main.scatter([4]*4, [float(r['test']) for r in rows[16:]], facecolors='none',
                 edgecolors='#a65413', label='Four more 4-bit runs', zorder=3)
    main.axhline(.01, color='#ad4e12', ls='--', lw=1.1, label='Paper threshold')
    main.set(xticks=x, xlabel='Precision k', ylabel='Mean gate trace infidelity',
             title='QAT on 1,000 test angles')
    main.legend(frameon=False, fontsize=9)
    main.grid(alpha=.15)
    for i, bits in enumerate(PLOT):
        ax = fig.add_subplot(gs[i, 1])
        with np.load(data/f'bits-{bits}.npz') as d:
            y = d['qat'][-100:]
        ax.semilogy(np.linspace(-1, 1, len(y)), y, lw=1.25, color='#00695c')
        ax.axhline(paper_mean(bits), color='#ad4e12', ls='--', label='Published mean')
        ax.axhline(y.mean(), color='#193347', lw=1.1, label='Local mean')
        ax.set(ylabel=f'{bits} bits', xlim=(-1, 1), xticks=[-1,-.5,0,.5,1])
        ax.grid(alpha=.15)
        if not i:
            ax.set_title('First run on 100 evenly spaced angles')
            ax.legend(ncol=2, fontsize=8, frameon=False, loc='upper right')
        if i == 2:
            ax.set_xlabel('Angle / π')
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--plot', action='store_true')
    args = parser.parse_args()
    compare(args.data, args.output)
    if args.plot:
        plot(args.data, args.output.with_name('comparison.png'))
