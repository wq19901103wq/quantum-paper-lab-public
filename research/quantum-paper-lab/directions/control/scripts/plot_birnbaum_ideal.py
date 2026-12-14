"""Overlay the yz or zz curves and show deviations in units of half a line width."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot(source, output, *, zz=False):
    drive = "z" if zz else "y"
    with source.open() as fp:
        data = list(csv.DictReader(fp))
    fig, axes = plt.subplots(2, 2, figsize=(11.4, 6.2), sharex=True,
                             gridspec_kw={'width_ratios': [1.36, 1]})
    fig.subplots_adjust(left=.09, right=.98, top=.81, bottom=.14, hspace=.18, wspace=.22)
    fig.text(.09, .93, 'Photon blockade in a two-mode cavity', size=17, weight='bold', color='#152f48')
    fig.text(.09, .88, f'Birnbaum et al. (2005)   /   Supplementary Fig. 1   /   {drive} input, z output',
             size=10, color='#476075')
    for (ax, err), key in zip(axes, ('log10_g2', 'T')):
        rows = [r for r in data if r['quantity'] == key]
        x = [float(r['x']) for r in rows]
        d = [float(r['delta'])/float(r['limit']) for r in rows]
        y = [float(r['paper']) for r in rows]
        sim = [float(r['computed']) for r in rows]
        if zz:
            # Individual vertices only; adjacent dash ends need not be connected.
            ax.scatter(x, y, s=20, edgecolors='#22799e', facecolors='none', label='Paper')
            ax.scatter(x, sim, s=8, color='#e07818', label='Simulation')
        else:
            ax.plot(x, y, color='#22799e', lw=2.6, label='Paper')
            ax.plot(x, sim, color='#e07818', lw=1.25, ls='--', label='Simulation')
        err.axhspan(-1, 1, color='#e3f3ec')
        err.axhline(0, color='#6b8895', lw=.7)
        err.scatter(x, d, s=8, color=['#bf372a' if abs(v) > 1 else '#22799e' for v in d])
        extent = max(2, 1.65 * max(map(abs, d))) if zz else 2
        err.set_ylim(-extent, extent)
        if extent <= 2:
            err.set_yticks([-1, 0, 1])
        n = sum(r['passed']=='True' for r in rows)
        criterion = 'passed both checks' if zz else 'within tolerance'
        err.text(.5, .93, f'{n} / {len(rows)} {criterion}', ha='center', va='top',
                 transform=err.transAxes, size=10, color='#1d4a42')
        for a in (ax, err):
            a.spines[['right', 'top']].set_visible(False)
            a.spines[['left', 'bottom']].set_color('#a5b3bc')
            a.tick_params(colors='#385466', labelsize=9)
            a.set_xlim(-1.56, 1.56)
            a.grid(axis='y', color='#bccbd4', alpha=.45, linewidth=.65)
            a.set_axisbelow(True)
    axes[0, 0].set_ylabel(r'$\log_{10}\, g^{(2)}_{yz}(0)$')
    axes[1, 0].set_ylabel(r'Transmission $T_{yz}$')
    if zz:
        axes[0, 0].set_ylabel(r'$\log_{10}\, g^{(2)}_{zz}(0)$')
        axes[1, 0].set_ylabel(r'Transmission $T_{zz}$')
    axes[0, 0].legend(loc='upper left', ncol=1, frameon=False, fontsize=9)
    axes[0, 1].set_title('Simulation − paper, in half line widths', fontsize=10, color='#385466')
    fig.text(.54, .044, r'Normalized probe detuning $(\omega_p-\omega_0)/g_0$', ha='center')
    fig.savefig(output, dpi=150, facecolor='white')
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--zz', action='store_true', help='plot the dashed same-polarization data')
    args = parser.parse_args()
    plot(args.source, args.output, zz=args.zz)
