"""Boozer quant-ph/0309133v2 Sec. V local spin dark-state check (stdlib only)."""
import argparse
import csv
import json
import math
from pathlib import Path

F_VALUES = (3, 4)
THETAS = (0.0, math.pi / 2)
PHI_STEPS = 72
PHIS = tuple(2 * math.pi * k / PHI_STEPS for k in range(PHI_STEPS + 1))
TOL = 1e-10
SQRT2 = math.sqrt(2.0)


def _fact(n):
    return math.factorial(int(n))


def _cg(j1, m1, j2, m2, J, M):
    """Condon-Shortley CG(j1 m1; j2 m2 | J M) by the Racah sum."""
    if (abs(m1) > j1 or abs(m2) > j2 or abs(M) > J or M != m1 + m2
            or J > j1 + j2 or J < abs(j1 - j2)):
        return 0.0
    pref = math.sqrt((2 * J + 1) * _fact(J + j1 - j2) * _fact(J - j1 + j2)
                     * _fact(j1 + j2 - J) / _fact(j1 + j2 + J + 1))
    pref *= math.sqrt(_fact(J + M) * _fact(J - M) * _fact(j1 - m1)
                      * _fact(j1 + m1) * _fact(j2 - m2) * _fact(j2 + m2))
    kmin = max(0, j2 - J - m1, j1 - J + m2)
    kmax = min(j1 + j2 - J, j1 - m1, j2 + m2)
    total = 0.0
    for k in range(kmin, kmax + 1):
        den = (_fact(k) * _fact(j1 + j2 - J - k) * _fact(j1 - m1 - k)
               * _fact(j2 + m2 - k) * _fact(J - j2 + m1 + k)
               * _fact(J - j1 - m2 + k))
        total += (-1.0 if k % 2 else 1.0) / den
    return pref * total


def _cg_same(F, m, q):
    return _cg(F, m, 1, q, F, m + q)


def _zero(n, k=None):
    return [[0j] * (n if k is None else k) for _ in range(n)]


def _dag(a):
    return [[a[j][i].conjugate() for j in range(len(a))] for i in range(len(a[0]))]


def _matvec(a, v):
    return [sum(a[i][j] * v[j] for j in range(len(v))) for i in range(len(a))]


def _matmul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(len(b)))
             for j in range(len(b[0]))] for i in range(len(a))]


def _norm(v):
    return math.sqrt(sum(abs(x) ** 2 for x in v))


def _maxabs(a):
    if not a:
        return 0.0
    return max(abs(x) for row in a for x in row)


def _cartesian(aq):
    ap, az, am = aq[1], aq[0], aq[-1]
    ax = [[(am[i][j] - ap[i][j]) / SQRT2 for j in range(len(ap[0]))]
          for i in range(len(ap))]
    ay = [[1j * (ap[i][j] + am[i][j]) / SQRT2 for j in range(len(ap[0]))]
          for i in range(len(ap))]
    return ax, ay, az


def _same_f_operators(F):
    d = 2 * F + 1
    ms = list(range(-F, F + 1))
    aq = {}
    for q in (-1, 0, 1):
        mat = _zero(d)
        for i, m in enumerate(ms):
            mp = m + q
            if abs(mp) <= F:
                mat[i][mp + F] = _cg_same(F, m, q)
        aq[q] = mat
    ax, ay, az = _cartesian(aq)
    fp = _zero(d)
    for j, m in enumerate(ms):
        if m < F:
            fp[j + 1][j] = math.sqrt(F * (F + 1) - m * (m + 1))
    fm = _dag(fp)
    fy = [[(fp[i][j] - fm[i][j]) / 2j for j in range(d)] for i in range(d)]
    return {'ms': ms, 'Ax': ax, 'Ay': ay, 'Az': az, 'Fy': fy, 'aq': aq}


def _printed_eq16_operators():
    """Literal printed Eq. (16): CG(3 m; 1 q | 4 m') |g3,m><g4,m'|."""
    aq = {}
    for q in (-1, 0, 1):
        mat = _zero(7, 9)
        for i, m in enumerate(range(-3, 4)):
            mp = m + q
            if -4 <= mp <= 4:
                mat[i][mp + 4] = _cg(3, m, 1, q, 4, mp)
        aq[q] = mat
    ax, ay, az = _cartesian(aq)
    return {'Ax': ax, 'Ay': ay, 'Az': az, 'aq': aq}


