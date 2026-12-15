"""Hall supply bounds for the archived centered Bernoulli lattice (stdlib)."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from functools import lru_cache
from math import comb, isqrt, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'results/minimax-20261027/metrics.json'
LATTICE = 'results/mmh-lattice-20261215/metrics.json'
SCALE = 10**40
QMAX = 100
PAPER = ((20, 15, '8.10', '16.8'), (40, 32, '7.60', '15.7'),
         (60, 45, '9.40', '19.2'))


@lru_cache(None)
def tail(n, k):
    """Exact P(Bin(n,3/4)>=k), as integer numerator / 4**n."""
    den = 4**n
    if k <= 0:
        return den, den
    if k > n:
        return 0, den
    # Use the shorter of the two exact sums. No floating underflow.
    if k <= n-k+1:
        num = den-sum(comb(n, j)*3**j for j in range(k))
    else:
        num = sum(comb(n, j)*3**j for j in range(k, n+1))
    return num, den


def frames(q):
    t = isqrt(64*q)
    return t + (t*t < 64*q)


def subsets(w, h):
    """One nested square per inward layer, including the full target."""
    a = (w-h)//2
    return [(a+i, a+h-1-i) for i in range((h+1)//2)]


def square_distance(x, y, lo, hi):
    return max(lo-x, 0, x-hi)**2 + max(lo-y, 0, y-hi)**2


def neighborhoods(w, h):
    out = []
    for lo, hi in subsets(w, h):
        counts = Counter(square_distance(x, y, lo, hi)
                         for x in range(w) for y in range(w))
        total = 0
        ns = []
        for q in range(QMAX+1):
            total += counts[q]
            ns.append(total)
        out.append((lo, hi, (hi-lo+1)**2, ns))
    return out


def cdf_bounds(w, h, groups):
    """Upper CDF conditional on acceptance; never multiply subset tails."""
    an, ad = tail(w*w, h*h)
    bounds, active = [], []
    for q in range(QMAX+1):
        best, who = SCALE, None
        for lo, hi, k, ns in groups:
            num, den = tail(ns[q], k)
            # P(E|A)<=P(E)/P(A). ceil gives an outward bound.
            top, bottom = num*ad*SCALE, den*an
            value = min(SCALE, (top+bottom-1)//bottom)
            if value < best:
                best, who = value, [lo, hi]
        bounds.append(best)
        active.append(who)
    # F(q)<=F(r)<=bound(r) for every r>=q.
    for q in range(QMAX-1, -1, -1):
        bounds[q] = min(bounds[q], bounds[q+1])
    # Cap the lower random variable at QMAX; discard the far tail safely.
    bounds[-1] = SCALE
    return bounds, active, (an, ad)


def distribution(cdf, cost):
    pmf, previous = Counter(), 0
    for q, value in enumerate(cdf):
        pmf[cost(q)] += value-previous
        previous = value
    return {k: v for k, v in pmf.items() if v}


def convolve(pmf, cap, n=20):
    """Exact integer convolution truncated above a nonnegative total budget."""
    dp = {0: 1}
    for _ in range(n):
        nxt = Counter()
        for a, u in dp.items():
            for b, v in pmf.items():
                if a+b <= cap:
                    nxt[a+b] += u*v
        dp = nxt
    return sum(dp.values()), SCALE**n


def probability(num, den):
    if not num:
        return dict(upper='0', log10_upper=None)
    # String scientific form is display only; integer ratio is authoritative.
    from decimal import Decimal, ROUND_CEILING, localcontext
    with localcontext() as ctx:
        ctx.prec = 16
        ctx.rounding = ROUND_CEILING
        value = Decimal(num)/Decimal(den)
        return dict(upper=format(value, '.10E'),
                    log10_upper=float(value.log10()),
                    numerator=str(num), denominator=str(den))


def archived_bound(x, groups):
    occupancy = x['occupancy']
    best, witness = 0, None
    for lo, hi, k, _ in groups:
        distances = sorted(square_distance(i, j, lo, hi)
                           for i, row in enumerate(occupancy)
                           for j, value in enumerate(row) if value)
        q = distances[k-1]
        if q > best:
            best, witness = q, [lo, hi]
    return best, witness


def run():
    raw = (ROOT/SOURCE).read_bytes()
    lattice_raw = (ROOT/LATTICE).read_bytes()
    data, lattice = json.loads(raw), json.loads(lattice_raw)
    exact = {r['case']: r for r in lattice['records']}
    inputs = [x for x in data['inputs'] if x['unit'] == 'um']
    if len(inputs) != 60 or len({x['id'] for x in inputs}) != 60:
        raise ValueError('expected 60 distinct archived inputs')
    rows, records, analyses = [], [], []
    for w, h, d, t in PAPER:
        scenario = f'{w}x{w}-to-{h}x{h}'
        samples = [x for x in inputs if x['scenario'] == scenario]
        if len(samples) != 20:
            raise ValueError('expected 20 cases per scenario')
        groups = neighborhoods(w, h)
        cdf, active, acceptance = cdf_bounds(w, h, groups)
        # Strict upper endpoint: sum T <20*(printed+.05).
        # For floor(10*d), sum <= floor(10*20*upper) is a safe relaxation.
        from decimal import Decimal
        t_endpoint = 20*(Decimal(t)+Decimal('.05'))
        tcap = int(t_endpoint)-int(t_endpoint == int(t_endpoint))
        dcap = int(200*(Decimal(d)+Decimal('.005')))
        pt = convolve(distribution(cdf, frames), tcap)
        pd = convolve(distribution(cdf, lambda q: isqrt(1600*q)), dcap)
        joint = pt if pt[0]*pd[1] <= pd[0]*pt[1] else pd
        current = []
        for x in samples:
            a = (w-h)//2
            if x['scale'] != 4 or x['target'] != [a,a+h,a,a+h]:
                raise ValueError('unexpected archived geometry')
            if len(x['occupancy']) != w or any(len(z) != w for z in x['occupancy']):
                raise ValueError('unexpected source shape')
            q, witness = archived_bound(x, groups)
            old = exact[x['id']]
            if q > old['q']:
                raise ArithmeticError('Hall lower bound exceeds exact bottleneck')
            current.append(dict(case=x['id'], hall_q=q, bottleneck_q=old['q'],
                                active_square=witness, q_gap=old['q']-q))
        records.extend(current)
        hd = sum(4*sqrt(r['hall_q']) for r in current)/20
        ht = sum(frames(r['hall_q']) for r in current)/20
        bd = sum(4*sqrt(r['bottleneck_q']) for r in current)/20
        bt = sum(frames(r['bottleneck_q']) for r in current)/20
        rows.append(dict(scenario=scenario, paper_distance_um=float(d),
                         hall_distance_um=hd, bottleneck_distance_um=bd,
                         distance_difference_um=bd-float(d), paper_T=float(t),
                         hall_T=ht, bottleneck_T=bt, T_difference=bt-float(t),
                         exact_hall_equal=sum(r['q_gap']==0 for r in current),
                         joint_probability_upper=probability(*joint)['upper']))
        analyses.append(dict(scenario=scenario, acceptance=probability(*acceptance),
                             rejection=probability(acceptance[1]-acceptance[0], acceptance[1]),
                             cdf_scale=str(SCALE), cdf_upper=[str(v) for v in cdf],
                             active_squares=active, T_sum_cap=tcap,
                             distance_decimum_sum_cap=dcap,
                             T_probability=probability(*pt),
                             distance_probability=probability(*pd),
                             joint_probability=probability(*joint)))
    return dict(scope='Hall necessary supply only; paper not reproduced',
                source=SOURCE, source_sha256=hashlib.sha256(raw).hexdigest(),
                bottleneck_source=LATTICE,
                bottleneck_sha256=hashlib.sha256(lattice_raw).hexdigest(),
                model=dict(p='3/4', layout='floor centered', spacing_um=4,
                           step_um=.5, accepted='total atoms >= target count',
                           independent_accepted_samples=20, q_cap=QMAX,
                           distance_lower_grid_um=.1,
                           selection='all 60 archived um inputs'),
                summary=rows, probabilities=analyses, records=records)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n',
                           encoding='utf-8')
    with args.output.with_name('comparison.csv').open('w', encoding='utf-8',
                                                    newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(result['summary'][0]),
                                lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['summary'])


if __name__ == '__main__':
    main()
