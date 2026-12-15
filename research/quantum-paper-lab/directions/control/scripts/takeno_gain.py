#!/usr/bin/env python3
"""Joint x,L inversion of Takeno Figure 3, standard library only."""
import argparse
import csv
import heapq
import json
import math
from pathlib import Path
import takeno_squares as s

XTOL = 2e-8
BUDGET = 300000


def enclosure(x0, x1, l0, l1, k):
    """Outward padded natural interval enclosure of the linear mixed spectra.

    All denominators positive (k>0). Amplitudes, denominators and phase
    coefficients are bounded separately; dependency only enlarges the box.
    """
    t0, t1 = .123+l0, .123+l1
    h = 2e6*k*.5/299792458
    b0, b1 = (h/t1)**2, (h/t0)**2
    ds0, ds1 = (1+x0)**2+b0, (1+x1)**2+b1
    da0, da1 = (1-x1)**2+b0, (1-x0)**2+b1
    a0, a1 = 4*s.K*x0/t1, 4*s.K*x1/t0
    out = []
    for u, v in ((1-s.Q, s.Q), (s.Q, 1-s.Q)):
        lo = 1-u*a1/ds0+v*a0/da1
        hi = 1-u*a0/ds1+v*a1/da0
        pad = 2e-13*max(1, abs(lo), abs(hi))
        out.append((lo-pad, hi+pad))
    return out


def bands(paper):
    return [tuple((1+s.NOISE)*10**((v+sign*s.TOL)/10)-s.NOISE
                  for sign in (-1, 1)) for v in paper]


def possible(box, k, limits):
    return all(a <= d and c <= b for (a, b), (c, d)
               in zip(enclosure(*box, k), limits))


def endpoint(paper, k, upper, maximize=False, xtol=XTOL, budget=BUDGET):
    """Global branch/bound; return outer/inner x bounds and feasible witness.

    A heap retains every unexcluded box that can improve the feasible bound.
    No grid or local optimizer is used to establish an outer bound.
    """
    limits = bands(paper)
    heap, serial = [], 0
    best, witness = (0. if maximize else 1.), None
    def push(box):
        nonlocal serial
        if possible(box, k, limits):
            serial += 1
            heapq.heappush(heap, ((-box[1] if maximize else box[0]), serial, box))
    push((0., 1., 0., upper))
    count = 0
    while heap and count < budget:
        outer = -heap[0][0] if maximize else heap[0][0]
        if witness and abs(best-outer) <= xtol:
            break
        _, _, box = heapq.heappop(heap)
        x0, x1, l0, l1 = box
        if witness and ((x1 <= best) if maximize else (x0 >= best)):
            continue
        count += 1
        x = (x0+x1)/2
        # Exact one-dimensional band inversion supplies a common L witness.
        if witness is None or ((x > best) if maximize else (x < best)):
            parts = s.allowed(x, 0., k, paper, upper=upper)['common']
            if parts:
                loss = sum(parts[0])/2
                if max(abs(a-b) for a, b in zip(s.spectrum(x, loss, k), paper)) <= s.TOL+1e-10:
                    best, witness = x, dict(x=x, loss=loss)
        # Normalized bisection contracts both coordinates; never drops a box.
        if x1-x0 >= (l1-l0)/(.123+upper):
            mid = (x0+x1)/2
            push((x0, mid, l0, l1))
            push((mid, x1, l0, l1))
        else:
            mid = (l0+l1)/2
            push((x0, x1, l0, mid))
            push((x0, x1, mid, l1))
    outer = (-heap[0][0] if maximize else heap[0][0]) if heap else best
    # All remaining boxes may be worse than an already found witness.
    outer = max(outer, best) if maximize else min(outer, best)
    converged = witness is not None and abs(best-outer) <= xtol
    return dict(outer_x=outer, inner_x=best if witness else None,
                witness=witness, boxes=count, converged=converged,
                proven_empty=not heap and witness is None,
                bracket_width=abs(best-outer) if witness else None)


def project(paper, k, upper):
    low = endpoint(paper, k, upper)
    high = endpoint(paper, k, upper, True)
    valid = low['converged'] and high['converged']
    def gain(x):
        return 1/(1-x)**2 if x < 1 else None
    return dict(minimum=low, maximum=high, converged=valid,
                x_outer_hull=[low['outer_x'], high['outer_x']],
                x_inner_extrema=[low['inner_x'], high['inner_x']],
                gain_outer_hull=[gain(low['outer_x']), gain(high['outer_x'])])


def threshold(projection, power):
    a, b = projection['x_outer_hull']
    return [power/b**2 if b else None, power/a**2 if a else None]


