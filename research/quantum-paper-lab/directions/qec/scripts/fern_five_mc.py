"""Grouped importance sampling. All p values are fractions, H is in bits."""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def channel_probs(table,p):
    if table == 'III': return (1-3*p,p,p,p)
    if table == 'IV': return ((1-p)**2,p*(1-p),p*p,p*(1-p))
    raise ValueError('table must be III or IV')

def combine(rows):
    if len(rows)!=5 or any(len(r)!=4 for r in rows): raise ValueError('five four-state rows required')
    gen=(1,3,3,1,0); z=[0.0]*4
    for s in range(16):
        d=[0]*5
        for j in range(4):
            if s>>j&1:
                for pos in range(5): d[pos]^=gen[(pos+5-j)%5]
        for k in range(4):
            v=1.0
            for pos in range(5): v*=rows[pos][d[pos]^k]
            z[k]+=v
    total=sum(z)
    if total<=0: raise ValueError('zero mass')
    return tuple(x/total for x in z)


def build(binary):
    flags = [os.environ.get('CXX', 'c++'), '-O3', '-std=c++17', '-ffp-contract=off']
    if sys.platform == 'darwin':
        sdk = subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip()
        flags.extend(['-isystem', sdk+'/usr/include/c++/v1'])
    subprocess.run([*flags, Path(__file__).with_suffix('.cpp'), '-o', binary], check=True)


def sample(table, level, p0, grid, groups, trees, seed, binary=None):
    """Return raw sums in group-major, input-grid order. Trees are per group."""
    grid = list(grid)
    if not grid or not 0 <= seed < 2**64:
        raise ValueError('need a nonempty grid and uint64 seed')
    if binary is None:
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / 'fern_five_mc'
            build(exe)
            return sample(table, level, p0, grid, groups, trees, seed, exe)
    args = [Path(binary).resolve(), table, level, p0, groups, trees, seed, *grid]
    data = subprocess.check_output(list(map(str, args)), text=True)
    rows = [{key: (int if key in ('group', 'trees') else float)(value)
             for key, value in row.items()} for row in csv.DictReader(io.StringIO(data))]
    if len(rows) != groups * len(grid):
        raise RuntimeError('incomplete group/grid output')
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--table', choices=('III', 'IV'), help='run one custom grid instead of the comparison')
    ap.add_argument('--simulate', type=Path, help='resume full simulation in this checkpoint directory')
    ap.add_argument('--level', type=int, choices=range(1, 8))
    ap.add_argument('--p0', type=float)
    ap.add_argument('--grid', nargs='+', type=float)
    ap.add_argument('--groups', type=int, default=1)
    ap.add_argument('--trees', '--smoke-trees', type=int, default=1, help='trees per group')
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--binary', type=Path, help='existing C++17 executable')
    ap.add_argument('--output', type=Path, help='JSON file (default stdout)')
    a = ap.parse_args()
    if a.table is None:
        if a.output is None:
            ap.error('--output required for full comparison')
        from fern_five_threshold import run
        return run(a.output, a.simulate)
    if a.simulate is not None:
        ap.error('--simulate is only for the full comparison')
    level = a.level or (4 if a.table == 'III' else 3)
    p0 = a.p0 if a.p0 is not None else (.06299 if a.table == 'III' else .10949)
    grid = a.grid or [p0 - 1e-5, p0, p0 + 1e-5]
    rows = sample(a.table, level, p0, grid, a.groups, a.trees, a.seed, a.binary)
    result = dict(mode='weighted', table=a.table, level=level, p0=p0, grid=grid,
                  seed=a.seed, groups=a.groups, trees_per_group=a.trees, rows=rows)
    data = json.dumps(result, indent=2, allow_nan=False)
    if a.output:
        a.output.parent.mkdir(parents=True, exist_ok=True)
        a.output.write_text(data + '\n')
    else:
        print(data)


if __name__ == '__main__':
    main()
