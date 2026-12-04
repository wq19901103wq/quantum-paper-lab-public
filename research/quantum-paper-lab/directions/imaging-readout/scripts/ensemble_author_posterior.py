"""Recompute 2509.10756v3 Figs. 8/9 using released weights and notebook inputs.

The notebook takes the first 100 trajectories per detuning, whereas the paper
says 100 random trajectories. Preserve that choice and report finite-grid
normalization separately from mixture mass outside the Bayesian prior.
"""
import argparse
import importlib.util
import json
import platform
import resource
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import torch
from scipy.special import ndtr

from ensemble_author_inference import load_neural_classes, sha


def posterior(author, observations, grid):
    density = author.compute_waiting_time(observations[:, :, None], 1., grid[None, None, :])
    if np.any(density < 0) or not np.isfinite(density).all():
        raise ValueError('Negative or nonfinite waiting-time density')
    with np.errstate(divide='ignore'):
        loglik = np.log(density).sum(axis=1)
    loglik[:, (grid < 0) | (grid > 5)] = -np.inf
    if not np.isfinite(loglik).any(axis=1).all():
        raise ValueError('No posterior support')
    weights = np.exp(loglik - loglik.max(axis=1, keepdims=True))
    return weights / np.trapz(weights, grid, axis=1)[:, None]