def run():
    old, rows = s.run()
    points = []
    for point in old['points']:
        p, paper = point['power_mw'], point['paper_db']
        item = dict(power_mw=p, paper_db=paper, caption_x=point['caption_x'],
                    eps_center_x=point['eps_center_x'], models={})
        for name, k in (('printed', 1.), ('angular', 2*math.pi)):
            model = {}
            for domain, upper in (('low_loss', .01), ('broad_loss', 1.)):
                projection = project(paper, k, upper)
                projection['threshold_outer_hull_mw'] = threshold(projection, p)
                projection['intersects_178_182_outer'] = (
                    projection['threshold_outer_hull_mw'][0] <= 182 and
                    projection['threshold_outer_hull_mw'][1] >= 178)
                tr = projection['threshold_outer_hull_mw']
                projection['threshold_minus_180_mw'] = [v-180 for v in tr]
                projection['threshold_distance_from_178_182_mw'] = max(178-tr[1], tr[0]-182, 0)
                witness = None
                if projection['intersects_178_182_outer']:
                    th = (max(178, tr[0])+min(182, tr[1]))/2
                    xx = math.sqrt(p/th)
                    parts = s.allowed(xx, 0, k, paper, upper=upper)['common']
                    if parts:
                        witness = dict(threshold_mw=th, x=xx, loss_intervals=parts)
                projection['threshold_178_182_witness'] = witness
                model[domain] = projection
                for edge in ('minimum', 'maximum'):
                    w = projection[edge]['witness']
                    if w:
                        for j, value in enumerate(s.spectrum(w['x'], w['loss'], k)):
                            rows.append(dict(power_mw=p, model=name,
                                condition=domain+'_'+edge, branch=('s', 'a')[j],
                                x=w['x'], loss=w['loss'], paper_db=paper[j],
                                calculated_db=value, delta_db=value-paper[j],
                                tolerance_db=s.TOL, within=abs(value-paper[j]) <= s.TOL+1e-10))
            item['models'][name] = model
        points.append(item)
    common = {}
    for name, k in (('printed', 1.), ('angular', 2*math.pi)):
        common[name] = {}
        for domain, upper in (('low_loss', .01), ('broad_loss', 1.)):
            ranges = [p['models'][name][domain]['threshold_outer_hull_mw'] for p in points]
            lo, hi = max(r[0] for r in ranges), min(r[1] for r in ranges)
            result = dict(outer_intersection_mw=[lo, hi] if lo <= hi else [],
                          all_converged=all(p['models'][name][domain]['converged'] for p in points),
                          empty_proved_by_outer_hulls=lo > hi,
                          lower_limiting_power_mw=points[max(range(9), key=lambda i: ranges[i][0])]['power_mw'],
                          upper_limiting_power_mw=points[min(range(9), key=lambda i: ranges[i][1])]['power_mw'])
            # A hull overlap alone is not an existence proof.
            if lo <= hi:
                th = (lo+hi)/2
                witnesses = []
                for p in points:
                    x = math.sqrt(p['power_mw']/th)
                    parts = s.allowed(x, 0, k, p['paper_db'], upper=upper)['common'] if x <= 1 else []
                    witnesses.append(dict(power_mw=p['power_mw'], x=x, loss_intervals=parts))
                result.update(candidate_threshold_mw=th, witnesses=witnesses,
                              existence_proved=all(w['loss_intervals'] for w in witnesses))
            common[name][domain] = result
    measured = {}
    for name, k in (('printed', 1.), ('angular', 2*math.pi)):
        p100 = points[5]
        measured[name] = s.gain_diagnostic(0, .0038, k, p100['paper_db'], 100)
        measured[name]['gain_18_7_included'] = any(a <= 18.7 <= b for a, b in measured[name]['gain_intervals'])
    return dict(source_url='https://arxiv.org/pdf/quant-ph/0702139v1#page=3',
                source_sha256=s.SHA, source_coordinates=dict(power=list(s.P), x=list(s.X), ys=list(s.YS), ya=list(s.YA)),
                tolerance_db=s.TOL, numerical_x_tolerance=XTOL, interval_padding_relative=2e-13,
                endpoint_box_budget=BUDGET, diagnostic_only=True, training_steps=0,
                baseline_summary=old['summary'], points=points, common_threshold=common,
                measured_100mw=measured, measured_equivalent_threshold_mw=100/(1-1/math.sqrt(18.7))**2,
                range_meaning='Outer hulls and feasible endpoint brackets; hull interiors are not asserted feasible.'), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    metrics, rows = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    with (args.output.parent/'comparison.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
