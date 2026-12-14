"""Compare independent Fig. 6 training, the published curves and the released models."""
from pathlib import Path
import platform

import numpy as np
from PIL import Image
import torch

from ensemble_adversarial_retrain import CLEAN, RESULT, AUTHOR_RUN, EXTRA_KERNEL, kernels
from ensemble_one_parameter import DATA, TEST, noisy_array, setup_worker
from ensemble_author_inference import sha
from ensemble_one_parameter_compare import predict, read, comparison
from ensemble_rabi_compare import plt, read_markers
from ensemble_two_parameter import KERNEL, SOURCE, save_json

ARCHIVE = RESULT.parent / 'ensemble-adversarial-20261102'
FIGURE = RESULT / 'paper-adv_ensemble.png'
FIGURE_SHA = 'f6f50ba8a5e1eb4bb1c2792d4c5b72cd1b56d251ce51fd1167aeb307f904384c'
X_TICKS = [371, 706, 1041, 1376, 1711]
Y_TICKS = [1178, 988, 799, 610, 421, 232]
Y_VALUES = [.1, .2, .3, .4, .5, .6]
COLORS = dict(single=(44, 160, 44), ensemble=(0, 0, 0),
              bayes_clean_500=(31, 119, 180), bayes_noisy_100=(255, 127, 14))
NAMES = dict(single='Ordinary single network', ensemble='Adversarial ensemble',
             bayes_clean_500='Bayes, clean input', bayes_noisy_100='Bayes, noisy input')


def read_figure(labels):
    assert sha(FIGURE) == FIGURE_SHA
    rgb = np.array(Image.open(FIGURE).convert('RGB'))
    rgb[85:545, 1050:1810] = 255  # legend, above the curves
    paper, coverage = {}, {}
    for method, color in COLORS.items():
        paper[method], coverage[method] = read_markers(
            rgb, color, labels, X_TICKS, Y_TICKS, Y_VALUES, np.arange(94, 1163),
            square=method.startswith('bayes'))
    assert all(np.isfinite(paper[method]).all() for method in ('single', 'ensemble'))
    return paper, coverage


def weights_and_budget(plan, clean):
    chosen = plan['trial']['trial']
    assert clean['chosen_trial'] == chosen and clean['candidate_count'] == 20
    name = f'trial-{chosen:02}'
    weights = {name: sha(CLEAN / f'{name}.pt')}
    assert weights[name] == clean['weights_sha256'][name]
    budget = 0
    for i, seed in enumerate(plan['member_seeds']):
        name = f'member-{i:02}'
        run = read(RESULT / f'{name}.json')
        assert run['seed'] == seed and run['batch'] == 128
        assert [row[0] for row in run['history']] == list(range(1, 147))
        assert run['epochs'] == plan['epochs'] == 146 and run['updates'] == 146 * 250
        weights[name] = sha(RESULT / f'{name}.pt')
        assert weights[name] == run['weights_sha256']
        budget += run['updates']
    assert len(set(weights.values())) == 11 and budget == 365000
    return weights, budget


def ensemble_gain(curves):
    single, ensemble = curves['single'], curves['ensemble']
    return dict(single_mean=float(single.mean()), ensemble_mean=float(ensemble.mean()),
                lower_rmse_at_points=int((ensemble < single).sum()),
                relative_reduction_percent=float(100 * (1 - ensemble.mean() / single.mean())))


def draw(labels, paper, local):
    fig, (original, curves, residual) = plt.subplots(
        1, 3, figsize=(15, 4.6), layout='constrained',
        gridspec_kw={'width_ratios': [1.22, 1.14, 1]})
    original.imshow(plt.imread(FIGURE))
    original.axis('off')
    original.set_title('Published Fig. 6')
    for name in ('single', 'ensemble', 'bayes_noisy_100', 'bayes_clean_500'):
        color = np.array(COLORS[name]) / 255
        network = name in ('single', 'ensemble')
        curves.plot(labels, local[name], '-' if network else '--', color=color,
                    label=NAMES[name], lw=1.8 if network else 1)
        curves.plot(labels, paper[name], 'o' if network else 's', ms=3.8, markerfacecolor='none',
                    markeredgewidth=.7, color=color)
        if network:
            residual.plot(labels, local[name] - paper[name], '.-', ms=4, lw=1.4,
                          color=color, label=NAMES[name])
    curves.set_title('Lines: local   /   markers: paper')
    residual.set_title('Retrained minus paper')
    residual.axhline(0, color='0.55', lw=.8)
    curves.set_ylabel(r'RMSE / $\gamma$')
    residual.set_ylabel(r'Difference in RMSE / $\gamma$')
    for ax in (curves, residual):
        ax.spines[['top', 'right']].set_visible(False)
        ax.set_xlabel(r'Detuning $\Delta/\gamma$')
        ax.legend(frameon=False, fontsize=8.5)
        ax.grid(axis='y', alpha=.2)
    fig.savefig(RESULT / 'comparison.png', dpi=150)
    plt.close(fig)


