"""Joint Fig.16 feasibility: upper c0/cz strokes plus lower max-transfer strokes.

Paper: "Neural-network-based design and implementation of fast and robust quantum
gates" (Phys. Rev. Applied 26, 034070 (2026), DOI 10.1103/4zzl-qbsf), Fig. 16.
Reuses the equal-segment two-level propagator and maximum-transfer formula of
scripts/robust_lower.py.  All nine saved local composite searches are propagated;
the training-selected seeds (3->17, 4->17, 5->29) stay fixed and frequency-wise
seed mixing is disallowed.  For every seed three metrics are judged together on
every readable frequency:

  * c0  inside the upper-panel stroke centre +/- half linewidth,
  * cz  inside the upper-panel stroke centre +/- half linewidth,
  * P   = max transfer of U Z(beta) U inside the lower-panel filled stroke.

Step 1 derives the pulse-independent allowed interval of P = 4 s (1-s),
s = c0^2+cz^2, from the upper half linewidth and counts how many readable lower
strokes intersect it (internal consistency of the published figure).  Step 2
propagates each candidate and reports the joint pass rate plus, per length,
whether any single candidate can pass the whole curve.

Python 3 standard library only.  Runs from directions/control:
    python3 -B scripts/robust_joint.py --output results/robust-joint-20261215/metrics.json
Writes metrics.json at --output and comparison.csv in the same directory.
"""
import argparse
import cmath
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SELECTED = {'3': 17, '4': 17, '5': 29}
SEEDS = (17, 29, 43)
LENGTHS = ('3', '4', '5')
LOWER_FREQUENCIES = range(-22, 50)
UPPER_FREQUENCIES = range(-50, 51)
HALF_WIDTH = 0.767 / (2 * 38.078)          # upper stroke half linewidth, scaled
RT2 = 2.0 ** -0.5
DEFAULT_COMPOSITE = ROOT / 'results/robust-composite-20261102'
DEFAULT_UPPER = ROOT / 'results/robust-response-20261215/reference.csv'
DEFAULT_LOWER = ROOT / 'results/robust-lower-20261215/reference.csv'
DEFAULT_FIG16 = ROOT / 'results/robust-response-20261215/figure16.csv'


# --------------------------------------------------------------------------- #
# propagation (identical formulas to robust_lower.py)                          #
# --------------------------------------------------------------------------- #
def mul(a, b):
    """Complex 2x2 matrix product a @ b."""
    return tuple(sum(a[2 * i + k] * b[2 * k + j] for k in range(2))
                 for i in range(2) for j in range(2))


def propagate_delta(parameters, delta):
    """Exact equal-segment propagation at dimensionless detuning delta."""
    if (len(parameters) < 2 or len(parameters) % 2 or
            not all(math.isfinite(v) for v in parameters) or not math.isfinite(delta)):
        raise ValueError('finite amplitude/phase pairs required')
    n = len(parameters) // 2
    dt = 2 * math.pi / n
    u = (1, 0, 0, 1)
    for a, phase in zip(parameters[:n], parameters[n:]):
        r = math.hypot(a, delta)
        angle = r * dt / 2
        scale = math.sin(angle) / r if r else dt / 2
        c = math.cos(angle)
        h = a * cmath.exp(-1j * phase)
        segment = (c + 1j * scale * delta, -1j * scale * h,
                   -1j * scale * h.conjugate(), c - 1j * scale * delta)
        u = mul(segment, u)
    z = (cmath.exp(-1j * delta * math.pi / 2), 0, 0, cmath.exp(1j * delta * math.pi / 2))
    return mul(z, mul(u, z))


def propagate(parameters, mhz):
    """Propagation at a physical frequency in MHz (identical to robust_lower.propagate)."""
    return propagate_delta(parameters, .06 * mhz)


def coefficients(parameters, mhz):
    """(c0, cz) from U = c0 I - i(cx sx + cy sy + cz sz)."""
    u = propagate(parameters, mhz)
    return (u[0] + u[3]).real / 2, (u[3] - u[0]).imag / 2


def maximum_transfer(u):
    """Max 0->1 transfer of U Z(beta) U over beta."""
    a, b = u[2] * u[0], u[3] * u[2]
    return (abs(a) + abs(b)) ** 2


def transfer_from_components(c0, cz):
    s = c0 * c0 + cz * cz
    return 4 * s * (1 - s)


