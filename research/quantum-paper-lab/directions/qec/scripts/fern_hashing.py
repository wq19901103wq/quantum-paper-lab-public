"""Fern and Whaley Fig. 3: hashing curve in two versions and held-out EPS knots."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / 'results/fern-hashing-20261217'
# left, bottom, width, height of the original EPS frames
FRAMES = {('v3', 'ind'): (1140, 800, 5720, 4000), ('v3', 'inds'): (1260, 800, 5600, 4000),
          ('v2', 'ind'): (798, 420, 6164, 4452), ('v2', 'inds'): (882, 420, 6080, 4452)}
RADIUS = 2.5


def extract(data, series=0):
    """Skip legend strokes and decode the requested polyline in EPS units."""
    text = data.decode('latin1')
    if '/gnulinewidth 5.000 def' not in text:
        raise ValueError('unexpected linewidth')
    lines = text.split('(Hashing bound)')[-1].split(f'\nLT{series}\n')[-1].split('\nstroke')[0]
    vertices = []
    for line in lines.splitlines()[2:]:
        x, y, op = line.split()
        x, y = int(x), int(y)
        if op == 'V':
            x += vertices[-1][0]
            y += vertices[-1][1]
        elif op not in ('M', 'L'):
            raise ValueError(line)
        vertices.append([x, y])
    return vertices


def h(x):
    if not 0 <= x <= .5:
        raise ValueError(x)
    return -(x*math.log(x)+(1-x)*math.log1p(-x))/math.log(2) if x else 0.


def increasing_root(f, lo, hi):
    for _ in range(60):
        mid = (lo+hi)/2
        if f(mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def ordinate(x):
    if x == 0 or x == .5:
        return .5-x
    target = 1-h(x)
    return increasing_root(lambda z: h(z)-target, 0, .5)


def touches(x, z, sx, sz):
    """Does the H=1 curve enter the half-linewidth disk around this knot?

    H increases in each argument. Only the quadrant towards H=1 is needed.
    A box enclosing an arc can rule out the entire arc. A feasible point
    proves intersection by continuity along the radius.
    """
    direction = 1 if h(x)+h(z) < 1 else -1

    def reached(u, v):
        a = min(.5, max(0., x+direction*u*sx))
        b = min(.5, max(0., z+direction*v*sz))
        return direction*(h(a)+h(b)-1) >= 0

    def height(u):
        return math.sqrt(max(0., RADIUS**2-u*u))

    intervals = [(0., RADIUS)]
    while intervals:
        lo, hi = intervals.pop()
        if not reached(hi, height(lo)):
            continue
        mid = (lo+hi)/2
        if any(reached(u, height(u)) for u in (lo, mid, hi)):
            return True
        if hi-lo < 1e-10:
            raise ArithmeticError('unresolved tangency')
        intervals.extend(((lo, mid), (mid, hi)))
    return False


def measure(record):
    version, panel = record['source'], record['panel']
    left, bottom, width, height = FRAMES[version, panel]
    start, span = (0., .5) if panel == 'ind' else (.10, .03)
    sx, sz = span/width, span/height
    vertices = record['vertices']
    if len(vertices) != (100 if panel == 'ind' else 6):
        raise ValueError('unexpected vertex count')
    for j, (u, v) in enumerate(vertices):
        if panel == 'inds' and j in (0, 5):
            continue  # clipped against the frame
        x, z = start+(u-left)*sx, start+(v-bottom)*sz
        y = ordinate(x)
        yield dict(version=version, panel=panel, index=j, eps_x=u, eps_z=v,
                   qx=x, paper_qz=z, local_qz=y, delta_qz=y-z,
                   delta_eps=(y-z)/sz, entropy_minus_one=h(x)+h(z)-1,
                   within=touches(x, z, sx, sz), x_half_unit=sx/2, z_half_unit=sz/2)


def overlap(a, b):
    if a is None or b is None:
        return None
    lo, hi = max(a[0], b[0]), min(a[1], b[1])
    return [lo, hi] if lo <= hi else None


def joint_box(a, b):
    def axis(r, name, half):
        return max(0, r[name]-r[half]), min(.5, r[name]+r[half])
    return [overlap(axis(a, name, half), axis(b, name, half))
            for name, half in [('qx','x_half_unit'), ('paper_qz','z_half_unit')]]


def allowed(box, model):
    """Admissible nonnegative correction interval, including coordinate rounding."""
    (a, b), (c, d) = box
    if model == 'entropy':
        return overlap([h(a)+h(c)-1, h(b)+h(d)-1], [0., 1.])
    limit = min(b, d) if model == 'offset' else 1.

    def error(x, y, t):
        if model == 'offset':
            return 1-h(max(0., x-t))-h(max(0., y-t))
        return 1-h(x*(1-t))-h(y*(1-t))

    if error(b,d,0) > 0 or error(a,c,limit) < 0:
        return None
    lo = 0. if error(a,c,0) >= 0 else increasing_root(lambda t: error(a,c,t), 0, limit)
    hi = limit if error(b,d,limit) <= 0 else increasing_root(lambda t: error(b,d,t), 0, limit)
    return [lo, hi]


def diagnose(rows):
    paired = {(r['version'], r['panel'], r['index']): r for r in rows}
    joint = []
    for r in rows:
        if r['version'] != 'v3':
            continue
        panel, i = r['panel'], r['index']
        box = joint_box(r, paired['v2', panel, i])
        if None in box:
            raise ValueError(f'incompatible source coordinates: {panel} {i}')
        (a,b), (c,d) = box
        joint.append(dict(panel=panel, index=i, box=box,
                          entropy_interval=[h(a)+h(c)-1, h(b)+h(d)-1]))
    fine = [r for r in joint if r['panel']=='inds']
    # Exclude the entire overlapping abscissa range, even at the panel edge.
    other = [r for r in joint if r['panel']=='ind'
             and (r['box'][0][1] < .10 or r['box'][0][0] > .13)]
    diagnostics = {}
    for model in ('entropy', 'offset', 'scale'):
        interval = [0.,1.]
        for r in fine:
            interval = overlap(interval, allowed(r['box'],model))
        shared = interval
        misses = []
        for r in other:
            trial = allowed(r['box'],model)
            if overlap(interval,trial) is None:
                misses.append(r['index'])
            shared = overlap(shared,trial) if shared and trial else None
        diagnostics[model] = dict(fitted_range=interval, common_range=shared,
                                  held_out=len(other), misses=misses)
    return joint, diagnostics


def weights(i):
    """Binomial(5000, i/99), normalized around the mode to avoid underflow."""
    if i in (0, 99):
        return [(0 if i == 0 else 5000, 1.)]
    mode = 5001*i//99
    w = {mode: 1.}
    for j in range(mode, 0, -1):
        w[j-1] = w[j]*j*(99-i)/((5001-j)*i)
        if w[j-1] < 1e-25:
            break
    for j in range(mode, 5000):
        w[j+1] = w[j]*(5000-j)*i/((j+1)*(99-i))
        if w[j+1] < 1e-25:
            break
    total = math.fsum(w.values())
    return [(j, v/total) for j, v in w.items()]


def smooth_curve(k=1313):
    """Post-hoc example, using three copies of the same on-curve control point."""
    control = [(j/10000, ordinate(j/10000)) for j in range(1,5000)]
    control[k:k] = [control[k-1]]*2
    points = []
    for i in range(100):
        w = weights(i)
        points.append(tuple(math.fsum(control[j][axis]*p for j,p in w) for axis in (0,1)))
    return points


def transition_range(i, bounds):
    """All repeated grid locations k consistent with one common rounded coordinate.

    The expected abscissa increases with k. Use integer binomial masses so
    the test around the change of sign is independent of the float recursion.
    """
    total = 99**5000
    mass = (99-i)**5000
    cumulative = 0
    possible = []
    for k in range(5000):
        if k:
            x = i/198+(2*cumulative+mass-total)/(total*10000)
            if bounds[0] <= x <= bounds[1]:
                possible.append(k)
        cumulative += mass
        mass = mass*(5000-k)*i//((k+1)*(99-i))
    return [possible[0],possible[-1]] if possible else None


def axis_check(records, points):
    intervals = [[0.,.5] for _ in points]
    checks = {}
    for r in records:
        if r['panel'] != 'ind':
            continue
        version = r['source']
        l, b, w, hgt = FRAMES[version, 'ind']
        axes = [('hash_x',[p[0] for p in r['vertices']],l,w),
                ('bit_x',r['bit_x'],l,w), ('phase_z',r['phase_z'],b,hgt)]
        for name, vals, zero, width in axes:
            if len(vals) != 100:
                raise ValueError('incomplete axis')
            misses, outer_misses = {}, []
            for i, u in enumerate(vals):
                lo, hi = [(u-zero+j)/(2*width) for j in (-.5, .5)]
                intervals[i] = overlap(intervals[i],[lo,hi])
                fixed = i/198+(.0001 if i <= 24 else -.0001)
                if not 25 <= i <= 27 and not lo <= fixed <= hi:
                    outer_misses.append(i)
                if not lo <= points[i][0] <= hi:
                    misses[str(i)] = zero+2*width*points[i][0]-u
            checks[version+'_'+name] = dict(outer_misses=outer_misses, smooth_misses_eps=misses)
    transition = []
    shared = [1,4999]
    for i in range(24,29):
        feasible = transition_range(i,intervals[i]) if intervals[i] else None
        shared = overlap(shared,feasible)
        transition.append(dict(i=i, bounds=intervals[i], example_x=points[i][0], allowed_k=feasible))
    return dict(axes=checks, transition=transition, common_k=shared)


def clipped_points(points):
    """Clip the two boundary-crossing chords against the lower frame limits."""
    def intercept(pair, axis):
        (x,y),(u,v) = (p[::axis] for p in pair)
        return y+(.10-x)*(v-y)/(u-x)
    return [(.10,intercept(points[19:21],1)), (intercept(points[23:25],-1),.10)]


def rendering(records, rows):
    points = smooth_curve()
    left, right = clipped_points(points)
    scores = {}
    for r in records:
        version, panel = r['source'], r['panel']
        l,b,w,hgt = FRAMES[version,panel]
        start, span = (0.,.5) if panel=='ind' else (.10,.03)
        pred = points if panel=='ind' else [left,*points[20:24],right]
        errors = [(l+w*(x-start)/span-u,b+hgt*(y-start)/span-v)
                  for (x,y),(u,v) in zip(pred,r['vertices'],strict=True)]
        group = [a for a in rows if (a['version'],a['panel'])==(version,panel)]
        for a in group:
            j = a['index']
            dx, dz = errors[j]
            a.update(bezier_qx=pred[j][0], bezier_qz=pred[j][1],
                     bezier_dx_eps=dx, bezier_dz_eps=dz, bezier_rounded=max(abs(dx),abs(dz))<=.5)
        scores[version+'_'+panel] = dict(rounded=sum(a['bezier_rounded'] for a in group),
                                         max_abs_eps=max(abs(x) for pair in errors for x in pair),
                                         clipped_errors=[errors[0],errors[-1]] if panel=='inds' else [])
    return dict(post_hoc=True, repeated_k=1313, scores=scores, sampling=axis_check(records,points))


def calculate(originals=None):
    records = json.loads((HERE/'vertices.json').read_text())
    if originals is not None:
        for r in records:
            raw = (originals/r['source']/(r['panel']+'.eps')).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=r['sha256'] or extract(raw)!=r['vertices']:
                raise ValueError('changed source or vertices')
            if r['panel']=='ind':
                for j, name in ((1,'bit_x'),(2,'phase_z')):
                    if [p[j-1] for p in extract(raw,j)] != r[name]:
                        raise ValueError('changed coordinate array: '+name)
    rows = [v for rec in records for v in measure(rec)]
    joint, diagnostics = diagnose(rows)
    scores = {}
    for version, panel in FRAMES:
        group = [r for r in rows if (r['version'],r['panel'])==(version,panel)]
        scores[version+'_'+panel] = dict(total=len(group), passed=sum(r['within'] for r in group))
    return dict(paper='arXiv:0708.1597', figure='Fig. 3, hashing baseline only', scores=scores,
                half_width_eps=RADIUS, paper_reproduced=False, comparisons=rows,
                cross_version=joint, diagnostic_hypotheses=diagnostics,
                rendering=rendering(records,rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--sources', type=Path, help='optional root containing v2 and v3 EPS folders')
    args = parser.parse_args()
    result = calculate(args.sources)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    rows = result['comparisons']
    with args.output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
