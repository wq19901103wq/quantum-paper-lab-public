"""Read Anteneh et al. Fig. 11 markers and compare each method on its published metric."""
import argparse
import csv
import json
import os
import platform
from pathlib import Path

import numpy as np
from PIL import Image

from ensemble_author_inference import sha
from ensemble_optomech import write
from ensemble_optomech_retrain import RESULT

FIGURE_URL = 'https://arxiv.org/html/2509.10756v3/img/abc_ensemble_rmse.png'
FIGURE_SHA = 'e9309900b64bf691b92c55949c4f0417e8188fe3c3742da5bc4b57f8aae00e86'
X_TICKS = [322, 616, 909, 1203, 1497, 1790]
Y_TICKS = [198, 425, 652, 880]
Y_SCALE = np.polyfit(Y_TICKS, [4, 3, 2, 1], 1)
RESONANCES = [-8.4, -5.6, -2.8]  # Vertical lines in plots.ipynb, in plotted order.
BLUE = np.array([31, 119, 180])
ORANGE = np.array([255, 127, 14])


def read(path):
    return json.loads(path.read_text())


def symmetric_ring(patch, radius):
    offsets = np.arange(-16, 17)
    x, y = np.meshgrid(offsets, offsets)
    template = np.minimum.reduce([patch, patch[::-1, :], patch[:, ::-1], patch[::-1, ::-1]])
    template[np.hypot(x, y) < radius] = 0
    return template


def digitize(path):
    """Find marker centers from color and shape alone, including partially occluded blue rings."""
    assert sha(path) == FIGURE_SHA
    image = np.array(Image.open(path).convert('RGB'), dtype=np.int16)
    assert image.shape == (1440, 1920, 3)
    pure_orange = (image == ORANGE).all(axis=2)
    # RGB = blue*b + orange*o + white*(1-b-o) in regions occupied by these curves.
    b = np.clip((255-image[:, :, 0])/224, 0, 1)
    o = np.clip((255-image[:, :, 1]-136*b)/128, 0, 1)
    mix = np.clip((image[:, :, 0]-31)/224, 0, 1)
    on_color_segment = np.max(abs(image-BLUE-mix[:, :, None]*(ORANGE-BLUE)), axis=2) < 4
    reference = image[668:701, 306:339]  # Isolated leftmost blue marker, center (322, 684).
    opaque = symmetric_ring((reference == BLUE).all(axis=2), 9.5)
    dy, dx = np.array(np.nonzero(opaque))-16
    assert len(dx) == 248
    alpha = symmetric_ring(b[668:701, 306:339], 9)
    y_grid = np.arange(88, 1045)
    deltas = np.arange(-100, 0)/10
    x_grid = np.rint(np.polyval(np.polyfit([-10, -8, -6, -4, -2, 0], X_TICKS, 1), deltas))
    points = []
    for delta, tick_x in zip(deltas, x_grid.astype(int)):
        hits = np.array([pure_orange[y_grid[:, None]+dy, x+dx].sum(axis=1)
                         for x in range(tick_x-1, tick_x+2)])
        positions = np.argwhere(hits == len(dx))
        assert len(positions) == 1, (delta, 'orange', positions)
        i, j = positions[0]
        x, orange_y = int(tick_x+i-1), int(y_grid[j])
        support = on_color_segment[y_grid[:, None]+dy, x+dx].sum(axis=1)
        candidates = y_grid[support >= len(dx)-2]
        fits = []
        for y in candidates:
            window = np.s_[y-16:y+17, x-16:x+17]
            visible = alpha*(1-o[window])
            missing = np.maximum(visible-b[window], 0)
            if missing.max() < 0.02 and missing.sum() < 0.35:
                fits.append((int(y), float(np.minimum(visible, b[window]).sum())))
        assert len(fits) == 1 and fits[0][1] > 5, (delta, 'blue', fits)
        blue_y, blue_support = fits[0]
        points.append(dict(delta=float(delta), x_pixel=x, cnn_y_pixel=blue_y, abc_y_pixel=orange_y,
                           cnn_visible_ring_support=blue_support,
                           cnn_paper=float(np.polyval(Y_SCALE, blue_y)),
                           abc_paper=float(np.polyval(Y_SCALE, orange_y))))
    return points