def inferred_interval(c0, cz, tolerance):
    """Pulse-independent P interval from the upper stroke box c0,cz +/- tolerance."""
    lo = sum(max(0, abs(v) - tolerance) ** 2 for v in (c0, cz))
    hi = min(1, sum((abs(v) + tolerance) ** 2 for v in (c0, cz)))
    if lo > hi:
        raise ValueError('upper component box incompatible with SU(2)')
    fun = lambda s: 4 * s * (1 - s)
    return min(fun(lo), fun(hi)), (1. if lo <= .5 <= hi else max(fun(lo), fun(hi)))


def training_loss(parameters):
    """Mean L = cz^2+(c0-1/sqrt2)^2 over the 65-point uniform grid on [-0.8,1.1]."""
    step = 1.9 / 64
    total = 0.
    for i in range(65):
        delta = -.8 + i * step
        c0, cz = coefficients(parameters, delta / .06)
        total += cz * cz + (c0 - RT2) ** 2
    return total / 65


# --------------------------------------------------------------------------- #
# input readers                                                                #
# --------------------------------------------------------------------------- #
def read_upper(path):
    with Path(path).open(newline='') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ['scheme', 'component', 'MHz', 'paper']:
            raise ValueError('upper reference columns must be scheme,component,MHz,paper')
        out = {}
        for row in reader:
            n, comp, f = row['scheme'], row['component'], int(row['MHz'])
            if n not in LENGTHS:
                continue  # the 'neural' trace is not part of this joint analysis
            if comp not in ('c0', 'cz') or not -50 <= f <= 50 or (n, comp, f) in out:
                raise ValueError('unexpected or duplicate upper reference row')
            out[n, comp, f] = float(row['paper'])
    if len(out) != 3 * 2 * 101:
        raise ValueError('upper reference must cover 3/4/5 c0 and cz on -50..50')
    return out


def read_lower(path):
    with Path(path).open(newline='') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ['scheme', 'MHz', 'low', 'high']:
            raise ValueError('lower reference columns must be scheme,MHz,low,high')
        out = {}
        for row in reader:
            n, f = row['scheme'], int(row['MHz'])
            if n not in LENGTHS or not -22 <= f <= 49 or (n, f) in out:
                raise ValueError('duplicate or out-of-grid lower reference')
            lo, hi = row['low'].strip(), row['high'].strip()
            if bool(lo) != bool(hi):
                raise ValueError('both lower bounds must be blank or present')
            out[n, f] = None if not lo else (float(lo), float(hi))
    if set(out) != {(n, f) for n in LENGTHS for f in LOWER_FREQUENCIES}:
        raise ValueError('lower reference requires all 216 grid rows')
    return out


def read_figure16(path):
    """Archived per-point computed c0/cz for the three selected seeds (verification)."""
    found = {}
    with Path(path).open(newline='') as stream:
        for row in csv.DictReader(stream):
            if row['scheme'] in LENGTHS:
                found[int(row['scheme']), row['component'], int(row['MHz'])] = float(row['computed'])
    return found


def load_searches(composite):
    rows = {}
    for n in LENGTHS:
        for seed in SEEDS:
            path = composite / f'search-n{n}-seed{seed}.json'
            saved = json.loads(path.read_text())
            if str(saved['n']) != n or saved['seed'] != seed or len(saved['parameters']) != 2 * int(n):
                raise ValueError('archive selection mismatch')
            rows[n, seed] = saved['parameters']
    return rows


def _tiny_summary(seed, counts, abs_err, upper_readable):
    return dict(
        c0_within=counts['c0'], cz_within=counts['cz'], p_within=counts['p'],
        joint_within=counts['joint'],
        mae_c0=sum(abs_err['c0']) / len(abs_err['c0']),
        mae_cz=sum(abs_err['cz']) / len(abs_err['cz']),
        mae_p=sum(abs_err['p']) / len(abs_err['p']),
        max_abs_c0=max(abs_err['c0']), max_abs_cz=max(abs_err['cz']),
        max_abs_p=max(abs_err['p']),
        worst_c0_mhz=LOWER_FREQUENCIES[abs_err['c0'].index(max(abs_err['c0']))],
        worst_cz_mhz=LOWER_FREQUENCIES[abs_err['cz'].index(max(abs_err['cz']))],
        worst_p_mhz=LOWER_FREQUENCIES[abs_err['p'].index(max(abs_err['p']))],
        passes_all_readable=(counts['joint'] == upper_readable))


