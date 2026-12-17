"""Boozer et al., Figs. 13c and 14c, stationary intensity correlations."""
import argparse
import csv
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from scipy.sparse.linalg import expm_multiply
import boozer_delay as short

HERE = short.HERE.parent / 'boozer-long-20261217'
TIMES = range(-10000, 10001, 10)
LEFT, ZERO, RIGHT = 1146.484375, 2125.507812, 3103.515625


def extract(folder, dest):
    """Read only the lower left theory panel, retaining vertical extents."""
    with dest.open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['figure','tau_ns','low','high'])
        for fig,(bottom,unit) in short.AXES.items():
            segments = []
            for path in ET.parse(folder / f'p{fig+3}.svg').iter():
                if path.get('stroke') != 'rgb(0%, 24.21875%, 99.609375%)':
                    continue
                tokens = path.get('d','').split()
                if not tokens or float(tokens[1]) > RIGHT:
                    continue
                if tokens[0]!='M' or set(tokens[3::3])!={'L'}:
                    raise ValueError('unexpected path')
                points = list(zip(map(float,tokens[1::3]),map(float,tokens[2::3]),strict=True))
                segments.extend(zip(points,points[1:]))
            for t in TIMES:
                x = ZERO + t*(RIGHT-ZERO if t>0 else ZERO-LEFT)/10000
                ys = []
                for (a,b),(c,d) in segments:
                    if min(a,c)<=x<=max(a,c):
                        ys.extend([b,d] if a==c else [b+(d-b)*(x-a)/(c-a)])
                if not ys:
                    writer.writerow([fig,t,None,None])
                    continue
                writer.writerow([fig,t,(min(ys)-bottom)/(unit-bottom),(max(ys)-bottom)/(unit-bottom)])


def simulate(pump):
    gen, state, diag, n, initial, flux = short.conditional(pump)
    raw, trace = [initial], 0.
    for step in range(251):
        path = expm_multiply(gen, state, start=0, stop=.040*2*np.pi*2.6, num=81)
        populations = path[:,diag]
        trace = max(trace,float(np.max(abs(populations.sum(axis=1)-1))))
        corr = (populations @ short.bm.PHOTONS).real/n
        if abs(corr[0]-raw[-1])>1e-9 or trace>1e-8 or flux>1e-9:
            raise ArithmeticError('moment, trace or flux mismatch')
        raw.extend(corr[1:])
        state = path[-1].copy()
        if step % 25 == 0:
            print(pump, step+1, 'of 251', flush=True)
    values = short.smooth(np.array(raw),.5)
    change = float(np.max(abs(values-short.smooth(np.array(raw[::2]),1.))))
    if change>1e-6 or len(values)!=len(TIMES):
        raise ArithmeticError('quadrature')
    return dict(values=values.tolist(), raw_zero=initial, trace_error=trace,
                flux_error=flux, grid_change=change)


def summarize(rows):
    err = [abs(r["delta"]) for r in rows]
    return dict(total=len(rows), passed=sum(r["passed"] for r in rows),
                mean_absolute_delta=sum(err)/len(err), max_absolute_delta=max(err))


def evaluate(dest, rebuild=False):
    dest.parent.mkdir(exist_ok=True, parents=True)
    prev = json.loads((short.HERE/'predictions.json').read_text())
    with (HERE/'reference.csv').open() as stream:
        refs = list(csv.DictReader(stream))
    keys = [(int(r['figure']), int(r['tau_ns'])) for r in refs]
    if keys != [(i,t) for i in short.PUMPS for t in TIMES]:
        raise ValueError("unexpected readout order")
    rows, panels = [], []
    for fig, x in short.PUMPS.items():
        name = f'prediction-{fig}.json'
        if rebuild:
            pred = simulate(x)
            dest.with_name(name).write_text(json.dumps(pred,indent=2,allow_nan=False)+'\n')
        else:
            pred = json.loads((HERE/name).read_text())
        local = np.array(pred["values"])
        if local.shape != (len(TIMES),) or not np.isfinite(local).all():
            raise ValueError("invalid simulation")
        change = float(np.max(abs(local[900:1101]-prev[str(fig)]["values"])))
        if change > 1e-7 or pred['trace_error']>1e-8 or pred['grid_change']>1e-6:
            raise ArithmeticError("inconsistent propagation")
        panel = []
        for r, value in zip((r for r in refs if int(r['figure'])==fig), local, strict=True):
            t = int(r['tau_ns'])
            row = dict(figure=fig, pump=x, tau_ns=t, local=float(value),
                       blue_low=None, blue_high=None, blue_mid=None, delta=None, passed=None)
            if r['low'] and r['high']:
                lo, hi = float(r['low']), float(r['high'])
                if lo>hi or not math.isfinite(lo+hi):
                    raise ValueError('invalid readout')
                row.update(blue_low=lo, blue_high=hi, blue_mid=(lo+hi)/2,
                           delta=float(value)-(lo+hi)/2,
                           passed=max(abs(float(value)-lo), abs(float(value)-hi))<=short.TOL)
                panel.append(row)
            elif abs(t) < 9980 or r["low"] or r["high"]:
                raise ValueError('missing interior vertex')
            rows.append(row)
        panels.append(dict(figure=fig, overlap_change=change, missing=len(TIMES)-len(panel),
                           zero=next(r for r in panel if r["tau_ns"]==0), full=summarize(panel),
                           outside_short=summarize([r for r in panel if abs(r["tau_ns"])>1000]),
                           checks={k:v for k,v in pred.items() if k!="values"}))
    result = dict(panels=panels, tolerance=short.TOL, paper_reproduced=False)
    dest.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    with dest.with_name('comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--simulate", action="store_true")
    parser.add_argument("--extract", type=Path, help="folder containing p16.svg and p17.svg")
    args = parser.parse_args()
    if args.extract:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        target = args.output.with_name("reference.csv")
        extract(args.extract, target)
        if target.read_bytes() != (HERE/'reference.csv').read_bytes():
            raise ValueError("different blue curve extraction")
    evaluate(args.output, args.simulate)
