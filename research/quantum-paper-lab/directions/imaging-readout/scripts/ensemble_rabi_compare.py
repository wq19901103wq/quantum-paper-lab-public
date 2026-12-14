"""Compare Anteneh et al. Fig. 7a and 7b with simulated results at each detuning."""
import argparse
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image


PAPER_IMAGE = 'https://arxiv.org/html/2509.10756v3/img/ood_rabi.png'
IMAGE_SHA = '2ad782533e476b88488175cf8328654e1b0a78adbdc013c84db0edf248f25aeb'
COLORS = {0.25: (31, 119, 180), 0.5: (255, 127, 14), 1: (44, 160, 44),
          1.5: (214, 39, 40), 1.75: (148, 103, 189)}
X_TICKS = [347, 669, 992, 1314, 1636]  # 0, 0.5, 1, 1.5, 2
Y_TICKS = [984, 719, 454, 189]  # 0.04, 0.06, 0.08, 0.10


def read_markers(rgb, color, delta, x_ticks, y_ticks, y_values, candidates, *, square=False):
    """Locate open markers at calibrated x positions, using only paper pixels."""
    mask = np.all(rgb == color, axis=2)
    dx, dy = np.meshgrid(np.arange(-14, 15), np.arange(-14, 15))
    radius = np.maximum(abs(dx), abs(dy)) if square else np.hypot(dx, dy)
    ring = (radius >= 11.7) & (radius <= 13.2)
    x = np.polyval(np.polyfit(np.arange(5)*.5, x_ticks, 1), delta)
    to_variance = np.polyfit(y_ticks, y_values, 1)
    values, scores = [], []
    for px in np.rint(x).astype(int):
        hit = mask[candidates[:, None]+dy[ring], px+dx[ring]].mean(axis=1)
        score = float(hit.max())
        center = np.median(candidates[hit == score])
        values.append(float(np.polyval(to_variance, center)) if score >= .40 else np.nan)
        scores.append(score)
    return np.array(values), scores


def compare(folder):
    """Digitize the original PNG and compare independent simulations at matching points."""
    figure = folder/'paper-fig7a.png'
    if hashlib.sha256(figure.read_bytes()).hexdigest() != IMAGE_SHA:
        raise ValueError('Axis calibration requires the arXiv v3 panel')
    rgb = np.asarray(Image.open(figure).convert('RGB'))
    sim = json.loads((folder/'simulation.json').read_text())
    summary, records = [], []
    fig, axes = plt.subplots(2, 5, figsize=(13, 5.4), sharex=True, sharey='row',
                             gridspec_kw={'height_ratios': [2.5, 1]}, layout='constrained')
    for i, (omega, color) in enumerate(COLORS.items()):
        rows = [r for r in sim['records'] if r['omega'] == omega]
        delta, local, se = (np.array([r[k] for r in rows]) for k in ('delta', 'mean', 'se'))
        assert np.allclose(delta, np.linspace(0, 2.1, 40))
        paper, scores = read_markers(rgb, color, delta, X_TICKS, Y_TICKS,
                                     [.04, .06, .08, .10], np.arange(45, 1125))
        sel = np.isfinite(paper)
        diff = local-paper
        summary.append(dict(omega=omega, matched_points=int(sel.sum()),
                            mean_paper_matched=float(paper[sel].mean()),
                            mean_simulated_matched=float(local[sel].mean()),
                            mean_difference=float(diff[sel].mean()),
                            mean_absolute_difference=float(abs(diff[sel]).mean()),
                            max_absolute_difference=float(abs(diff[sel]).max()),
                            all_40_mean_simulated=float(local.mean())))
        for j, row in enumerate(rows):
            records.append(dict(omega=omega, delta=float(delta[j]), simulation=row['mean'],
                                simulation_se=row['se'], paper=float(paper[j]) if sel[j] else None,
                                difference=float(diff[j]) if sel[j] else None,
                                ring_coverage=scores[j]))
        ax, res = axes[:, i]
        ax.set_title(r'$\Omega/\gamma = $' + f'{omega:g}' + (' (training)' if omega == 1 else ''))
        line, = ax.plot(delta, local, color='#145d79', lw=1.7, label='Independent simulation')
        mark, = ax.plot(delta[sel], paper[sel], 'o', mfc='none', mec='#a44220', ms=4.2,
                        mew=.9, label='Paper (digitized)')
        res.axhline(0, lw=.8, color='#839095')
        res.plot(delta, diff*1000, 'o-', color='#145d79', ms=2.4, lw=.8)
        res.set_xlabel(r'$\Delta/\gamma$')
        for axis in (ax, res):
            axis.set_xlim(-.07, 2.17)
            axis.set_xticks([0, 1, 2])
            axis.grid(axis='y', alpha=.22)
            axis.spines[['right', 'top']].set_visible(False)
    axes[0, 0].set_ylabel('Mean predictive variance')
    axes[1, 0].set_ylabel('Sim. − paper\n' + r'$(\times 10^{-3})$')
    fig.suptitle('Rabi-frequency shift  |  Anteneh et al., Fig. 7a', fontsize=15)
    fig.legend(handles=[line, mark], loc='outside lower center', ncol=2, frameon=False)
    fig.savefig(folder/'comparison.png', dpi=165)
    plt.close(fig)
    ref = [r for r in records if r['omega'] == 1]
    archive = np.array(sim['archived_omega1_mean'])
    archive_diff = np.array([r['simulation'] for r in ref])-archive
    metrics = dict(figure_url=PAPER_IMAGE, figure_sha256=IMAGE_SHA, paper_version='arXiv:2509.10756v3',
                   metric='Mean total predictive variance per detuning as plotted (gamma=1)',
                   x_tick_pixels=X_TICKS, y_tick_pixels=Y_TICKS, variance_per_pixel=.02/265,
                   obscured_marker_rule='ring coverage below 0.40; paper and difference are null',
                   difference='simulation minus digitized paper, using identical detunings',
                   omega1_archive=dict(mean=float(archive.mean()), mean_difference=float(archive_diff.mean()),
                                       max_absolute_difference=float(abs(archive_diff).max()),
                                       mean_absolute_difference=float(abs(archive_diff).mean())),
                   by_omega=summary, records=records)
    (folder/'metrics.json').write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')