# --------------------------------------------------------------------------- #
# main calculation                                                             #
# --------------------------------------------------------------------------- #
def calculate(output, composite=DEFAULT_COMPOSITE, upper=DEFAULT_UPPER,
              lower=DEFAULT_LOWER, figure16=DEFAULT_FIG16):
    composite, upper, lower, figure16 = (Path(x) for x in (composite, upper, lower, figure16))
    upper_ref = read_upper(upper)
    lower_ref = read_lower(lower)
    archived = read_figure16(figure16)
    params = load_searches(composite)

    # Step 1: pulse-independent interval and internal compatibility of the figure.
    step1 = {}
    for n in LENGTHS:
        readable = compatible = 0
        for f in LOWER_FREQUENCIES:
            bounds = lower_ref[n, f]
            if bounds is None:
                continue
            readable += 1
            ilo, ihi = inferred_interval(upper_ref[n, 'c0', f], upper_ref[n, 'cz', f], HALF_WIDTH)
            if max(ilo, bounds[0]) <= min(ihi, bounds[1]) + 1e-15:
                compatible += 1
        step1[n] = {'readable': readable, 'internal_compatible': compatible}

    # Step 2: per-seed propagation, three metrics simultaneously.
    points, per_scheme = [], {}
    for n in LENGTHS:
        readable = step1[n]['readable']
        seeds_info = {}
        for seed in SEEDS:
            p = params[n, seed]
            counts = {'c0': 0, 'cz': 0, 'p': 0, 'joint': 0}
            abs_err = {'c0': [], 'cz': [], 'p': []}
            for f in LOWER_FREQUENCIES:
                bounds = lower_ref[n, f]
                if bounds is None:
                    continue
                c0, cz = coefficients(p, f)
                pval = maximum_transfer(propagate(p, f))
                pc0, pcz = upper_ref[n, 'c0', f], upper_ref[n, 'cz', f]
                c0_in = abs(c0 - pc0) <= HALF_WIDTH
                cz_in = abs(cz - pcz) <= HALF_WIDTH
                p_in = bounds[0] <= pval <= bounds[1]
                joint = c0_in and cz_in and p_in
                ilo, ihi = inferred_interval(pc0, pcz, HALF_WIDTH)
                compatible = max(ilo, bounds[0]) <= min(ihi, bounds[1]) + 1e-15
                for flag, key in ((c0_in, 'c0'), (cz_in, 'cz'), (p_in, 'p'), (joint, 'joint')):
                    counts[key] += int(flag)
                abs_err['c0'].append(abs(c0 - pc0))
                abs_err['cz'].append(abs(cz - pcz))
                abs_err['p'].append(abs(pval - (bounds[0] + bounds[1]) / 2))
                points.append(dict(scheme=n, seed=seed, MHz=f,
                    training_selected=(SELECTED[n] == seed),
                    c0_paper=pc0, cz_paper=pcz, c0_local=c0, cz_local=cz, p_local=pval,
                    half_width=HALF_WIDTH, lower_low=bounds[0], lower_high=bounds[1],
                    c0_within=c0_in, cz_within=cz_in, p_within=p_in, joint_within=joint,
                    upper_inferred_low=ilo, upper_inferred_high=ihi,
                    upper_lower_compatible=compatible))
            # Supplementary upper-only strokes across the full -50..50 MHz band.
            ucnt = {'c0': 0, 'cz': 0, 'joint': 0}
            uerr = {'c0': [], 'cz': []}
            for f in UPPER_FREQUENCIES:
                c0, cz = coefficients(p, f)
                pc0, pcz = upper_ref[n, 'c0', f], upper_ref[n, 'cz', f]
                c0_in = abs(c0 - pc0) <= HALF_WIDTH
                cz_in = abs(cz - pcz) <= HALF_WIDTH
                ucnt['c0'] += int(c0_in)
                ucnt['cz'] += int(cz_in)
                ucnt['joint'] += int(c0_in and cz_in)
                uerr['c0'].append(abs(c0 - pc0))
                uerr['cz'].append(abs(cz - pcz))
            seeds_info[str(seed)] = _tiny_summary(seed, counts, abs_err, readable)
            seeds_info[str(seed)]['upper_full'] = dict(
                c0_within=ucnt['c0'], cz_within=ucnt['cz'], both_within=ucnt['joint'],
                mae_c0=sum(uerr['c0']) / len(uerr['c0']),
                mae_cz=sum(uerr['cz']) / len(uerr['cz']))
        any_seed = any(seeds_info[str(s)]['passes_all_readable'] for s in SEEDS)
        oracle = 0
        for f in LOWER_FREQUENCIES:
            if lower_ref[n, f] is None:
                continue
            if any(any(pt['MHz'] == f and pt['joint_within'] for pt in points
                       if pt['scheme'] == n and pt['seed'] == s) for s in SEEDS):
                oracle += 1
        best = max(SEEDS, key=lambda s: seeds_info[str(s)]['joint_within'])
        per_scheme[n] = dict(readable=readable, selected_seed=SELECTED[n],
            per_seed=seeds_info, any_seed_passes_all=any_seed,
            best_seed=str(best), best_joint_within=seeds_info[str(best)]['joint_within'],
            frequency_oracle_joint_within=oracle, frequency_oracle_full=(oracle == readable))

    # Independent verification across implementations and against archives.
    max_fig16 = 0.
    for (n, comp, f), value in archived.items():
        c0, cz = coefficients(params[str(n), SELECTED[str(n)]], f)
        max_fig16 = max(max_fig16, abs((c0 if comp == 'c0' else cz) - value))
    max_identity = max_train = 0.
    for n in LENGTHS:
        for seed in SEEDS:
            saved = json.loads((composite / f'search-n{n}-seed{seed}.json').read_text())
            for f in LOWER_FREQUENCIES:
                c0, cz = coefficients(params[n, seed], f)
                pval = maximum_transfer(propagate(params[n, seed], f))
                max_identity = max(max_identity, abs(pval - transfer_from_components(c0, cz)))
            max_train = max(max_train, abs(training_loss(params[n, seed]) - saved['training_loss']))
    verification = dict(archive_figure16_max_abs_diff=max_fig16,
                        transfer_identity_max_abs_diff=max_identity,
                        training_loss_max_abs_diff=max_train,
                        selected_upper_full_matches_archive=
                        {n: {'c0': per_scheme[n]['per_seed'][str(SELECTED[n])]['upper_full']['c0_within'],
                             'cz': per_scheme[n]['per_seed'][str(SELECTED[n])]['upper_full']['cz_within']}
                         for n in LENGTHS})

    sources = [upper, lower, figure16] + [composite / f'search-n{n}-seed{s}.json'
                                          for n in LENGTHS for s in SEEDS]
    metrics = dict(paper='doi:10.1103/4zzl-qbsf', paper_reproduced=False,
        scope='Fig.16 joint feasibility of upper c0/cz strokes and lower max-transfer strokes for nine local composite searches',
        selected_seeds=SELECTED, fig16_half_width=HALF_WIDTH,
        reference_role='Upper centreline +/- half linewidth and lower filled-stroke interval read from the published PDF',
        pulse_independent_interval=step1, per_scheme=per_scheme, verification=verification,
        sources_sha256={str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else p.name:
                        hashlib.sha256(p.read_bytes()).hexdigest() for p in sources})
    _write_output(output, points, metrics)
    return metrics


