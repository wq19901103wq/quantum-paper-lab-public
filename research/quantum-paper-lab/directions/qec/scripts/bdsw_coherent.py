"""Fixed BDSW recovery of coherent errors; Python standard library only."""
import argparse
import csv
import json
import math
from pathlib import Path
import bdsw_recovery as recovery

TOL = 1e-12
I = ((1, 0), (0, 1))
X = ((0, 1), (1, 0))
Y = ((0, -1j), (1j, 0))
Z = ((1, 0), (0, -1))
PAULIS = (I, X, Y, Z)


def inner(a, b):
    return sum(complex(x).conjugate()*y for x, y in zip(a, b))


def local(v, matrix, q):
    mask = 1 << (4-q)
    return [sum(matrix[(i & mask) != 0][b]*v[(i & ~mask) | (b*mask)]
                for b in range(2)) for i in range(32)]


def mm(a, b):
    return tuple(tuple(sum(a[i][k]*b[k][j] for k in range(2))
                       for j in range(2)) for i in range(2))


def dag(a):
    return tuple(tuple(complex(a[j][i]).conjugate() for j in range(2))
                 for i in range(2))


def scaled(a, s):
    return tuple(tuple(s*x for x in row) for row in a)


def amplitude_damping(g):
    return (((1, 0), (0, math.sqrt(1-g))),
            ((0, math.sqrt(g)), (0, 0)))


def rotation(theta):
    axis = tuple(tuple((X[i][j]+2*Y[i][j]+3*Z[i][j])/math.sqrt(14)
                       for j in range(2)) for i in range(2))
    return (tuple(tuple(math.cos(theta/2)*I[i][j]
                        -1j*math.sin(theta/2)*axis[i][j]
                        for j in range(2)) for i in range(2)),)


def twirl(kraus, mode):
    if mode == 'none':
        return kraus
    if mode == 'pauli':
        return tuple(scaled(mm(mm(p, k), p), .5)
                     for p in PAULIS for k in kraus)
    f = sum(abs(k[0][0]+k[1][1])**2 for k in kraus)/4
    return tuple(scaled(p, math.sqrt(max(0, prob)))
                 for p, prob in zip(PAULIS, (f, (1-f)/3, (1-f)/3, (1-f)/3)))


def tp(kraus):
    return max(abs(sum(mm(dag(k), k)[i][j] for k in kraus)-I[i][j])
               for i in range(2) for j in range(2))


class Decoder:
    def __init__(self):
        self.code = [[x/8 for x in v] for v in recovery.paper_vectors()]
        errors = [('I', None, I)] + [(name+str(q), q, p)
                  for q in range(5) for name, p in zip(('X', 'Y', 'Z'), PAULIS[1:])]
        self.labels = [e[0] for e in errors]
        self.images = [[v[:] if q is None else local(v, p, q)
                        for _, q, p in errors] for v in self.code]
        # Row l*16+s of one 32x32 unitary, independent of the error applied.
        self.basis = self.images[0]+self.images[1]

    def decode(self, v):
        return [inner(row, v) for row in self.basis]

    def trace(self, a, b):
        return [[sum(a[16*i+s]*complex(b[16*j+s]).conjugate()
                     for s in range(16)) for j in range(2)] for i in range(2)]

    def channel(self, operations):
        out = [[[[0j]*2 for _ in range(2)] for _ in range(2)] for _ in range(2)]
        for ops in operations:
            decoded = []
            for v in self.code:
                v = v[:]
                for q, k in ops:
                    v = local(v, k, q)
                decoded.append(self.decode(v))
            for i in range(2):
                for j in range(2):
                    t = self.trace(decoded[i], decoded[j])
                    for a in range(2):
                        for b in range(2):
                            out[i][j][a][b] += t[a][b]
        return out