def overlap(p, q):
    # Exact normalization used by notebook cell 3, without squaring F.
    p = p / p.sum(axis=-1, keepdims=True)
    q = q / q.sum(axis=-1, keepdims=True)
    return np.sqrt(p * q).sum(axis=-1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'data', 'labels', 'ensemble', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    begin = time.perf_counter()
    torch.set_num_threads(1)
    omissions = load_neural_classes(a.source.resolve())
    spec = importlib.util.spec_from_file_location('author_bayes', a.source/'ml/bayes.py')
    author = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(author)
    model = torch.load(a.ensemble, map_location='cpu', weights_only=False).eval()
    raw = np.load(a.data, mmap_mode='r')
    labels = np.load(a.labels)
    assert raw.shape == (40, 10000, 48) and labels.shape == (40,)
    assert len(model.models) == 10
    np.testing.assert_allclose(labels, np.linspace(0, 2.1, 40), atol=1e-14, rtol=0)
    grid = np.linspace(-2, 5.5, 1000)
    # Compare to the author's literal loop, including the prior boundary.
    probes = raw[[0, 10, 19, 39], [0, 0, 1, 0]]
    reference = np.array([author.compute_bayes_posterior(t, grid) for t in probes])
    actual = posterior(author, probes, grid)
    np.testing.assert_allclose(actual, reference, atol=1e-12, rtol=1e-12)
    arrays = {name: np.empty((40, 100)) for name in
              ['overlap', 'integral_overlap', 'mass_outside_prior', 'mass_outside_grid']}
    arrays.update(component_mean=np.empty((40, 100, 10)),
                  component_variance=np.empty((40, 100, 10)))
    records, examples = [], {}
    for k, delta in enumerate(labels):
        observations = raw[k, :100]
        with torch.inference_mode():
            batch = torch.tensor(observations, dtype=torch.float32)
            out = np.stack([m(batch).numpy() for m in model.models], axis=1).astype(float)
        mu, variance = out[:, :, 0], out[:, :, 1]
        assert np.isfinite(out).all() and np.all(variance > 0)
        sd = np.sqrt(variance)
        components = np.exp(-.5*((grid[None, None, :]-mu[:, :, None])/sd[:, :, None])**2)
        components /= np.sqrt(2*np.pi)*sd[:, :, None]
        mixture = components.mean(axis=1)
        bayes = posterior(author, observations, grid)
        coef = overlap(bayes, mixture)
        # cell 14 divides by 1/10 rather than multiplying: normalization cancels it.
        np.testing.assert_allclose(coef, overlap(bayes, components.sum(axis=1)*10), atol=1e-14)
        arrays['overlap'][k] = coef
        arrays['integral_overlap'][k] = np.trapz(np.sqrt(bayes*mixture), grid, axis=1)
        arrays['mass_outside_prior'][k] = (ndtr(-mu/sd)+ndtr((mu-5)/sd)).mean(axis=1)
        arrays['mass_outside_grid'][k] = (ndtr((-2-mu)/sd)+ndtr((mu-5.5)/sd)).mean(axis=1)
        arrays['component_mean'][k], arrays['component_variance'][k] = mu, variance
        row = dict(delta=float(delta), samples=100, mean_overlap=float(coef.mean()),
                   sd_overlap=float(coef.std(ddof=1)), min_overlap=float(coef.min()),
                   mean_mass_outside_prior=float(arrays['mass_outside_prior'][k].mean()))
        records.append(row)
        if k in (0, 19):
            j = 1  # original Fig.8 selection; an extra boundary example uses same index.
            examples[str(k)] = dict(delta=float(delta), sample_index=j, overlap=float(coef[j]))
            np.savez_compressed(a.output/f'example-{k:02d}.npz', grid=grid, bayes=bayes[j],
                                mixture=mixture[j], components=components[j])
        print(json.dumps(row), flush=True)
    np.savez_compressed(a.output/'posteriors.npz', delta=labels,
                        sample_indices=np.arange(100), grid=grid, **arrays)
    # The archived notebook supplies these component values and a rounded F.
    expected_mean = [1.1387523412704468,1.1351605653762817,1.136767864227295,
                     1.129865050315857,1.1496189832687378,1.1449384689331055,
                     1.2291829586029053,1.0890166759490967,1.1479811668395996,1.1737151145935059]
    expected_var = [.02633868157863617,.027105240151286125,.027727406471967697,
                    .028574854135513306,.028165146708488464,.027203748002648354,
                    .031729795038700104,.029231207445263863,.029022015631198883,.030133243650197983]
    comparisons = dict(author_posterior_max_abs=float(abs(actual-reference).max()),
        archived_example_mean_max_abs=float(abs(arrays['component_mean'][19,1]-expected_mean).max()),
        archived_example_variance_max_abs=float(abs(arrays['component_variance'][19,1]-expected_var).max()),
        archived_example_rounded_overlap=.9869,
        local_example_overlap=examples['19']['overlap'])
    np.testing.assert_allclose(arrays['component_mean'][19,1], expected_mean, atol=1e-6, rtol=0)
    np.testing.assert_allclose(arrays['component_variance'][19,1], expected_var, atol=1e-7, rtol=0)
    assert round(examples['19']['overlap'],4) == .9869
    metrics = dict(primary_metric='Mean Bhattacharyya coefficient F, not F squared; per detuning',
        records=records, examples=examples, comparisons=comparisons,
        summary=dict(mean_overlap=float(arrays['overlap'].mean()),
            min_point_mean=float(min(r['mean_overlap'] for r in records)),
            max_point_mean=float(max(r['mean_overlap'] for r in records)),
            max_mass_outside_grid=float(arrays['mass_outside_grid'].max()),
            max_discrete_integral_difference=float(abs(arrays['overlap']-arrays['integral_overlap']).max())),
        paper_reproduced=False,
        scope='Author frozen weights; notebook first 100 trajectories per detuning; no retraining')
    (a.output/'metrics.json').write_text(json.dumps(metrics,indent=2))
    fig, ax = plt.subplots(1,3,figsize=(15,4.1),layout='constrained')
    for panel,k in zip(ax[:2], [0,19]):
        z = np.load(a.output/f'example-{k:02d}.npz')
        for i,c in enumerate(z['components']):
            panel.plot(grid,c,color='.7',lw=.7,label='Components' if i==0 else None)
        panel.plot(grid,z['mixture'],color='black',label='Ensemble')
        panel.plot(grid,z['bayes'],color='tab:orange',label='Bayes')
        panel.set(xlim=(-.6,1.1) if k==0 else (.25,2.25),xlabel=r'$\Delta/\gamma$',ylabel='Density',
                  title=f"Input detuning={labels[k]:.3f}, F={examples[str(k)]['overlap']:.4f}")
    ax[0].legend(fontsize=8)
    ax[2].plot(labels,arrays['overlap'].mean(axis=1),'o-',ms=3)
    ax[2].set(xlabel=r'True $\Delta/\gamma$',ylabel='Mean overlap F',ylim=(0,1.01),
              title='First 100 trajectories / detuning')
    fig.savefig(a.output/'comparison.png',dpi=180)
    plt.close(fig)
    run = dict(status='passed', command=sys.argv, paper_reproduced=False, training_performed=False,
        scope=metrics['scope'], source_url='https://github.com/amanuelanteneh/ensemble-param-est',
        source_commit='b1affcb7c6033c2c6a18d5e772130c730afae471',
        paper_version='https://arxiv.org/html/2509.10756v3',
        test_archive='https://doi.org/10.5281/zenodo.8305509',
        model_archive='https://doi.org/10.5281/zenodo.17014659',
        input_hashes={n:sha(getattr(a,n)) for n in ['data','labels','ensemble']},
        source_hashes={str(n):sha(a.source/n) for n in
                       [Path('ml/models.py'),Path('ml/bayes.py'),Path('posterior_plots.ipynb')]},
        compatibility_omissions=omissions, grid=[-2,5.5,1000], prior=[0,5], omega=1,gamma=1,
        selected_indices=list(range(100)), example_indices=[19,1],
        limitations=['Paper says random 100; notebook first 100 retained; original selection seed absent',
          'Coefficient renormalizes both sampled densities by sums on finite grid',
          'Gaussian mixture not truncated at prior boundary; tails reported separately',
          'Notebook n_grid=500 argument unused; x_vals determines 1000 likelihood points',
          'Full Fig.9 numerical author cache unavailable; only example archived output compared'],
        torch=torch.__version__,numpy=np.__version__,platform=platform.platform(),
        wall_seconds=time.perf_counter()-begin,
        peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024))
    (a.output/'run.json').write_text(json.dumps(run,indent=2))
    print(json.dumps(metrics['summary']),flush=True)


if __name__=='__main__':
    main()
