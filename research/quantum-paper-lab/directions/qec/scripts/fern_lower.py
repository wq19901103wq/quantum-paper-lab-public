"""Fern & Whaley, Tables V, VII, VIII. Sample the full finite cascades."""
import argparse
import csv
from functools import cache
import hashlib
import itertools
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

from fern_high import categories, CHANNELS, fw

SOURCE = Path(__file__).with_suffix('.cpp')
HERE = SOURCE.parents[1]/'results'/'fern-lower-20261217'
PAPER = (6.376753, 11.28061, 11.40030)
ERROR = (.000006, .00005, .00006)
N = (512, 2048, 8192)
GROUPS, STEP, BASE = 32, .003, 568420261217
COIN = 1 << 54


def groups(col, percent):
    """Exact multinomial law for seven distance/phase pairs."""
    law = categories(col, percent/100)
    for word in itertools.combinations_with_replacement(range(6), 7):
        mult = math.factorial(7)//math.prod(math.factorial(word.count(i)) for i in range(6))
        q = math.prod(law[i][0] for i in word)
        yield (mult*q, math.prod(law[i^1][0] for i in word)/q,
               math.prod(law[i][1] for i in word), math.prod(law[i^1][1] for i in word))


@cache
def table(col, point):
    atoms = list(groups(col, PAPER[col]+(point-1)*STEP))
    atoms.extend([(0., 1., 1., 1.)]*(1024-len(atoms)))
    mass = [1024*a[0] for a in atoms]
    if abs(math.fsum(mass)/1024-1)>2e-13:
        raise ValueError('missing probability')
    low, high = [], []
    for i, x in enumerate(mass):
        (low if x<1 else high).append(i)
    choices = [(COIN, i) for i in range(1024)]
    while low and high:
        i, j = low.pop(), high.pop()
        choices[i] = round(COIN*mass[i]), j
        mass[j] -= 1-mass[i]
        (low if mass[j]<1 else high).append(j)
    return ''.join(' '.join(map(str, (cut, j, *a[1:])))+'\n'
                   for (cut, j), a in zip(choices, atoms, strict=True))


def build(exe):
    flags = ['c++', '-std=c++17', '-O3', '-ffp-contract=off']
    if sys.platform == 'darwin':
        sdk = subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip()
        flags.extend(['-isystem', sdk+'/usr/include/c++/v1'])
    subprocess.run(flags+[SOURCE, '-o', exe], check=True)


@cache
def digest(col, point):
    data = SOURCE.read_bytes()+SOURCE.with_name('fern_entropy.cpp').read_bytes()
    return hashlib.sha256(data+table(col, point).encode()).hexdigest()


def check(row, c, k, g):
    seed = BASE+1000*c+100*k+g
    n, s, sq = row['stats']
    if (row['seed'] != seed or row['digest'] != digest(c, k)
            or n != N[c]//GROUPS or not 0 <= s <= 2*n
            or not s*s/n-1e-10 <= sq <= 2*s+1e-10):
        raise ValueError(f'bad batch {seed}')


def batch(exe, col, point, seed, n):
    out = subprocess.check_output([exe, str(seed), str(col), str(n)],
                                  text=True, input=table(col, point))
    count, s, sq = out.split()
    return dict(seed=seed, digest=digest(col, point), stats=[int(count), float(s), float(sq)])


def simulate(folder):
    folder.mkdir(parents=True, exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td)/'lower'
        build(exe)
        for g in range(GROUPS):
            for c, k in itertools.product(range(3), repeat=2):
                seed = BASE+1000*c+100*k+g
                path = folder/f'{seed}.json'
                if path.exists():
                    row = json.loads(path.read_text())
                else:
                    row = batch(exe, c, k, seed, N[c]//GROUPS)
                    check(row, c, k, g)
                    path.with_suffix('.tmp').write_text(json.dumps(row)+'\n')
                    path.with_suffix('.tmp').replace(path)
                check(row, c, k, g)
                rows.append(row)
            print(f'completed {g+1}/{GROUPS}', flush=True)
    return rows


def root(ys):
    """Offset from the printed p in percentage points."""
    a, b, c = ys
    if not a < b < c or not a <= 1 <= c:
        return None
    return STEP*(1-b)/((c-b) if b<1 else (b-a))


def estimate(col, rows):
    points = []
    for k, blocks in enumerate(rows):
        n, s, sq = (math.fsum(t) for t in zip(*blocks, strict=True))
        points.append(dict(p_pct=PAPER[col]+(k-1)*STEP, n=int(n), entropy=s/n,
                           se=math.sqrt(max(0., sq-s*s/n)/(n*(n-1)))))
    means = [x['entropy'] for x in points]
    delta = root(means)
    center = points[1]
    res = dict(channel=CHANNELS[col], length=(56,84,84)[col], depth=10-col,
               proxy=col==2, samples=N[col], paper_pct=PAPER[col], paper_se_pp=ERROR[col],
               center_residual=means[1]-1, center_se=center['se'],
               center_compatible=abs(means[1]-1)<=3*center['se'], delta_pp=delta,
               local_pct=None, se_pp=None, sensitivity_pp=None, passed=False,
               table_pct=(6.3767,11.280,11.400)[col], vs_table_pp=None,
               table_entropy=(1.00739,1.0166,1.0025)[col], physical_entropy=None,
               entropy_delta=None, fidelity=None, vs_body_fidelity=None, vs_table_fidelity=None)
    if delta is None:
        return res, points
    local = PAPER[col]+delta
    alt = STEP*(2-means[0]-means[2])/(means[2]-means[0])
    probs = fw.channel_probs(col, local/100)
    entropy = -math.fsum(q*math.log2(q) for q in probs if q)
    res.update(local_pct=local, sensitivity_pp=abs(delta-alt),
               vs_table_pp=local-res['table_pct'], physical_entropy=entropy,
               entropy_delta=entropy-res['table_entropy'])
    if col == 0:
        res.update(fidelity=probs[0], vs_body_fidelity=probs[0]-.80869740,
                   vs_table_fidelity=probs[0]-.80869)
    deleted = [root([(N[col]*m-r[g][1])/(N[col]-r[g][0])
                     for m, r in zip(means, rows, strict=True)]) for g in range(GROUPS)]
    if None not in deleted:
        se = statistics.pstdev(deleted)*math.sqrt(GROUPS-1)
        res.update(se_pp=se, passed=(col!=2 and abs(delta)<=3*math.hypot(se,ERROR[col])
                                     and max(se,abs(delta-alt))<=ERROR[col]))
    return res, points


def compare(data):
    if len(data) != GROUPS*9:
        raise ValueError('incomplete batch set')
    results, grid = [], []
    for c in range(3):
        rows = [[] for _ in range(3)]
        for g in range(GROUPS):
            for k in range(3):
                item = data[9*g+3*c+k]
                check(item, c, k, g)
                rows[k].append(item['stats'])
        summary, points = estimate(c, rows)
        results.append(summary)
        grid.append(points)
    return dict(paper_reproduced=False, comparisons=results, sampling_grid=grid)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--simulate', type=Path, help='generate or resume individual batches')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    dest = args.output
    dest.parent.mkdir(parents=True, exist_ok=True)
    if args.simulate:
        data = simulate(args.simulate)
        dest.with_name('batches.json').write_text(json.dumps(data, indent=2)+'\n')
    else:
        data = json.loads((HERE/'batches.json').read_text())
    metrics = compare(data)
    dest.write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')
    with dest.with_name('comparison.csv').open('w', newline='') as stream:
        rows = metrics['comparisons']
        w = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    main()
