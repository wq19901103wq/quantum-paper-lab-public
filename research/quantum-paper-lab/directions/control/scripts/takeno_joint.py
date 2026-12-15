#!/usr/bin/env python3
"""Takeno Fig.3 joint frequency-interval squares and power-offset diagnostic; stdlib only."""
import argparse, csv, json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import takeno_squares as sq
import takeno_frequency as tf
import takeno_phase as ph

T0, T1 = .123, .133
PTH = (178., 182.)
BUDGET = 50000
MINW = 1e-7
XTOL = 1e-15

def common_k():
    points = tf.load_points()
    common = [(0., math.inf)]
    for r in points:
        common = tf.intersect(common, tf.point_intervals(r, tf.CIRCUIT))
    if len(common) != 1 or not (common[0][0] <= 2*math.pi <= common[0][1]):
        raise ValueError('expected one common k interval containing 2*pi')
    return common[0], len(points)

def enc_k(x0, x1, t0, t1, k0, k1):
    e0 = ph.enc(x0, x1, t0, t1, k0)
    e1 = ph.enc(x0, x1, t0, t1, k1)
    return e0[0], e1[1], e1[2], e0[3]

def split(b, sp):
    d = ((b[1]-b[0])/sp[0], (b[3]-b[2])/sp[1], (b[5]-b[4])/sp[2])
    if d[0] >= d[1] and d[0] >= d[2]:
        m = (b[0]+b[1])/2
        return (b[0], m, b[2], b[3], b[4], b[5]), (m, b[1], b[2], b[3], b[4], b[5])
    if d[1] >= d[2]:
        m = (b[2]+b[3])/2
        return (b[0], b[1], b[2], m, b[4], b[5]), (b[0], b[1], m, b[3], b[4], b[5])
    m = (b[4]+b[5])/2
    return (b[0], b[1], b[2], b[3], b[4], m), (b[0], b[1], b[2], b[3], m, b[5])

def sum_empty(paper, kr, x0, x1, budget=BUDGET):
    (Ls, Us), (La, Ua) = ph.bands(paper)
    lo, hi = Ls+La, Us+Ua
    sp = (x1-x0, T1-T0, kr[1]-kr[0])
    st, n, small = [(x0, x1, T0, T1, kr[0], kr[1])], 0, False
    while st and n < budget:
        b = st.pop()
        n += 1
        sl, sh, al, ah = enc_k(*b)
        if sh+ah < lo or sl+al > hi:
            continue
        x, t, k = ((b[0]+b[1])/2, (b[2]+b[3])/2, (b[4]+b[5])/2)
        sv, av = ph.unmixed(x, t, k)
        if lo <= sv+av <= hi:
            return dict(proved_empty=False, boxes=n, unresolved=False)
        if max((b[1]-b[0])/sp[0], (b[3]-b[2])/sp[1], (b[5]-b[4])/sp[2]) < MINW:
            small = True
            continue
        st.extend(split(b, sp))
    return dict(proved_empty=not st and not small, boxes=n, unresolved=bool(st or small))

def q_witness(x, t, k, paper):
    (Ls, Us), (La, Ua) = ph.bands(paper)
    s, a = ph.unmixed(x, t, k)
    S, den = s+a, a-s
    if den <= 0:
        return None
    qlo = max(0., (Ls-s)/den, (a-Ua)/den)
    qhi = min(1., (Us-s)/den, (a-La)/den)
    if qlo > qhi:
        return None
    q = (qlo+qhi)/2
    db = ph.mixed_db(x, t, k, q)
    if all(abs(db[j]-paper[j]) <= sq.TOL+1e-10 for j in range(2)):
        return dict(x=x, loss=t-T0, k=k, Q=q, db=list(db),
                    within=[abs(db[j]-paper[j]) <= sq.TOL+1e-10 for j in range(2)])
    return None

def nominal_witness(paper, power, kr):
    x = math.sqrt(power/180.)
    k = 2*math.pi
    if not (kr[0] <= k <= kr[1]):
        return None
    for a, b in sq.allowed(x, 0., k, paper, upper=.01)['common']:
        loss = (a+b)/2
        db = sq.spectrum(x, loss, k)
        if all(abs(db[j]-paper[j]) <= sq.TOL+1e-10 for j in range(2)):
            return dict(x=x, loss=loss, k=k, Pth_mw=power/x**2, Q=sq.Q,
                        db=list(db), within=[True, True])
    return None