def attach_cnn(result, abc_dir, rows):
    network = read(result/'cnn-results.json')
    assert (network['members'], network['epochs_each'], len(network['points'])) == (10, 50, 100)
    with np.load(result/'cnn-predictions.npz') as cnn, np.load(abc_dir/'predictions.npz') as abc:
        truth, estimate = cnn['truth'], cnn['estimate'].astype(float)
        abc_truth = abc['truth']
        assert truth.shape == estimate.shape == (80000,) and np.isfinite(estimate).all()
        prefix = len(abc_truth)
        assert prefix == 20000 and np.array_equal(truth[:prefix], abc_truth.astype(truth.dtype))
        labels = np.rint(truth*10).astype(int)
        for row, group in zip(rows, network['points']):
            assert row['delta'] == group['delta']
            mask = labels == round(10*group['delta'])
            one_group = mask[:prefix]
            assert mask.sum() == group['n'] == 800 and one_group.sum() == row['abc_n']
            observed = float(np.sqrt(np.mean((estimate[mask]-truth[mask])**2)+1e-8))
            assert np.isclose(group['rmse'], observed, atol=1e-11, rtol=0)
            row.update(cnn_n=group['n'], cnn_local=group['rmse'],
                       cnn_diff=group['rmse']-row['cnn_paper'],
                       cnn_common_rmse=float(np.sqrt(np.mean((estimate[:prefix][one_group]
                                                             -abc_truth[one_group])**2))))


def summary(rows, name):
    attempted = [p for p in rows if p.get(name+'_local') is not None]
    if not attempted:
        return None
    diffs = np.array([p[name+'_diff'] for p in attempted])
    worst = attempted[int(np.argmax(abs(diffs)))]
    return dict(points=len(diffs), paper_mean=float(np.mean([p[name+'_paper'] for p in attempted])),
                local_mean=float(np.mean([p[name+'_local'] for p in attempted])), mean_delta=float(diffs.mean()),
                mean_abs_delta=float(abs(diffs).mean()), max_abs_delta=float(max(abs(diffs))),
                worst_detuning=worst['delta'])


def plot(result, rows, complete):
    os.environ.setdefault('MPLCONFIGDIR', '/tmp/anteneh-fig11-mpl')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.4), sharex=True,
                             gridspec_kw={'height_ratios':[2, 1]}, layout='constrained')
    delta = [r['delta'] for r in rows]
    methods = [('cnn', 'Deep ensemble  ·  RMSE', '#1871a0'),
               ('abc', 'ABC  ·  smoothed mean absolute error', '#ac581a')]
    for col, (name, title, color) in enumerate(methods):
        top, bottom = axes[:, col]
        for ax in (top, bottom):
            for loc in RESONANCES:
                ax.axvline(loc, color='0.7', ls=':', lw=1, zorder=0)
            ax.grid(axis='y', color='0.89', lw=.7)
            ax.spines[['top', 'right']].set_visible(False)
        top.set_title(title)
        top.plot(delta, [r[name+'_paper'] for r in rows], color='0.33', lw=1,
                 marker='o', ms=3.3, mfc='white', label='Paper (digitized)')
        bottom.axhline(0, color='0.4', lw=.8)
        if name == 'abc' or complete:
            top.plot(delta, [r[name+'_local'] for r in rows], color=color, lw=1.35,
                     label='Independent training' if name == 'cnn' else 'Recomputed ABC')
            bottom.plot(delta, [r[name+'_diff'] for r in rows], color=color, lw=1.2)
        else:
            bottom.text(.5, .55, 'Training in progress', transform=bottom.transAxes, ha='center')
        top.legend(loc='upper center', bbox_to_anchor=(.64, 1), frameon=False)
        bottom.set_xlabel(r'Detuning $\Delta/\kappa$')
        top.set_ylabel(r'Error / $\kappa$')
        bottom.set_ylabel('Local minus paper')
    fig.savefig(result/'comparison.png', dpi=160)
    plt.close(fig)


