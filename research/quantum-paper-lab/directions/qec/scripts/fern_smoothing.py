"""Post-hoc rendering check for Fern and Whaley Figures 2 and 4."""
import argparse
import csv
import json
import math
from pathlib import Path

import fern_depolarizing as dep
import fern_two_pauli as two


ROOT = Path(__file__).resolve().parents[1]/'results'
# v2 two.eps, LT0 polyline after the clipped start (1212, 420).
TWO_V2_Y = (
    552, 928, 1280, 1611, 1919, 2207, 2475, 2723, 2952, 3163,
    3356, 3531, 3690, 3834, 3961, 4074, 4172, 4256, 4326, 4384,
    4429, 4461, 4482, 4491, 4489, 4477, 4454, 4421, 4379, 4327,
    4266, 4197, 4120, 4034, 3940, 3839, 3731, 3615, 3493, 3365,
    3230, 3089, 2942, 2789, 2631, 2468, 2299, 2126, 1948, 1765,
)


def previous(name):
    with (ROOT/f'fern-{name}-20261217/comparison.csv').open(newline='') as f:
        return list(csv.DictReader(f))


def bezier(values, t):
    """Evaluate a Bernstein polynomial. Control ordinates stay unchanged."""
    n = len(values)-1
    return math.fsum(math.comb(n,j)*t**j*(1-t)**(n-j)*v for j,v in enumerate(values))


def clipped_start(values):
    """The first visible point in Fig. 4 lies between two output samples."""
    left, right = (bezier(values, i/99) for i in (49, 50))
    if not left < .113905 < right:
        raise ValueError('curve does not enter the frame between 50 and 51')
    fraction = (.113905-left)/(right-left)
    return dict(m=50+fraction, p50=left, p51=right,
                v3_x=1620+5240*fraction/50, v3_observed=1690,
                v2_x=1134+5828*fraction/50, v2_observed=1212)


def controls(fig):
    name, field, channel = (('depolarizing','outer','depolarizing') if fig == 2
                            else ('two-pauli','n2','two_pauli'))
    roots = {}
    for row in previous('levels'):
        if row['channel'] == channel and row['n1'] == '5':
            roots[int(row['n2'])] = (float(row['local_percent'])/100, 'levels')
    vertices = []
    for row in previous(name):
        if row['inner' if fig == 2 else 'n1'] != '5':
            continue
        m = int(row[field])
        roots[m] = (float(row['calculated_p']),name)
        if row['kind'] == f'figure_{fig}':
            vertices.append((m, float(row['paper_p']), float(row['tolerance_p'])))
    if [m for m,_,_ in vertices] != list(range(20 if fig==2 else 51,101)):
        raise ValueError('incomplete original curve')
    data = []
    for m in range(1,101):
        if m in roots:
            value, source = roots[m]
        else:
            value = dep.threshold(5,m) if fig==2 else two.threshold(m)
            source = 'new'
        data.append(dict(m=m, threshold=value, source=source))
    return data, vertices


def calculate():
    rows, curves = [], {}
    for fig in (2,4):
        controls_m, vertices = controls(fig)
        values = [c['threshold'] for c in controls_m]
        y2, lower, span = ((dep.V2_Y, .06365, .00009) if fig == 2
                           else (TWO_V2_Y, .113905, .00004))
        step = span/(4872-420)
        curve = []
        for (m, paper, tolerance), y in zip(vertices, y2, strict=True):
            raw = values[m-1]
            smooth = bezier(values,(m-1)/99)
            delta = smooth-paper
            v2 = lower+(y-420)*step
            curve.append(dict(figure=fig,m=m,paper=paper,threshold=raw,
                              raw_delta=raw-paper,raw_passed=abs(raw-paper)<=tolerance,
                              bezier=smooth,bezier_delta=delta,tolerance=tolerance,
                              within_line=abs(delta)<=tolerance,
                              within_rounding=abs(delta)<=tolerance/5,
                              v2_y=y, v2_p=v2, v2_delta=smooth-v2,
                              v2_within_rounding=abs(smooth-v2)<=step/2))
        rows.extend(curve)
        curves[str(fig)] = dict(controls=controls_m, new=sum(v['source']=='new' for v in controls_m),
                                vertices=len(curve), raw_passed=sum(r['raw_passed'] for r in curve),
                                within_line=sum(r['within_line'] for r in curve),
                                within_rounding=sum(r['within_rounding'] for r in curve),
                                max_abs_delta=max(abs(r['bezier_delta']) for r in curve),
                                v2_half_step=step/2,
                                v2_within_rounding=sum(r['v2_within_rounding'] for r in curve),
                                v2_max_abs_delta=max(abs(r['v2_delta']) for r in curve),
                                peaks={k:max(curve,key=lambda r:r[k])['m']
                                       for k in ('paper','threshold','bezier')})
        if fig == 4:
            curves['4']['entry'] = clipped_start(values)
    return dict(paper='arXiv:0708.1597v3',paper_reproduced=False,
                scope='post-hoc plotting diagnostic, not a new physical threshold',
                curves=curves, comparisons=rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',required=True,type=Path)
    output = p.parse_args().output
    result = calculate()
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    rows = result['comparisons']
    with output.with_name('comparison.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__=='__main__':
    main()
