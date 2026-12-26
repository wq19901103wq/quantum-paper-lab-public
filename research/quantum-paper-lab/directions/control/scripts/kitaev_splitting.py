"""Finite open Kitaev wire, Eqs. (4)–(15), and closed-ring parity checks."""
import argparse
import csv
import json
import math
from pathlib import Path

import mpmath as mp
import numpy as np
from scipy.linalg import eigh

from kitaev_majorana_wire import BASE, majorana_matrix, x_pm


def block(n, w=1, mu=.5, delta=.8, ring=False):
    """Odd rows, even columns of A. Excitations are the singular values of B."""
    b = majorana_matrix(n, w, mu, delta)[::2, 1::2]
    if ring:
        b[0, -1], b[-1, 0] = -w-delta, -w+delta
    return b


def splitting(n, mu):
    """Exact integer continuant for 10 B, using only the input matrix entries."""
    b = block(n, mu=mu)
    a = np.rint(10*b).astype(int)
    if not np.allclose(a/10, b, atol=1e-15, rtol=0):
        raise ValueError("wire parameters must be multiples of 0.1")
    prev, det = 1, int(a[0, 0])
    for j in range(1, n):
        det, prev = int(a[j, j])*det - int(a[j, j-1]*a[j-1, j])*prev, det
    s = np.linalg.svd(b, compute_uv=False)
    return abs(det) / 10**n / math.prod(s[:-1]), float(s[-1])


def direct_svd(n):
    """High precision cross-check without any determinant or characteristic roots."""
    with mp.workdps(80):
        b = mp.matrix(n)
        for j in range(n):
            b[j, j] = mp.mpf('-.5')
            if j:
                b[j, j-1], b[j-1, j] = mp.mpf('-1.8'), mp.mpf('-.2')
        return float(mp.svd_r(b, compute_uv=False)[n-1])


def log_fit(lengths, gaps):
    return float(-1/np.polyfit(lengths, np.log(gaps), 1)[0])


def fit(lengths, gaps):
    """Estimate the envelope and the folded frequency from the gaps alone."""
    # Squared data have three exponential bases r² and r² exp(±2ik).
    # Their product is the oldest coefficient of the third-order recurrence.
    if np.any(gaps <= 0):
        raise ValueError("this fit requires strictly positive gaps")
    rows = np.lib.stride_tricks.sliding_window_view(np.square(gaps), 4)
    rows = rows / rows.max(axis=1, keepdims=True)
    (c, _, a), _, rank, _ = np.linalg.lstsq(rows[:, :3], rows[:, 3], rcond=None)
    if rank != 3 or not 0 < c < 1:
        raise ValueError("no decaying oscillatory fit")
    r = c**(1/6)
    k = .5 * math.acos((a/r**2 - 1)/2)
    amp = np.mean(gaps / (r**lengths * abs(np.sin((lengths+1)*k))))
    return dict(window=[int(lengths[0]), int(lengths[-1])], r=r, k=k, amplitude=amp,
                length=-1/math.log(r), plain_length=log_fit(lengths, gaps))


def sector_check(n, mu=.5, delta=.8):
    """Eq. (4) on occupation bits. Adjacent 01↔10 hops, 00↔11 pairs."""
    low = []
    for parity in (0, 1):
        index = {s: s >> 1 for s in range(1 << n) if s.bit_count() % 2 == parity}
        h = np.zeros((len(index), len(index)))
        for s, i in index.items():
            h[i, i] = -mu*(s.bit_count()-n/2)
            for j in range(n-1):
                pair = (s >> j) & 3
                h[i, index[s ^ (3 << j)]] = -1 if pair in (1, 2) else -delta
        low.append(eigh(h, eigvals_only=True, subset_by_index=[0, 1]).tolist())
    gap = abs(low[0][0] - low[1][0])
    single = float(np.linalg.svd(block(n, mu=mu, delta=delta), compute_uv=False)[-1])
    return dict(L=n, mu=mu, delta=delta, even=low[0], odd=low[1], gap=gap,
                single=single, difference=gap-single,
                opposite=max(pair[0] for pair in low) < min(pair[1] for pair in low))


