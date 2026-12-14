"""固定 Cirac 正文演化，检验任意同一输入的未归一无跳跃投影。"""
import argparse
import csv
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'results/cirac-loss-1997-20261214/comparison.csv'
TOL = 34.015762 / (2 * 8452)
ROUND = 1e-12  # 离线浮点运算余量，不是积分误差的严格上界。


def projection(p, r, m, n):
    return 1 - 2*(1-r)*m + (1-2*r+p)*n


def physical(m, n):
    return 0 <= m <= 1 and m*m <= n <= m


def clip(vertices, a, b, c):
    """将凸多边形裁至 a*m+b*n<=c，不另加判定容差。"""
    result = []
    for u, v in zip(vertices, vertices[1:]+vertices[:1]):
        fu, fv = a*u[0]+b*u[1]-c, a*v[0]+b*v[1]-c
        if fu <= 0:
            result.append(u)
        if (fu < 0 < fv) or (fv < 0 < fu):
            t = fu/(fu-fv)
            result.append((u[0]+t*(v[0]-u[0]), u[1]+t*(v[1]-u[1])))
        elif fu > 0 and fv == 0:
            result.append(v)
    return result


def feasible(rows, tolerance):
    # 外包三角形含完整物理矩域；外包无解即可排除所有输入分布。
    vertices = [(0., 0.), (1., 0.), (1., 1.)]
    for i, row in enumerate(rows):
        for sign in (1, -1):
            a, b = sign*row['a'], sign*row['b']
            c = sign*(row['paper']-1)+tolerance+ROUND
            before = vertices
            vertices = clip(vertices, a, b, c)
            if not vertices:
                return [], dict(row=i, sign=sign, a=a, b=b, c=c,
                                previous_vertices=before,
                                minimum_violation=min(a*m+b*n-c for m, n in before))
    return vertices, None


def load():
    with SOURCE.open() as stream:
        raw = list(csv.DictReader(stream))
    paths = json.loads(SOURCE.with_name('paper.json').read_text())
    if len(raw) != 150:
        raise ValueError('expected 150 points')
    rows, max_ulp = [], 0.
    for i, record in enumerate(raw):
        for key, value in record.items():
            f = float(value)
            if not math.isfinite(f) or str(f) != value:
                raise ValueError('noncanonical float: '+key)
            distance = abs(Decimal(value)-Decimal.from_float(f))
            max_ulp = max(max_ulp, float(distance)/math.ulp(f))
        g, x, paper, p, eq = (float(record[k]) for k in
                             ('gamma', 'kappa_extra', 'paper', 'probability', 'equal_overlap'))
        point = paths[format(g, 'g')][i % 50]
        if g != (0., .01, .05)[i//50] or x != (point[0]-898)/10716:
            raise ValueError('unexpected ordering or x')
        if paper != 1-(point[1]-388)/8452:
            raise ValueError('paper coordinates differ')
        r = 2*eq-(1+p)/2
        if p < 0 or p > 1+ROUND or r*r > p+ROUND:
            raise ValueError('inconsistent real amplitude')
        rows.append(dict(gamma=g, kappa_extra=x, paper=paper, probability=p,
                         real_amplitude=r, imaginary_squared=p-r*r,
                         a=-2*(1-r), b=1-2*r+p))
    return rows, max_ulp


def analyze():
    rows, max_ulp = load()
    vertices, certificate = feasible(rows, TOL)
    lower, upper = (0., -1), (1., -1)
    for i, row in enumerate(rows):
        a, b, y = row['a'], row['b'], row['paper']
        if a < 0 and b >= 0 and a+b < 0:
            # n>=0: F>=1+a*m; n<=m: F<=1+(a+b)*m。
            bound = ((y+TOL+ROUND-1)/a, i)
            lower = max(lower, bound)
            bound = ((y-TOL-ROUND-1)/(a+b), i)
            upper = min(upper, bound)
    lo, hi = 0., 1.
    for _ in range(60):
        mid = (lo+hi)/2
        if feasible(rows, mid)[0]:
            hi = mid
        else:
            lo = mid
    summaries = []
    for row in rows:
        for name, m, n in (('equal', .5, .25), ('haar', .5, 1/3)):
            value = projection(row['probability'], row['real_amplitude'], m, n)
            row[name] = value
            row[name+'_delta'] = value-row['paper']
    for g in (0., .01, .05):
        group = [r for r in rows if r['gamma'] == g]
        summary = dict(gamma=g, endpoint=group[-1], models={})
        for key in ('equal', 'haar'):
            errors = [abs(r[key+'_delta']) for r in group]
            summary['models'][key] = dict(within=sum(e <= TOL for e in errors),
                                         max_abs=max(errors), mean_abs=sum(errors)/50)
        summaries.append(summary)
    metrics = dict(tolerance=TOL, points=len(rows), arithmetic_allowance=ROUND,
                   source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                   csv_precision=dict(canonical_roundtrip=True, max_decimal_distance_ulp=max_ulp),
                   physical_domain='0<=m<=1, m*m<=n<=m; pure n=m*m',
                   formula='F=1-2(1-Re(z))*m+(1-2*Re(z)+abs(z)**2)*n',
                   outer_domain='0<=n<=m<=1',
                   common_distribution_excluded=not bool(vertices),
                   common_pure_input_excluded=not bool(vertices),
                   certificate=certificate, outer_minimax_lower_bound=lo,
                   mean_bounds=dict(lower=lower, upper=upper,
                                    contradiction_gap=lower[0]-upper[0]),
                   outer_minimax_upper_bound=hi, summaries=summaries)
    return metrics, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    metrics, rows = analyze()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.with_name('comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