def corner_power_offset(paper, power, kr):
    k = kr[0]
    (Ls, Us), (La, Ua) = ph.bands(paper)
    slo = Ls+La
    def vals(x):
        s, a = ph.unmixed(x, T0, k)
        return s, a, s+a
    def bis(fun, target, high):
        v0, v1 = fun(0.), fun(.8)
        if high:
            if not (v0 < target <= v1):
                return None
        elif not (v1 <= target < v0):
            return None
        lo, hi = 0., .8
        for _ in range(80):
            m = (lo+hi)/2
            v = fun(m)
            if (v >= target) if high else (v <= target):
                hi = m
            else:
                lo = m
        return lo, hi
    bs = (bis(lambda x: vals(x)[0], Us, False),
          bis(lambda x: vals(x)[1], La, True),
          bis(lambda x: vals(x)[2], slo, True))
    if any(b is None for b in bs):
        return dict(necessary_only=True, unresolved=True, lower_bound_mw=None,
                    sufficient=False, witness=None, offset_witness_mw=None)
    x_lb = max(b[0] for b in bs)
    x_w = max(b[1] for b in bs)
    p_lb = 178.*x_lb*x_lb
    w = q_witness(x_w, T0, k, paper) if x_w <= .8 else None
    suff = w is not None and 178.*x_w*x_w > power
    p_w = 178.*x_w*x_w if suff else None
    off_w = p_w-power if suff else None
    wit = None
    if suff:
        wit = dict(w, x_lower=x_lb, x_witness=x_w, Pth_mw=178.,
                   actual_power_mw=p_w, offset_mw=off_w, direction='increase')
    return dict(necessary_only=not suff, unresolved=False,
                lower_bound_mw=max(0., p_lb-power), sufficient=suff,
                witness=wit, offset_witness_mw=off_w, x_lower=x_lb,
                x_witness=x_w, p_lower_mw=p_lb, p_witness_mw=p_w,
                direction='increase')

def run():
    kr, count = common_k()
    klo, khi = kr
    rows, points = [], []
    summary = {n: dict(branches_pass=0, pairs_pass=0) for n in ('printed', 'angular')}
    for p, px, sy, ay in zip(sq.P, sq.X, sq.YS, sq.YA):
        paper = [-10+(1968-y-14)*32/1693 for y in (sy, ay)]
        xcap = math.sqrt(p/180.)
        lfit = .00249+.00222*xcap
        pt = dict(power_mw=p, paper_db=paper, caption_x=xcap, fitted_loss=lfit,
                  eps_center_x=(px+14-606)/2308, baseline={})
        for name, k in (('printed', 1.), ('angular', 2*math.pi)):
            base = sq.spectrum(xcap, lfit, k)
            delta = [base[j]-paper[j] for j in range(2)]
            within = [abs(delta[j]) <= sq.TOL for j in range(2)]
            pt['baseline'][name] = dict(db=list(base), delta=delta, within=within)
            summary[name]['branches_pass'] += sum(within)
            summary[name]['pairs_pass'] += int(all(within))
            for j, br in enumerate(('s', 'a')):
                rows.append(dict(power_mw=p, model=name, branch=br,
                    paper_db=paper[j], baseline_db=base[j], delta_db=delta[j],
                    tolerance_db=sq.TOL, within=within[j]))
        x0, x1 = math.sqrt(p/PTH[1]), math.sqrt(p/PTH[0])
        su = sum_empty(paper, kr, x0, x1)
        w = None if su['proved_empty'] else nominal_witness(paper, p, kr)
        status = 'proved_infeasible' if su['proved_empty'] else ('feasible' if w else 'undetermined')
        pt['frequency_interval'] = dict(x_range=[x0, x1], sum_check=su,
            status=status, inevitable_out_of_tolerance=su['proved_empty'],
            phase_invariant_sum_empty=su['proved_empty'], witness=w)
        if w:
            pt['power_offset'] = dict(lower_bound_mw=0., offset_witness_mw=0.,
                sufficient=True, necessary_only=False, exact=True, direction='zero',
                witness=dict(w, actual_power_mw=p, offset_mw=0., direction='zero'))
        else:
            pt['power_offset'] = corner_power_offset(paper, p, kr)
        points.append(pt)
    joint = {st: [q['power_mw'] for q in points
                  if q['frequency_interval']['status'] == st]
             for st in ('proved_infeasible', 'feasible', 'undetermined')}
    qmax = (ph.HZ*khi)**2
    mono = dict(qmax=qmax, a_t_negative=qmax < T0*T0*.2**2,
                s_t_positive=qmax < T0*T0,
                S_t_negative=2*qmax/(T0*T0*.2**2+qmax)+2*qmax/(T0*T0+qmax) < 1)
    metrics = dict(source='quant-ph/0702139v1 Figure 3', diagnostic_only=True,
        training_steps=0, tolerance_db=sq.TOL,
        frequency=dict(vertices=count, input_sha256=tf.DIGEST,
            tolerance_db=tf.TOLERANCE, common_k=list(kr),
            contains_2pi=klo <= 2*math.pi <= khi, contains_1=klo <= 1. <= khi),
        domains=dict(Pth_mw=list(PTH), loss=[0., .01], Q=[0., 1.], k=list(kr)),
        numerical=dict(sum_budget=BUDGET, normalized_width=MINW,
                       bisection=XTOL, membership_slack_db=1e-10),
        monotone_constants=mono, summary=summary, joint=joint, points=points)
    return metrics, rows

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', required=True, type=Path)
    args = ap.parse_args()
    metrics, rows = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2,
                                     allow_nan=False)+'\n', encoding='utf-8')
    with (args.output.parent/'comparison.csv').open('w', encoding='utf-8', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        wr.writeheader()
        wr.writerows(rows)

if __name__ == '__main__':
    main()