def summarize(c):
    residual = max(abs(c[i][j][a][b] - (i == a and j == b))
                   for i in range(2) for j in range(2)
                   for a in range(2) for b in range(2))
    trace_error = max(abs(sum(c[i][j][a][a] for a in range(2))-(i == j))
                      for i in range(2) for j in range(2))
    fe = sum(c[i][j][i][j] for i in range(2) for j in range(2)).real/4
    states = ((1, 0), (0, 1), (2**-.5, 2**-.5),
              (2**-.5, -2**-.5), (2**-.5, 1j*2**-.5), (2**-.5, -1j*2**-.5))
    fidelities = [sum(complex(v[a]).conjugate()*v[b]*v[i]*complex(v[j]).conjugate()
                     *c[i][j][a][b] for i in range(2) for j in range(2)
                     for a in range(2) for b in range(2)).real for v in states]
    return dict(identity_residual=residual, logical_tp_residual=trace_error,
                entanglement_fidelity=fe, average_pure_fidelity=(2*fe+1)/3,
                six_state_min=min(fidelities), six_state_max=max(fidelities))


def evaluate():
    d = Decoder()
    unitary = max(abs(inner(v, w)-(i == j))
                  for i, v in enumerate(d.basis) for j, w in enumerate(d.basis))
    decoded = [[d.decode(v) for v in images] for images in d.images]
    cross_rows = []
    for a in range(16):
        for b in range(16):
            for i in range(2):
                for j in range(2):
                    t = d.trace(decoded[i][a], decoded[j][b])
                    err = max(abs(t[x][y]-((a == b) and (x == i) and (y == j)))
                              for x in range(2) for y in range(2))
                    cross_rows.append(dict(kind='cross', case=d.labels[a]+'/'+d.labels[b],
                                           input=f'{i}{j}', mode='none',
                                           paper=0, actual=err, difference=err))
    cases = []
    for q in range(5):
        for family, grid, maker in (
                ('amplitude_damping', (.1, .5, 1), amplitude_damping),
                ('rotation', (.2, .7, 1.3), rotation)):
            for value in grid:
                for mode in ('none', 'pauli', 'werner'):
                    k = twirl(maker(value), mode)
                    c = d.channel([[(q, op)] for op in k])
                    cases.append(dict(case=f'{family}:q{q}:{value}', mode=mode,
                                      input_entanglement_fidelity=sum(abs(op[0][0]+op[1][1])**2 for op in k)/4,
                                      werner_probabilities=[sum(abs(op[0][0]+op[1][1])**2 for op in k)/4] + [(1-sum(abs(op[0][0]+op[1][1])**2 for op in k)/4)/3]*3,
                                      channel_units=[[[[[z.real, z.imag] for z in row] for row in unit] for unit in block] for block in c],
                                      physical_tp_residual=tp(k), **summarize(c)))
    for name, k in (('two_X', (X,)), ('two_AD', amplitude_damping(.5))):
        for mode in ('none', 'pauli', 'werner'):
            ops = twirl(k, mode)
            cases.append(dict(case=name, mode=mode, physical_tp_residual=tp(ops),
                              **summarize(d.channel([[(0, a), (1, b)]
                                                     for a in ops for b in ops]))))
    rows = cross_rows + [dict(kind='fidelity', case=c['case'], input='all',
                             mode=c['mode'], paper=1 if not c['case'].startswith('two_') else '',
                             actual=c['entanglement_fidelity'],
                             difference=c['entanglement_fidelity']-1
                             if not c['case'].startswith('two_') else '') for c in cases]
    maximum = max(r['actual'] for r in cross_rows)
    return dict(source='quant-ph/9604024v2 Appendix pp75-77 Fig19; Eqs81,89-92',
                tolerance=TOL, training_steps=0, selection='all fixed cases',
                recovery_unitarity_residual=unitary, cross_checks=1024,
                cross_max_residual=maximum, cross_rows=cross_rows,
                kl_reference=recovery.correction_conditions(recovery.paper_vectors()),
                cases=cases,
                passed=maximum <= TOL and unitary <= TOL and all(
                    c['physical_tp_residual'] <= TOL and c['logical_tp_residual'] <= TOL
                    and (c['case'].startswith('two_') or c['identity_residual'] <= TOL)
                    for c in cases)), rows


def run(output):
    metrics, rows = evaluate()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    with output.with_name('comparison.csv').open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    return metrics


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    m = run(p.parse_args().output)
    print(json.dumps({k: m[k] for k in ('passed', 'cross_checks', 'cross_max_residual',
                                       'recovery_unitarity_residual')}))