def main():
    setup_worker()
    plan = read(RESULT / 'training-plan.json')
    clean_plan, clean = (read(CLEAN / f) for f in ('training-plan.json', 'run.json'))
    weights, budget = weights_and_budget(plan, clean)
    assert clean_plan['trials'][clean_plan['winner']] == plan['trial']
    ref_run = read(ARCHIVE / 'run.json')
    identity = ref_run['identity']
    datafile = TEST / 'validation-trajectories-1D-delta-nsets-10000.npy'
    labelfile = TEST / 'validation-deltas-1D-delta-nsets-10000.npy'
    assert sha(datafile) == identity['data_hashes']['data'] and sha(labelfile) == identity['data_hashes']['labels']
    assert all(sha(DATA / name) == digest for name, digest in clean['input_sha256'].items() if name.endswith('_1D.npy'))
    labels = np.load(labelfile).reshape(-1)
    records = read(ARCHIVE / 'metrics.json')['records']
    np.testing.assert_array_equal(labels, [r['delta'] for r in records])
    np.testing.assert_allclose(labels, np.linspace(0, 2.1, 40))
    assert all(r['samples'] == 10000 for r in records)
    paper, coverage = read_figure(labels)
    assert identity['feature_sigma'] == .76 and identity['noise_seed'] == 42
    x = noisy_array(np.load(datafile, mmap_mode='r'), .76, 42, True).astype(np.float32)
    assert x.shape == (40, 10000, 48)
    preds, probes = predict(clean_plan, clean_plan['winner'], x, result=RESULT,
                            single_result=CLEAN, kernel=kernels().histogram)
    np.savez_compressed(RESULT / 'predictions.npz', delta=labels, **preds)
    local = {name: np.sqrt(((pred.astype('float64') - labels[:, None])**2).mean(axis=1) + 1e-8)
             for name, pred in preds.items()}
    archive = {name: np.sqrt(np.array([r['methods'][name]['rmse'] for r in records])**2 + 1e-8)
               for name in COLORS}
    local.update({k: v for k, v in archive.items() if k.startswith('bayes')})
    stats, rows = {}, []
    for k in COLORS:
        visible = np.isfinite(paper[k])
        stats[k] = dict(paper_points=int(visible.sum()),
                        local_all40_mean=float(local[k].mean()),
                        local_vs_paper=comparison(labels[visible], paper[k][visible], local[k][visible]),
                        archive_vs_paper=comparison(labels[visible], paper[k][visible], archive[k][visible]))
        if k in preds:
            stats[k]['local_vs_published_weights'] = comparison(labels, archive[k], local[k])
    for i, delta in enumerate(labels):
        row = dict(delta=float(delta), n=10000, methods={})
        for name in COLORS:
            p = paper[name][i]
            row['methods'][name] = dict(
                paper=float(p) if np.isfinite(p) else None, marker_coverage=coverage[name][i],
                local=float(local[name][i]), archived_reference=float(archive[name][i]),
                local_minus_paper=float(local[name][i] - p) if np.isfinite(p) else None)
        rows.append(row)
    gains = {k: ensemble_gain(c) for k, c in [('paper', paper), ('published_weights', archive), ('retrained', local)]}
    save_json(RESULT / 'metrics.json', dict(
        metric='RMSE/gamma per detuning. Mean is the equal-weight mean of 40 RMSEs. Lower is better.',
        difference='local minus reference; paper values are digitized',
        comparison=stats, ensemble_gain=gains, records=rows,
        figure=dict(sha256=FIGURE_SHA, x_ticks=X_TICKS, y_ticks=Y_TICKS, y_values=Y_VALUES,
                    rmse_per_pixel=float(abs(np.polyfit(Y_TICKS, Y_VALUES, 1)[0])),
                    readout='Ring or square coverage >= 0.40; obscured points left null; reference values never used for localization.')))
    draw(labels, paper, local)
    scripts = Path(__file__).resolve().parent.relative_to(Path.cwd())
    save_json(RESULT / 'run.json', dict(
        status='passed', training_performed=True, paper_reproduced=False,
        scope='Fig. 6: independent adversarial ensemble training, independently retrained clean single on identical jittered test trajectories',
        paper_version=ref_run['paper_version']+'#S3.F6', figure_url=ref_run['paper_version']+'/img/adv_ensemble.png',
        source_url=ref_run['source_url'], source_commit=ref_run['source_commit'], model_archive=ref_run['model_archive'],
        test_archive=ref_run['test_archive'], source_sha256={f: sha(SOURCE / f) for f in
        ('ml/models.py','ml/layers.py','ml/train.py','ml/data.py','ml/loss.py','ensemble_train.ipynb','plots.ipynb')},
        single_author_model=plan['trial']['run_id'], ensemble_author_model=AUTHOR_RUN.name,
        physics=clean['physics'], train=plan['train_n'], validation=plan['val_n'], test_shape=list(x.shape),
        train_delta=clean['train_delta'], test_delta=clean['test_delta'], epsilon=plan['epsilon'],
        selection=plan['selection'], member_seeds=plan['member_seeds'], members=10, epochs_each=146, batch=128,
        updates=budget, clean_search_reused=clean['budget']['trial_updates'], clean_single_run=str(CLEAN.relative_to(RESULT.parent)),
        local_precision='CPU float32, independently initialized; original GPU autocast',
        bayes='Reused analytic noiseless likelihood evaluated on clean (500 grid) and jittered (100 grid) records.',
        test_noise=dict(sigma=.76, numpy_randomstate_seed=42, lower_clip=.001),
        input_sha256=clean['input_sha256'], weights_sha256=weights, initial_training_probes='Each member JSON records comparison to native autograd and one Adam step.',
        per_model_forward_probe_max=probes, paper_figure_sha256=FIGURE_SHA,
        training_plan_sha256=sha(RESULT/'training-plan.json'), kernel_sha256=[sha(KERNEL),sha(EXTRA_KERNEL)],
        archive_metrics_sha256=sha(ARCHIVE/'metrics.json'), predictions_sha256=sha(RESULT/'predictions.npz'),
        platform=platform.platform(), torch=torch.__version__, numpy=np.__version__,
        command=['python', str(scripts / 'ensemble_adversarial_compare.py')],
        commands=[f'python {scripts}/ensemble_adversarial_retrain.py --workers 5', f'python {scripts}/ensemble_adversarial_compare.py']))
    print(gains, flush=True)


if __name__ == '__main__':
    main()