def _write_output(output, points, metrics):
    output = Path(output)
    if output.resolve() == (output.parent / 'comparison.csv').resolve():
        raise ValueError('output conflicts with comparison.csv')
    output.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ['scheme', 'seed', 'MHz', 'training_selected', 'c0_paper', 'cz_paper',
                  'c0_local', 'cz_local', 'p_local', 'half_width', 'lower_low',
                  'lower_high', 'c0_within', 'cz_within', 'p_within', 'joint_within',
                  'upper_inferred_low', 'upper_inferred_high', 'upper_lower_compatible']
    with (output.parent / 'comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, lineterminator='\n')
        writer.writeheader()
        writer.writerows(points)
    output.write_text(json.dumps(metrics, indent=2, sort_keys=True, allow_nan=False) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--composite', type=Path, default=DEFAULT_COMPOSITE)
    parser.add_argument('--upper', type=Path, default=DEFAULT_UPPER)
    parser.add_argument('--lower', type=Path, default=DEFAULT_LOWER)
    parser.add_argument('--figure16', type=Path, default=DEFAULT_FIG16)
    args = parser.parse_args()
    try:
        m = calculate(args.output, args.composite, args.upper, args.lower, args.figure16)
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(2, f'error: {error}\n')
    print(json.dumps({'paper_reproduced': False, 'pulse_independent_interval': m['pulse_independent_interval'],
                      'per_scheme': {n: {k: v for k, v in s.items() if k != 'per_seed'}
                                     for n, s in m['per_scheme'].items()},
                      'verification': m['verification']}, sort_keys=True))


if __name__ == '__main__':
    main()