def compare_jitter(folder, source):
    """Compare existing Fig. 7b simulations against the versioned panel, with its own axes."""
    sha = '098ff0a03bfcdc94fb37e34941ed0536e7c7ab79bacc6addd12706753c4f2280'
    figure = folder/'paper-fig7b.png'
    if hashlib.sha256(figure.read_bytes()).hexdigest() != sha:
        raise ValueError('Axis calibration requires the arXiv v3 Fig. 7b panel')
    rgb = np.array(Image.open(figure).convert('RGB'))
    rgb[:570, :625] = 255  # legend in upper left, above the five curves
    x_ticks = [422, 746, 1069, 1392, 1715]
    y_ticks = [1015, 817, 620, 422, 224]
    y_values = [.035, .040, .045, .050, .055]
    groups = json.loads(source.read_text())['records']
    assert [g['noise_sigma'] for g in groups] == [0, .2, .4, .6, .8]
    fig, ax = plt.subplots(figsize=(7.1, 4.6), layout='constrained')
    summary, records = [], []
    for group, color in zip(groups, COLORS.values()):
        sigma = group['noise_sigma']
        points = group['points']
        delta = np.array([p['delta'] for p in points])
        assert np.allclose(delta, np.linspace(0, 2.1, 40))
        local = np.array([p['total'] for p in points])
        paper, scores = read_markers(rgb, color, delta, x_ticks, y_ticks, y_values, np.arange(85, 1165))
        matched = np.isfinite(paper)
        diff = local[matched]-paper[matched]
        summary.append(dict(noise_sigma=sigma, matched_points=int(matched.sum()),
                            mean_paper_matched=float(paper[matched].mean()),
                            mean_simulated_matched=float(local[matched].mean()),
                            mean_difference=float(diff.mean()), mean_absolute_difference=float(abs(diff).mean()),
                            max_absolute_difference=float(abs(diff).max())))
        for j, p in enumerate(points):
            records.append(dict(noise_sigma=sigma, delta=p['delta'], simulation=p['total'],
                                paper=float(paper[j]) if matched[j] else None,
                                difference=float(local[j]-paper[j]) if matched[j] else None,
                                ring_coverage=scores[j]))
        line, = ax.plot(delta, local, color=np.array(color)/255, label=f'{sigma:g}')
        ax.plot(delta[matched], paper[matched], 'o', ms=4.7, mec=line.get_color(), mfc='none', mew=.9)
    ax.legend(title=r'Jitter $\sigma_\tau$', loc='upper left', frameon=False, ncol=5)
    fig.suptitle('Time jitter  |  Anteneh et al., Fig. 7b', fontsize=14)
    ax.set(xlabel=r'$\Delta/\gamma$', ylabel='Mean predictive variance')
    ax.set_title('Lines show the previous simulation. Circles show the paper data.', fontsize=9)
    ax.grid(axis='y', alpha=.2)
    ax.spines[['top', 'right']].set_visible(False)
    fig.savefig(folder/'comparison-7b.png', dpi=165)
    plt.close(fig)
    metrics = dict(figure_url='https://arxiv.org/html/2509.10756v3/img/ood_jitter.png',
                   figure_sha256=sha, local_source=source.parent.name+'/'+source.name,
                   local_source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                   metric='Mean total predictive variance per detuning (gamma=1)',
                   x_tick_pixels=x_ticks, y_tick_pixels=y_ticks, y_tick_values=y_values,
                   difference='existing simulation minus digitized paper, using identical detunings',
                   obscured_marker_rule='ring coverage below 0.40; paper and difference are null',
                   by_sigma=summary, records=records)
    (folder/'metrics-7b.json').write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result_folder', type=Path)
    parser.add_argument('--jitter-metrics', type=Path)
    args = parser.parse_args()
    compare(args.result_folder)
    if args.jitter_metrics:
        compare_jitter(args.result_folder, args.jitter_metrics)
