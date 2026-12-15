"""固定 Cirac 图 3 演化，检验三类跳跃分支的公共基态返回率。"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import cirac_inputs as archived

SOURCE, TOL, ROUND = archived.SOURCE, archived.TOL, archived.ROUND
NAMES = ('output', 'cavity', 'spontaneous')
GRID, BUDGET = 11, 4096


def clip(vertices, a, b, c):
    out = []
    for u, v in zip(vertices, vertices[1:]+vertices[:1]):
        fu, fv = a*u[0]+b*u[1]-c, a*v[0]+b*v[1]-c
        if fu <= 0:
            out.append(u)
        if (fu < 0 < fv) or (fv < 0 < fu):
            t = fu/(fu-fv)
            out.append((u[0]+t*(v[0]-u[0]), u[1]+t*(v[1]-u[1])))
        elif fu > 0 and fv == 0:
            out.append(v)
    return out


def edge_points(vertices):
    yield from vertices
    for u, v in zip(vertices, vertices[1:]+vertices[:1]):
        dm = v[0]-u[0]
        if abs(dm) < 1e-18:
            continue
        s = (v[1]-u[1])/dm
        m = min(max(s/2, min(u[0], v[0])), max(u[0], v[0]))
        yield (m, u[1]+(v[1]-u[1])*(m-u[0])/dm)


def pmax(vertices):
    return max((p[1]-p[0]**2 for p in edge_points(vertices)), default=-math.inf)


def ppoint(vertices):
    if not vertices:
        return None
    p = max(edge_points(vertices), key=lambda q: q[1]-q[0]**2)
    return p if p[1] >= p[0]**2-ROUND else None


def polygon(rows, lo, hi, tol, physical=False):
    vertices = [(0., 0.), (1., 0.), (1., 1.)]
    for row in rows:
        L0 = sum(lo[k]*row['loss'][k] for k in range(3))
        L1 = sum(hi[k]*row['loss'][k] for k in range(3))
        for a, b, c in ((-row['a0']-L1, -row['b0']+L1, 1-row['paper']+tol),
                        (row['a0']+L0, row['b0']-L0, row['paper']-1+tol)):
            vertices = clip(vertices, a, b, c)
            if not vertices:
                return []
    return [] if physical and pmax(vertices) < -ROUND else vertices


def fidelity(row, r, m, n):
    L = sum(r[k]*row['loss'][k] for k in range(3))
    return 1+(row['a0']+L)*m+(row['b0']-L)*n


def evaluate(rows, r, m, n):
    err = [fidelity(row, r, m, n)-row['paper'] for row in rows]
    return dict(r=list(r), m=m, n=n, max_abs=max(abs(e) for e in err),
                within=sum(abs(e) <= TOL for e in err))


def fixed(rows, r):
    p = ppoint(polygon(rows, r, r, TOL))
    if p is None:
        return None
    x = evaluate(rows, r, *p)
    return x if x['within'] == 150 and p[1] >= p[0]**2-ROUND else None


def worst(row, r):
    L = sum(r[k]*row['loss'][k] for k in range(3))
    a, b = row['a0']+L, row['b0']-L
    xs = [0., 1.]+([-a/(2*b)] if b > 0 and 0 < -a/(2*b) < 1 else [])
    return min(1+a*w+b*w*w for w in xs)


def bisect(rows, lo, hi, physical):
    low, high = 0., .25
    for _ in range(50):
        mid = (low+high)/2
        if polygon(rows, lo, hi, mid, physical):
            high = mid
        else:
            low = mid
    return low


def grid(rows):
    xs = [i/(GRID-1) for i in range(GRID)]
    for a in xs:
        for b in xs:
            for c in xs:
                x = fixed(rows, (a, b, c))
                if x:
                    return x
    return None


def branch(rows):
    stack, done, cut, stuck = [((0., 0., 0.), (1., 1., 1.))], 0, 0, 0
    while stack and done < BUDGET:
        lo, hi = stack.pop()
        done += 1
        vertices = polygon(rows, lo, hi, TOL+ROUND)
        if not vertices or pmax(vertices) < -ROUND:
            cut += 1
            continue
        x = fixed(rows, tuple((lo[k]+hi[k])/2 for k in range(3)))
        if x:
            return x, dict(processed=done, pruned=cut, unresolved=len(stack), excluded=False)
        k = max(range(3), key=lambda j: hi[j]-lo[j])
        if hi[k]-lo[k] <= 1e-12:
            stuck += 1
            continue
        mid = (lo[k]+hi[k])/2
        a, b = list(lo), list(hi)
        b[k] = mid
        stack.append((lo, tuple(b)))
        a[k] = mid
        stack.append((tuple(a), hi))
    unresolved = len(stack)+stuck
    return None, dict(processed=done, pruned=cut, unresolved=unresolved,
                      excluded=unresolved == 0)


def paircert(rows, tol):
    tol += ROUND
    best = None
    for i, ri in enumerate(rows):
        a, b, c = ri['a0'], ri['b0'], ri['paper']-1+tol
        if a >= 0 or b < 0:
            continue
        m0 = c/a
        if not 0 <= m0 <= 1:
            continue
        for j, rj in enumerate(rows):
            L = sum(rj['loss'])
            A, B, C = -(rj['a0']+L), -(rj['b0']-L), 1-rj['paper']+tol
            if A > 0 and B > 0:
                lhs = A*m0+B*m0*m0
                if best is None or lhs-C > best['excess']:
                    best = dict(allow_row=i, need_row=j, allow_coefficients=[a, b, c],
                                need_coefficients=[A, B, C], m_lower=m0,
                                n_lower=m0*m0, lhs=lhs, excess=lhs-C)
    return best


def summ(rows, vals):
    out = []
    for g in (0., .01, .05):
        err = [abs(vals[i]-rows[i]['paper']) for i in range(150) if rows[i]['gamma'] == g]
        out.append(dict(gamma=g, within=sum(e <= TOL for e in err),
                        max_abs=max(err), mean_abs=sum(err)/len(err)))
    return out


def load():
    rows, ulp = archived.load()
    with SOURCE.open(encoding='utf-8') as stream:
        raw = list(csv.DictReader(stream))
    if len(raw) != 150:
        raise ValueError('expected 150 points')
    rem = sm = 0.
    for row, rec in zip(rows, raw):
        if row['probability'] != float(rec['probability']) or row['paper'] != float(rec['paper']):
            raise ValueError('source columns disagree')
        loss = [float(rec[k]) for k in NAMES]
        if any(x < -ROUND or x > 1+ROUND for x in loss):
            raise ValueError('invalid loss')
        row['loss'] = loss
        row['rem'] = 1-row['probability']-sum(loss)
        rem = max(rem, abs(row['rem']))
        sm = max(sm, abs(row['probability']+sum(loss)-1))
        row['a0'] = -2*(1-row['real_amplitude'])
        row['b0'] = 1-2*row['real_amplitude']+row['probability']
    if rem > 1e-10 or sm > 1e-10:
        raise ValueError('conservation failure')
    return rows, ulp, rem, sm


def analyze():
    rows, ulp, rem, sm = load()
    endpoints, vec, degen = {}, {}, {}
    for name, r in (('no_return', (0., 0., 0.)), ('full_return', (1., 1., 1.))):
        vec[name] = dict(equal=[fidelity(row, r, .5, .25) for row in rows],
                         haar=[fidelity(row, r, .5, 1/3) for row in rows],
                         worst=[worst(row, r) for row in rows])
        endpoints[name] = dict(
            r=list(r), models={k: summ(rows, v) for k, v in vec[name].items()},
            common_distribution_feasible=bool(polygon(rows, r, r, TOL+ROUND, True)))
    for key, r, fn in (
        ('no_return_vs_old_no_jump_max_gap', (0., 0., 0.), lambda x, m, n: archived.projection(
            x['probability'], x['real_amplitude'], m, n)),
        ('full_return_vs_old_channel_max_gap', (1., 1., 1.), lambda x, m, n: 1+(
            2*x['real_amplitude']-1-x['probability'])*m+2*(
            x['probability']-x['real_amplitude'])*n)):
        degen[key] = max(abs(fidelity(row, r, m, n)-fn(row, m, n))
                         for row in rows for m, n in ((.5, .25), (.5, 1/3), (0., 0.), (1., 1.)))
    witness, exclusion = grid(rows), dict(stage='grid', excluded=False)
    if witness is None:
        witness, exclusion = branch(rows)
    status = 'witness' if witness else ('excluded' if exclusion['excluded'] else 'undecided')
    root = polygon(rows, (0., 0., 0.), (1., 1., 1.), TOL+ROUND)
    exclusion.update(root_vertices=root, root_physical_max=pmax(root),
                     envelope_minimax_lower_bound=bisect(
                         rows, (0., 0., 0.), (1., 1., 1.), True),
                     pair_certificate=paircert(rows, TOL))
    csvrows = []
    for i, row in enumerate(rows):
        out = dict(gamma=row['gamma'], kappa_extra=row['kappa_extra'],
                   paper=row['paper'], probability=row['probability'],
                   real_amplitude=row['real_amplitude'], output=row['loss'][0],
                   cavity=row['loss'][1], spontaneous=row['loss'][2], remainder=row['rem'])
        for name in ('no_return', 'full_return'):
            for mode in ('equal', 'haar', 'worst'):
                v = vec[name][mode][i]
                out[name+'_'+mode] = v
                out[name+'_'+mode+'_delta'] = v-row['paper']
        if witness:
            v = fidelity(row, witness['r'], witness['m'], witness['n'])
            out['common_fit'], out['common_fit_delta'] = v, v-row['paper']
        csvrows.append(out)
    metrics = dict(
        points=len(rows), tolerance=TOL, arithmetic_allowance=ROUND,
        source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        csv_max_decimal_distance_ulp=ulp,
        conservation=dict(max_abs_remainder=rem, max_abs_probability_sum_minus_one=sm,
                          remainder_treatment='orthogonal, no ground return'),
        model=dict(branch_return_rates=NAMES, domain='r_k in [0,1], common to all 150 points',
                   moments='0<=m<=1, m^2<=n<=m, common to all 150 points',
                   formula='F=1+(a0+L)*m+(b0-L)*n, a0=-2*(1-Re(alpha)), '
                           'b0=1-2*Re(alpha)+p, L=sum(r_k*loss_k)'),
        degeneracy=degen, status=status, witness=witness,
        witness_summary=(summ(rows, [fidelity(row, witness['r'], witness['m'], witness['n'])
                                     for row in rows]) if witness else None),
        exclusion=exclusion, baselines=endpoints)
    return metrics, csvrows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    metrics, rows = analyze()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.with_name('comparison.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2,
                                     allow_nan=False)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
