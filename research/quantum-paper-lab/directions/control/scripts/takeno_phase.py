#!/usr/bin/env python3
"""Takeno Fig.3 nine squares with free common phase mixing; stdlib only."""
import argparse
import csv
import json
import math
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import takeno_squares as s

PTH = (178., 182.)
LMAX = .01
T0, T1 = .123, .133
BUDGET = 20000
MINW = 1e-7
PAD = 1e-12
Q0 = s.Q
HZ = 2e6*.5/299792458


def bands(paper):
    return [tuple((1+s.NOISE)*10**((v+sg*s.TOL)/10)-s.NOISE
                  for sg in (-1, 1)) for v in paper]


def unmixed(x, t, k):
    """Unmixed linear variances (s,a), denominators strictly positive."""
    h2 = (HZ*k)**2
    amp = 4*s.K*x*t
    return (1-amp/(t*t*(1+x)**2+h2), 1+amp/(t*t*(1-x)**2+h2))


def mixed_db(x, t, k, q):
    sv, av = unmixed(x, t, k)
    return tuple(10*math.log10((v+s.NOISE)/(1+s.NOISE))
                 for v in ((1-q)*sv+q*av, q*sv+(1-q)*av))


def enc(x0, x1, t0, t1, k):
    """Outward natural interval enclosure of s and a on a positive box."""
    h2 = (HZ*k)**2
    n0, n1 = 4*s.K*x0*t0, 4*s.K*x1*t1
    ds0 = t0*t0*(1+x0)**2+h2
    ds1 = t1*t1*(1+x1)**2+h2
    da0 = t0*t0*(1-x1)**2+h2
    da1 = t1*t1*(1-x0)**2+h2
    v = (1-n1/ds0, 1-n0/ds1, 1+n0/da1, 1+n1/da0)
    pad = PAD*max(1., *map(abs, v))
    return v[0]-pad, v[1]+pad, v[2]-pad, v[3]+pad


def children(box, xspan):
    x0, x1, t0, t1 = box
    dx, dt = (x1-x0)/xspan, (t1-t0)/LMAX
    if dx >= dt:
        m = (x0+x1)/2
        return [(x0, m, t0, t1), (m, x1, t0, t1)]
    m = (t0+t1)/2
    return [(x0, x1, t0, m), (x0, x1, m, t1)]


def sum_empty(paper, k, x0, x1):
    """Branch-and-bound proof using only the Q-invariant sum s+a."""
    slo = paper[0][0]+paper[1][0]
    shi = paper[0][1]+paper[1][1]
    stack, n, small = [(x0, x1, T0, T1)], 0, False
    xspan = x1-x0
    while stack and n < BUDGET:
        box = stack.pop()
        sl, sh, al, ah = enc(*box, k)
        if sh+ah < slo or sl+al > shi:
            continue
        xc, tc = (box[0]+box[1])/2, (box[2]+box[3])/2
        sv, av = unmixed(xc, tc, k)
        if slo <= sv+av <= shi:
            return dict(proved_empty=False, boxes=n, budget=BUDGET,
                        unresolved=False, sum_witness=[xc, tc-T0, sv+av])
        dx, dt = (box[1]-box[0])/xspan, (box[3]-box[2])/LMAX
        if max(dx, dt) < MINW:
            small = True
            continue
        n += 1
        stack.extend(children(box, xspan))
    return dict(proved_empty=not stack and not small, boxes=n,
                budget=BUDGET, unresolved=bool(stack or small),
                sum_witness=None)


def feasible(paper, k, x0, x1, xspan):
    """Certified outer exclusion or exact witness over x,t with free Q."""
    (Ls, Us), (La, Ua) = paper
    slo, shi = Ls+La, Us+Ua
    stack, n, small, witness = [(x0, x1, T0, T1)], 0, False, None
    while stack and n < BUDGET and witness is None:
        box = stack.pop()
        sl, sh, al, ah = enc(*box, k)
        if sl > Us or ah < La or sl+al > shi or sh+ah < slo:
            continue
        xc, tc = (box[0]+box[1])/2, (box[2]+box[3])/2
        sv, av = unmixed(xc, tc, k)
        den = av-sv
        qlo = max(0., (Ls-sv)/den, (av-Ua)/den)
        qhi = min(1., (Us-sv)/den, (av-La)/den)
        if qlo <= qhi:
            q = (qlo+qhi)/2
            vs, va = (1-q)*sv+q*av, q*sv+(1-q)*av
            if (Ls-1e-10 <= vs <= Us+1e-10 and
                    La-1e-10 <= va <= Ua+1e-10):
                witness = dict(x=xc, loss=tc-T0, Q=q, Q_bracket=[qlo, qhi],
                               linear=[vs, va], db=list(mixed_db(xc, tc, k, q)))
                break
        dx, dt = (box[1]-box[0])/xspan, (box[3]-box[2])/LMAX
        if max(dx, dt) < MINW:
            small = True
            continue
        n += 1
        stack.extend(children(box, xspan))
    if witness is not None:
        status = 'feasible'
    elif not stack and not small:
        status = 'proved_infeasible'
    else:
        status = 'undetermined'
    return dict(status=status, boxes=n, budget=BUDGET,
                unresolved=status == 'undetermined', witness=witness)