def _nullspace(a, tol=1e-11):
    """RREF nullspace with partial pivoting; returns (orthonormal basis, rank)."""
    mat = [list(row) for row in a]
    n_rows, n_cols = len(mat), len(mat[0])
    pivots = []
    r = 0
    for c in range(n_cols):
        p = max(range(r, n_rows), key=lambda i: abs(mat[i][c]), default=r)
        if r >= n_rows or abs(mat[p][c]) <= tol:
            continue
        mat[r], mat[p] = mat[p], mat[r]
        v = mat[r][c]
        mat[r] = [x / v for x in mat[r]]
        for i in range(n_rows):
            if i != r and abs(mat[i][c]) > 0.0:
                f = mat[i][c]
                mat[i] = [mat[i][j] - f * mat[r][j] for j in range(n_cols)]
        pivots.append(c)
        r += 1
        if r == n_rows:
            break
    free = [c for c in range(n_cols) if c not in pivots]
    basis = []
    for fc in free:
        vec = [0j] * n_cols
        vec[fc] = 1.0 + 0j
        for i, pc in enumerate(pivots):
            vec[pc] = -mat[i][fc]
        nrm = _norm(vec)
        if nrm > 0.0:
            vec = [x / nrm for x in vec]
        basis.append(vec)
    return basis, len(pivots)


def _expm(a):
    """Matrix exponential by scaling and squaring with a Taylor series."""
    n = len(a)
    norm = max(sum(abs(x) for x in row) for row in a)
    s = 0
    while norm > 0.125:
        norm /= 2.0
        s += 1
    scale = 2.0 ** s
    b = [[x / scale for x in row] for row in a]
    result = [[1.0 + 0j if i == j else 0j for j in range(n)] for i in range(n)]
    term = [[1.0 + 0j if i == j else 0j for j in range(n)] for i in range(n)]
    for k in range(1, 31):
        term = _matmul(term, b)
        term = [[x / k for x in row] for row in term]
        result = [[result[i][j] + term[i][j] for j in range(n)] for i in range(n)]
        if _maxabs(term) < 1e-20:
            break
    for _ in range(s):
        result = _matmul(result, result)
    return result


def _combine(ops, v, prefix):
    x, y, z = v
    ax, ay, az = ops[prefix + 'Ax'], ops[prefix + 'Ay'], ops[prefix + 'Az']
    return [[x * ax[i][j] + y * ay[i][j] + z * az[i][j]
             for j in range(len(ax[0]))] for i in range(len(ax))]


def _cg_orthogonality_error():
    worst = 0.0
    for F in F_VALUES:
        for M in range(-F, F + 1):
            s = sum(_cg_same(F, M - q, q) ** 2 for q in (-1, 0, 1)
                    if abs(M - q) <= F)
            worst = max(worst, abs(s - 1.0))
    return worst


def _selection_violations(ops):
    bad = 0
    for F in F_VALUES:
        for q in (-1, 0, 1):
            mat = ops[F]['aq'][q]
            for i in range(len(mat)):
                for j in range(len(mat)):
                    if abs(mat[i][j]) > 1e-12 and j - i != q:
                        bad += 1
    return bad