def bulk_check(w, mu, delta):
    energies, errors, signs = [], [], []
    for n in (24, 25, 49):
        b = block(n, w, mu, delta, ring=True)
        q = 2*np.pi*np.arange(n)/n
        theory = np.hypot(2*w*np.cos(q)+mu, 2*delta*np.sin(q))
        s = np.linalg.svd(b, compute_uv=False)
        errors.append(float(max(abs(s[::-1]-np.sort(theory)))))
        energies.append(float(s[-1]))
        # In the original interleaved ordering Pf A = det B.
        signs.append(int(np.linalg.slogdet(b)[0]) if s[-1] > 1e-12 else None)
    critical = abs(mu) == 2*abs(w)
    number = None if None in signs else math.prod(signs)
    pf = None if critical else int(np.sign((mu+2*w)*(mu-2*w)))
    normal = None if critical else (-1)**abs(int(-2*w-mu < 0) - int(2*w-mu < 0))
    return dict(w=w, mu=mu, delta=delta, ring_gaps=energies, parities=signs,
                max_error=max(errors), number=number, pf=pf, normal=normal,
                passed=max(errors) < 1e-12 and number == pf == normal and
                (energies[0] < 1e-12 if critical else min(energies) > 1e-12))


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    lengths = np.arange(8, 97)
    gaps, plain = np.array([splitting(int(n), .5) for n in lengths]).T
    control = np.array([splitting(int(n), 1.5)[0] for n in lengths])
    old = json.loads((BASE / 'metrics.json').read_text())
    original = np.array([row['min_excitation'] for row in old['splitting_vs_L']])
    legacy_error = float(max(abs(original-gaps[:7])))
    high = []
    for n in (10, 32, 64, 96):
        ref = direct_svd(n)
        high.append(dict(L=n, direct=ref, relative_error=abs(gaps[n-8]/ref-1)))

    windows = []
    for lo, hi in ((16, 32), (32, 64), (64, 96), (16, 96)):
        mask = (lengths >= lo) & (lengths <= hi)
        windows.append(fit(lengths[mask], gaps[mask]))
    first = windows[0]
    envelope = first['amplitude'] * first['r']**lengths
    predicted = envelope * abs(np.sin((lengths+1)*first['k']))
    held_out = lengths > 32
    rel = abs(predicted[held_out]/gaps[held_out]-1)
    with output.with_name('splitting.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['L', 'gap', 'direct_float64', 'envelope', 'predicted', 'gap_mu1.5'])
        writer.writerows(zip(lengths, gaps, plain, envelope, predicted, control, strict=True))

    # Only now evaluate the reference lengths and profiles from Eq. (14).
    xp, xm = x_pm(1, .5, .8)
    target = -1/math.log(max(abs(xp), abs(xm)))
    for result in windows:
        result['difference'] = result['length'] - target
    real_target = -1/math.log(max(map(abs, x_pm(1, 1.5, .8))))
    tail = lengths >= 64
    real_fit = log_fit(lengths[tail], control[tail])
    modes = xp**np.arange(1, 15) - xm**np.arange(1, 15)
    modes /= np.linalg.norm(modes)
    u, _, vh = np.linalg.svd(block(14))
    overlaps = [abs(np.vdot(modes, u[:, -1])), abs(np.vdot(modes[::-1], vh[-1]))]
    trivial = float(np.linalg.svd(block(20, mu=3), compute_uv=False)[-1])
    special = majorana_matrix(20, 1, 0, 1)
    free = np.flatnonzero(~special.any(axis=0)).tolist()
    nullity = 40 - int(np.linalg.matrix_rank(special))
    metal = abs(2*math.cos(math.acos(-.5/2))+.5)
    bulk = [bulk_check(w, mu, delta) for w in (-1, 1) for delta in (.8, .1)
            for mu in (-3, -2, -.5, .5, 2, 3)]
    sectors = [sector_check(n) for n in range(6, 11)] + [sector_check(8, 0, 1)]
    checks = dict(bulk=all(row['passed'] for row in bulk) and metal < 1e-12,
                  boundary=min(overlaps) > 1-1e-9 and trivial > .1 and free == [0, 39] and nullity == 2,
                  parity=all(row['opposite'] and abs(row['difference']) < 1e-12 for row in sectors),
                  precision=legacy_error < 1e-12 and all(row['relative_error'] < 1e-9 for row in high),
                  decay=all(abs(row['difference']) < 1e-9 for row in windows)
                  and max(rel) < 1e-9 and abs(real_fit-real_target) < 1e-9)
    metrics = dict(paper_reproduced=all(checks.values()), checks=checks, bulk=bulk, metal_gap=metal,
                   overlaps=overlaps, trivial_gap=trivial, free_indices_zero_based=free, nullity=nullity,
                   sectors=sectors, original_max_error=legacy_error, high_precision=high,
                   original_fit=log_fit(lengths[:7], original), short_fit=log_fit(lengths[:7], gaps[:7]),
                   short_prediction_fit=log_fit(lengths[:7], predicted[:7]),
                   short_envelope_fit=log_fit(lengths[:7], envelope[:7]),
                   short_relative_errors=(predicted[:7]/gaps[:7]-1).tolist(),
                   target=target, windows=windows, held_out_count=len(rel),
                   held_out_max_relative_error=max(rel), worst_L=int(lengths[held_out][rel.argmax()]),
                   control=dict(mu=1.5, target=real_target, length=real_fit, difference=real_fit-real_target))
    output.write_text(json.dumps(metrics, default=lambda x: x.item(), indent=2, allow_nan=False)+'\n')
    if plot:
        draw(output, lengths, gaps, envelope, predicted, plain)
    return metrics


def draw(output, lengths, gaps, envelope, predicted, plain):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(9, 6), sharex=True, layout='constrained')
    ax.semilogy(lengths, gaps, '.', color='#125d81', label='Open-chain splitting')
    ax.semilogy(lengths, envelope, color='#be512b', label='Envelope fitted at L = 16–32')
    ax.semilogy(lengths, plain, 'x', ms=3, color='#868586', label='Direct double-precision SVD')
    ax.set(ylabel='Energy difference / |w|', title='Kitaev wire     w = 1,   μ = 0.5,   Δ = 0.8')
    ax.legend(fontsize=9, ncol=1)
    bx.plot(lengths, predicted/envelope, color='#be512b', lw=1, label='Predicted modulation')
    bx.plot(lengths, gaps/envelope, '.', color='#125d81', label='Computed ratio')
    bx.set(xlabel='Chain length L (sites)', ylabel='Splitting / envelope', ylim=(-.05, 1.3))
    bx.legend(loc='upper right', ncol=2, fontsize=9)
    for panel in (ax, bx):
        panel.axvspan(16, 32, color='#3d8c71', alpha=.09)
        panel.axvline(32.5, color='#777777', lw=.8, ls='--')
        panel.spines[['top', 'right']].set_visible(False)
    fig.savefig(output.with_name('splitting.png'), dpi=155)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--plot', action='store_true')
    args = parser.parse_args()
    print(run(args.output, args.plot)['checks'])