def compare(result, *, replay=False):
    abc_dir = result.parent/'ensemble-optomech-abc-20261102'
    if replay:
        run = read(result/'run.json')
        if (not (result/'cnn-results.json').is_file()
                or sha(result/'cnn-predictions.npz') != run['predictions_sha256']
                or sha(abc_dir/'metrics.json') != run['baseline_sha256']):
            raise ValueError('Fig. 11 archived predictions or baseline differ')
    abc = read(abc_dir/'metrics.json')
    assert abc['samples'] == 20000 and abc['no_acceptance'] == 0 and len(abc['records']) == 100
    labels = read(result/'labels.json')
    split = read(abc_dir/'run.json')['split']['records']
    for name in ['train','test']:
        assert labels[name]['sha256'] == split[name]['sha256']
    rows = digitize(result/'paper-fig11.png')
    for row, group in zip(rows, abc['records']):
        assert row['delta'] == group['delta'] and group['valid'] == group['samples']
        row.update(abc_n=group['samples'], abc_local=group['author_smoothed_mae'],
                   abc_diff=group['author_smoothed_mae']-row['abc_paper'], abc_common_rmse=group['rmse'])
    complete = (result/'cnn-results.json').exists()
    if complete:
        attach_cnn(result, abc_dir, rows)
    metrics = dict(figure=FIGURE_URL, figure_sha256=FIGURE_SHA,
                   readout=dict(x_tick_pixels=X_TICKS, y_tick_pixels=Y_TICKS, y_values=[4,3,2,1],
                                error_per_pixel=abs(float(Y_SCALE[0])), estimated_reading_precision_pixels=1,
                                method='Unique orange ring matching all 248 template pixels and unique blue ring with compatible visible antialiased edges at each detuning.'),
                   cnn_metric='Per detuning, sqrt(mean((ensemble mean - truth)^2) + 1e-8), 800 held-out tracks.',
                   abc_metric='Per detuning, mean(sqrt((ABC posterior mean - truth)^2 + 1e-8)) on the first 20000 held-out tracks.',
                   common_metric='Supplement: ordinary per-detuning RMSE for both methods on identical tracks in the first 20000.',
                   mean_weighting='Equal weight per detuning.', cnn=summary(rows,'cnn'), abc=summary(rows,'abc'),
                   resonance_markers=RESONANCES, points=rows)
    metrics['paper_cnn_lower_as_plotted'] = sum(r['cnn_y_pixel']>r['abc_y_pixel'] for r in rows)
    metrics['paper_ties_within_one_pixel'] = [r['delta'] for r in rows if abs(r['cnn_y_pixel']-r['abc_y_pixel'])<=1]
    if complete:
        metrics['local_cnn_lower_as_plotted'] = sum(r['cnn_local']<r['abc_local'] for r in rows)
        metrics['common_cnn_lower_rmse'] = sum(r['cnn_common_rmse']<r['abc_common_rmse'] for r in rows)
        metrics['common_means'] = {k:float(np.mean([r[k] for r in rows])) for k in ('cnn_common_rmse','abc_common_rmse')}
        metrics['changed_order_as_plotted'] = [r['delta'] for r in rows if
                  (r['cnn_local']<r['abc_local']) != (r['cnn_y_pixel']>r['abc_y_pixel'])]
    write(result/'metrics.json', metrics)
    fields = ['delta','cnn_paper','cnn_local','cnn_diff','cnn_n','abc_paper','abc_local','abc_diff','abc_n',
              'cnn_common_rmse','abc_common_rmse','x_pixel','cnn_y_pixel','abc_y_pixel','cnn_visible_ring_support']
    with (result/'points.csv').open('w', newline='') as out:
        writer = csv.DictWriter(out, fields)
        writer.writeheader()
        writer.writerows(rows)
    plot(result, rows, complete)
    if replay:
        return metrics  # No training checkpoints needed. Preserve the training record.
    plan = read(result/'training-plan.json')
    run = dict(status='passed' if complete else 'training', paper_reproduced=False,
               scope='Independent Fig. 11 full-budget optomechanical CNN ensemble; previously computed ABC baseline.',
               physics=plan['physical_model'], paper=plan['paper'], figure=FIGURE_URL, figure_sha256=FIGURE_SHA,
               paper_curve_source='v3 Figure 11 image; original training weights and original per-point arrays unavailable.',
               source_url='https://github.com/amanuelanteneh/ensemble-param-est', source_commit=plan['author_commit'],
               labels='labels.json', train=plan['train'], selection=plan['selection'], platform=platform.platform(),
               command=['python', 'research/quantum-paper-lab/directions/imaging-readout/scripts/ensemble_optomech_retrain.py',
                        '--device', read(result/'progress.json')['device']],
               baseline_run='../ensemble-optomech-abc-20261102/run.json', comparison='metrics.json',
               plan_sha256=sha(result/'training-plan.json'), baseline_sha256=sha(abc_dir/'metrics.json'),
               differences=[plan['targets'],plan['implementation_difference'],plan['original_model_trace'],
                            'ABC uses fixed per-trajectory random seeds.'])
    if complete:
        import torch
        weights = sorted((result/'cache').glob('member-*.pt'))
        assert len(weights)==10
        state = [torch.load(p, map_location='cpu', weights_only=True) for p in weights]
        assert len({s['signature'] for s in state})==1 and all(s['step']==64000 for s in state)
        run.update(executed_member_updates=[s['step'] for s in state], weights_sha256={p.name:sha(p) for p in weights},
                   test_trajectories=80000, predictions_sha256=sha(result/'cnn-predictions.npz'), torch=str(torch.__version__))
    write(result/'run.json', run)
    return metrics


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--result', type=Path, default=RESULT)
    parser.add_argument('--replay', action='store_true', help='Use archived predictions without weights')
    args = parser.parse_args()
    metrics = compare(args.result, replay=args.replay)
    print(json.dumps({k:v for k,v in metrics.items() if k in ('cnn','abc','common_cnn_lower_rmse')}))