def run():
    points, rows = [], []
    for p, px, sy, ay in zip(s.P, s.X, s.YS, s.YA):
        xcap = math.sqrt(p/180.)
        lfit = .00249+.00222*xcap
        paper = [-10+(1968-y-14)*32/1693 for y in (sy, ay)]
        lin = bands(paper)
        x0, x1 = math.sqrt(p/PTH[1]), math.sqrt(p/PTH[0])
        xspan = x1-x0
        point = dict(power_mw=p, paper_db=paper,
                     eps_center_x=(px+14-606)/2308, caption_x=xcap,
                     fitted_loss=lfit, linear_bands=[list(z) for z in lin],
                     sum_band=[lin[0][0]+lin[1][0], lin[0][1]+lin[1][1]],
                     models={})
        for name, k in (('printed', 1.), ('angular', 2*math.pi)):
            base = s.spectrum(xcap, lfit, k)
            sudb = sum_empty(lin, k, x0, x1)
            ph = feasible(lin, k, x0, x1, xspan)
            w = ph['witness']
            if w is not None:
                w['Pth_mw'] = p/w['x']**2
                w['within'] = [abs(w['db'][j]-paper[j]) <= s.TOL+1e-10
                               for j in range(2)]
            inevitable = ph['status'] == 'proved_infeasible'
            point['models'][name] = dict(
                baseline=dict(db=list(base), delta=[base[j]-paper[j] for j in range(2)],
                              within=[abs(base[j]-paper[j]) <= s.TOL for j in range(2)]),
                phase_independent_sum_empty=sudb['proved_empty'],
                sum_check=sudb, inevitable_out_of_tolerance=inevitable,
                phase_check=ph)
            for j, branch in enumerate(('s', 'a')):
                rows.append(dict(power_mw=p, model=name, branch=branch,
                                 paper_db=paper[j], baseline_db=base[j],
                                 delta_db=base[j]-paper[j], tolerance_db=s.TOL,
                                 within=abs(base[j]-paper[j]) <= s.TOL))
        points.append(point)

    summary, common = {}, {}
    for name, k in (('printed', 1.), ('angular', 2*math.pi)):
        models = [q['models'][name] for q in points]
        summary[name] = dict(
            baseline_branches_pass=sum(sum(m['baseline']['within']) for m in models),
            baseline_pairs_pass=sum(all(m['baseline']['within']) for m in models),
            phase_independent_empty_pairs=sum(m['phase_independent_sum_empty'] for m in models),
            inevitable_pairs=sum(m['inevitable_out_of_tolerance'] for m in models),
            feasible_pairs=sum(m['phase_check']['status'] == 'feasible' for m in models),
            undetermined_pairs=sum(m['phase_check']['status'] == 'undetermined' for m in models))
        inex = [q['power_mw'] for q in points
                if q['models'][name]['inevitable_out_of_tolerance']]
        rem = [q for q in points if q['power_mw'] not in inex]
        wit = []
        for q in rem:
            parts = s.allowed(q['caption_x'], 0., k, q['paper_db'], upper=LMAX)['common']
            if parts:
                loss = sum(parts[0])/2
                db = s.spectrum(q['caption_x'], loss, k)
                good = all(abs(db[j]-q['paper_db'][j]) <= s.TOL+1e-10 for j in range(2))
            else:
                loss, db, good = None, None, False
            wit.append(dict(power_mw=q['power_mw'], loss_intervals=parts,
                            chosen_loss=loss, db=None if db is None else list(db),
                            within=good))
        common[name] = dict(
            all_nine_common_q_possible=False if inex else None,
            inevitable_powers=inex, remaining_powers=[q['power_mw'] for q in rem],
            shared_q=Q0, shared_Pth_mw=180.,
            remaining_witness_exists=all(w['within'] for w in wit),
            remaining_witnesses=wit)
    metrics = dict(
        source='quant-ph/0702139v1 Figure 3, ppd3.eps lines 2406-2450',
        source_sha256=s.SHA, diagnostic_only=True, training_steps=0,
        tolerance_db=s.TOL, horizontal_halfwidth=14/2308,
        constants=dict(T=.123, eta=.998, xi=.988, zeta=.99, noise=s.NOISE,
                       Q0=Q0, Lfit='.00249+.00222*x'),
        domains=dict(Pth_mw=list(PTH), loss=[0., LMAX]),
        enclosure=dict(relative_padding=PAD, box_budget=BUDGET,
                       normalized_width_limit=MINW),
        range_meaning='Pth is free per point in [178,182] for inevitable-out check; common-Q witness uses Pth=180.',
        summary=summary, points=points, common_q=common)
    return metrics, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    metrics, rows = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2,
                                     allow_nan=False)+'\n', encoding='utf-8')
    with (args.output.parent/'comparison.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