def compute():
    ops = {F: _same_f_operators(F) for F in F_VALUES}
    printed = _printed_eq16_operators()
    phis = PHIS
    uses = {}
    unitarity_error = 0.0
    for F in F_VALUES:
        d = 2 * F + 1
        mats = []
        fy = ops[F]['Fy']
        for phi in phis:
            a = [[-1j * phi * fy[i][j] for j in range(d)] for i in range(d)]
            u = _expm(a)
            mats.append(u)
            prod = _matmul(_dag(u), u)
            err = max(abs(prod[i][j] - (1.0 if i == j else 0.0))
                      for i in range(d) for j in range(d))
            unitarity_error = max(unitarity_error, err)
        uses[F] = mats
    fy_herm = max(abs(ops[F]['Fy'][i][j] - ops[F]['Fy'][j][i].conjugate())
                  for F in F_VALUES for i in range(2 * F + 1) for j in range(2 * F + 1))
    cav_rank = max(_nullspace(printed['aq'][q])[1] for q in (-1, 1))
    metrics = {
        'model': {
            'equation': 'quant-ph/0309133v2 Eqs.12-16, local spin only',
            'F_values': list(F_VALUES),
            'states_per_F': {'3': 7, '4': 9},
            'theta_rad': list(THETAS),
            'phi_points': len(phis),
            'phi_step_rad': 2 * math.pi / PHI_STEPS,
            'field_fx': 1.0, 'field_fz': 1.0, 'same_phase': True,
            'zero_tolerance': TOL,
        },
        'checks': {
            'cg_orthogonality_error': _cg_orthogonality_error(),
            'fy_hermiticity_error': fy_herm,
            'uy_unitarity_error': unitarity_error,
            'selection_rule_violations': _selection_violations(ops),
            'cavity_cg_3to4_rank': cav_rank,
            'cavity_cg_3to4_nullity': 9 - cav_rank,
            'vacuum_compatible': True,
            'vacuum_lowering_norm': 0.0,
            'delta_f_zero_pump_allowed': True,
        },
        'angles': [],
    }
    rows = []
    for theta in THETAS:
        sx, cy = math.sin(theta), math.cos(theta)
        v = (sx / (2 * SQRT2), cy, sx / (2 * SQRT2))
        a_print = _combine(printed, v, '')
        _, rank_print = _nullspace(a_print)
        entry = {
            'theta_rad': theta,
            'theta_deg': theta * 180.0 / math.pi,
            'v': list(v),
            'literal_eq16': {
                'operator_shape': [7, 9],
                'operator_rank': rank_print,
                'operator_nullity': 9 - rank_print,
                'block_g3g4_nullity': 16 - 2 * rank_print,
                'global_nullity_32': 32 - 2 * rank_print,
            },
            'same_f': {},
            'same_f_global_nullity_32': 0,
        }
        for F in F_VALUES:
            d = 2 * F + 1
            av = _combine(ops[F], v, '')
            cv = _dag(av)  # raising g_F -> e_F
            basis, rank = _nullspace(cv)
            if len(basis) != 1:
                raise ArithmeticError(f'Expected one dark state for F={F}, got {len(basis)}')
            dark = basis[0]
            residual = _norm(_matvec(cv, dark))
            # Full 2d drive matrix [[0, A_v], [A_v^dag, 0]].
            h = _zero(2 * d)
            for i in range(d):
                for j in range(d):
                    h[i][d + j] = av[i][j]
                    h[d + i][j] = av[j][i].conjugate()
            _, drive_rank = _nullspace(h)
            fy = ops[F]['Fy']
            fy_dark_norm = _norm(_matvec(fy, dark))
            bright = []
            for u in uses[F]:
                evolved = _matvec(u, dark)
                bright.append(_norm(_matvec(cv, evolved)))
            max_idx = max(range(len(bright)), key=lambda i: bright[i])
            probs = [abs(x) ** 2 for x in dark]
            entry['same_f'][str(F)] = {
                'dimension': d,
                'operator_rank': rank,
                'ground_kernel_dim': len(basis),
                'drive_kernel_dim': 2 * d - drive_rank,
                'dark_residual': residual,
                'fy_dark_norm': fy_dark_norm,
                'max_bright': bright[max_idx],
                'max_bright_phi_rad': phis[max_idx],
                'mean_bright': sum(bright) / len(bright),
                'phi0_bright': bright[0],
                'phi_pi_bright': bright[PHI_STEPS // 2],
                'phi_2pi_bright': bright[-1],
                'permanent_dark': bright[max_idx] < TOL,
                'dark_probabilities': {str(m): p for m, p in zip(ops[F]['ms'], probs)},
            }
            entry['same_f_global_nullity_32'] += 2 * d - drive_rank
            for phi, value in zip(phis, bright):
                rows.append((F, theta, theta * 180.0 / math.pi, phi,
                             phi * 180.0 / math.pi, value))
        metrics['angles'].append(entry)
    metrics['checks']['vacuum_compatible'] = all(
        metrics['angles'][i]['same_f'][str(F)]['dark_residual'] < TOL
        for i in range(len(THETAS)) for F in F_VALUES)
    return metrics, rows


def write_outputs(metrics, rows, output):
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='\n') as handle:
        json.dump(metrics, handle, indent=2, sort_keys=True,
                  ensure_ascii=False, allow_nan=False)
        handle.write('\n')
    with path.with_name('comparison.csv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle, lineterminator='\n')
        writer.writerow(['F', 'theta_rad', 'theta_deg', 'phi_rad', 'phi_deg', 'bright_norm'])
        for F, theta, theta_deg, phi, phi_deg, value in rows:
            writer.writerow([F, f'{theta:.12g}', f'{theta_deg:.12g}',
                             f'{phi:.12g}', f'{phi_deg:.12g}', f'{value:.12g}'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, help='metrics.json output path')
    args = parser.parse_args()
    metrics, rows = compute()
    write_outputs(metrics, rows, args.output)


if __name__ == '__main__':
    main()
