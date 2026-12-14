"""Can one set of integer failures explain both Fig. 5b and the differences in 5c?"""
import argparse
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp

from sivak_readout import N, TOL, bounds, transform
from sivak_scaling import DATA, read, write_csv

METHODS = ('parity', 'any', 'linear')
STEP = np.array([29.4792, 20.5065])
ORIGIN = np.array([166.2138, 288.6610-255.2533-.5])


def coordinates(c):
    """Recover the 4-decimal translations of the circular markers in the PDF."""
    return np.round(ORIGIN + STEP*np.column_stack((c.x, c.y)), 4)


def windows(b, c):
    by_time = {(p.d, p.epoch): p for p in b}
    return np.array([[by_time[p.d, p.epoch+t].ler for t in (-10, 0, 10)]
                     + [by_time[p.d, p.epoch].floor] for p in c])


def axes(d, rates):
    r = (rates[:, :3]/rates[:, 3:])**(2/(d[:, None]+1))
    return np.column_stack((r[:, 1]-1, 5*(r[:, 0]-r[:, 2])))


def fit_axis(x, y):
    """Minimise the largest PDF error with a common scale and offset."""
    a = np.column_stack((x, np.ones_like(x)))
    constraint = np.column_stack((np.vstack((a, -a)), -np.ones(2*len(x))))
    fit = linprog([0, 0, 1], constraint, np.r_[y, -y],
                  bounds=[(0, None), (None, None), (0, None)],
                  options={'primal_feasibility_tolerance': 1e-10})
    if not fit.success or fit.x[0] <= 0:
        raise ValueError(fit.message)
    return max(abs(a@fit.x[:2]-y))


def resolved(b, c):
    rates = windows(b, c)
    take = bounds(rates, 'linear', N)[2].all(axis=1)
    pts, rates = c[take], rates[take]
    xy = coordinates(pts)
    for n, method in [(0, 'direct')] + [(n, m) for n in (N, 2*N) for m in METHODS]:
        values = rates
        narrow = compatible = ''
        if n:
            _, _, valid, ok = bounds(rates, method, n)
            narrow, compatible = valid.all(axis=1).sum(), ok.all(axis=1).sum()
            k = np.rint(n*transform(rates, method))
            values = transform(k/n, method, True)
        pred = axes(pts.d, values)
        ex, ey = [fit_axis(x, y) for x, y in zip(pred.T, xy.T)]
        yield dict(N=n, method=method, points=len(pts), narrow=narrow, compatible=compatible,
                   max_x_pt=ex, max_y_pt=ey)


def candidates(rate, n, method):
    lo, hi = n*transform(rate*np.array([1-2*TOL, 1+2*TOL]), method)
    return np.arange(int(np.ceil(lo)), int(np.floor(hi))+1)


def three_points(b, c):
    """Three uniquely determined differences suffice to test N=500 million."""
    points = {(p.d, p.epoch): p for p in c}
    pts = np.array([points[key] for key in [(15, 490), (13, 250), (15, 210)]]).view(np.recarray)
    y = coordinates(pts)[:, 1]
    rates = windows(b, pts)
    for m in METHODS:
        # The middle time within each window does not enter the difference.
        k = np.array([[candidates(row[i], N, m).item() for i in (0, 2, 3)] for row in rates])
        ler = transform(k/N, m, True)
        r = (ler[:, :2]/ler[:, 2:])**(2/(pts.d[:, None]+1))
        z = 5*(r[:, 0]-r[:, 1])
        weight = (z[1]-z[0])/(z[2]-z[0])
        if not 0 < weight < 1:
            raise ValueError('Expected the middle ordinate to lie between the anchors')
        gap = y[1] - ((1-weight)*y[0]+weight*y[2])
        for p, counts, pred, observed in zip(pts, k, z, y):
            yield dict(method=m, d=p.d, epoch=p.epoch, previous=counts[0], following=counts[1],
                       floor=counts[2], speed=pred, Y_pt=observed, gap_pt=gap, lower_bound_pt=abs(gap)/2)


def sequence(b, c, n, method, tol):
    """Choose one count per epoch, reusing it in both axes and adjacent differences."""
    choices, ratios, slots, floors = {}, {}, {}, {}
    size = 0
    for p in b:
        if p.d not in floors:
            floors[p.d] = candidates(p.floor, n, method).item()
        key = p.d, p.epoch
        k = candidates(p.ler, n, method)
        if not len(k):
            return 'infeasible', []
        choices[key] = k
        ratios[key] = (transform(k/n, method, True) /
                       transform(floors[p.d]/n, method, True))**(2/(p.d+1))
        slots[key] = slice(size, size+len(k))
        size += len(k)

    # One binary variable per candidate. Last four variables are the two
    # affine maps from PDF coordinates back to scaled predictions.
    unique = np.zeros((len(slots), size+4))
    for i, slot in enumerate(slots.values()):
        unique[i, slot] = 1
    xy = coordinates(c)
    a = np.zeros((2*len(c), size+4))
    allowance = np.zeros_like(a)
    base = np.zeros(len(a))
    for i, p in enumerate(c):
        for dt, factor in [(0, STEP[0]), (-10, 5*STEP[1]), (10, -5*STEP[1])]:
            key = p.d, p.epoch+dt
            j = 2*i+int(dt != 0)
            r = ratios[key]
            # Subtract the first candidate to keep coefficients small.
            a[j, slots[key]] = factor*(r-r[0])
            base[j] += factor*(r[0]-1)
        a[2*i, -4:-2] = [ORIGIN[0]-xy[i, 0], -1]
        a[2*i+1, -2:] = [ORIGIN[1]-xy[i, 1], -1]
        allowance[2*i, -4] = allowance[2*i+1, -2] = tol

    # |STEP*prediction - scale*(PDF-origin) - shift| <= scale*tol
    constraints = [LinearConstraint(unique, 1, 1)]
    for sign in (1, -1):
        constraints.append(LinearConstraint(1e4*(sign*a-allowance), -np.inf, -sign*1e4*base))
    result = milp(np.zeros(size+4), integrality=np.r_[np.ones(size), np.zeros(4)],
                  bounds=Bounds(np.r_[np.zeros(size), 0, -np.inf, 0, -np.inf],
                                np.r_[np.ones(size), np.full(4, np.inf)]),
                  constraints=constraints, options={'time_limit': 30})
    if not result.success:
        return ('infeasible' if result.status == 2 else 'unknown'), []
    selected = {key: k[np.argmax(result.x[slots[key]])] for key, k in choices.items()}
    # Recompute directly from integers, independent of solver tolerances.
    counts = np.array([[selected[p.d, p.epoch+t] for t in (-10, 0, 10)]
                       + [floors[p.d]] for p in c])
    pred = axes(c.d, transform(counts/n, method, True))
    scale, shift = result.x[-4::2], result.x[-3::2]
    if np.any(scale <= 0):
        raise ValueError('Nonpositive scale')
    error = ORIGIN+(STEP*pred-shift)/scale-xy
    if np.max(abs(error)) > tol+1e-9:
        raise ValueError('Selected integers do not reproduce the fitted coordinates')
    return 'feasible', [dict(N=n, method=method, tolerance_pt=tol, d=p.d, epoch=p.epoch,
                             previous=k[0], current=k[1], following=k[2], floor=k[3],
                             x_error_pt=e[0], y_error_pt=e[1]) for p, k, e in zip(c, counts, error)]


def extended(b, c):
    pts = c[(c.d >= 13) & (c.epoch >= 150) & (c.epoch <= 490)]
    inputs = b[(b.d >= 13) & (b.epoch >= 140) & (b.epoch <= 500)]
    if len(pts) != 70 or len(inputs) != 74:
        raise ValueError('Missing epochs in extended comparison')
    rows, examples = [], []
    for n in (N, 2*N):
        for method in METHODS:
            for tol in (.0001, .0002):
                status, selected = sequence(inputs, pts, n, method, tol)
                rows.append(dict(N=n, method=method, tolerance_pt=tol, points=len(pts), status=status))
                examples.extend(selected)
    return rows, examples


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    b, c = read(DATA, 'fig5b'), read(DATA, 'paired')
    write_csv(out/'cross_panel.csv', list(resolved(b, c)))
    write_csv(out/'cross_three.csv', list(three_points(b, c)))
    table, examples = extended(b, c)
    write_csv(out/'cross_extended.csv', table)
    if examples:
        write_csv(out/'cross_examples.csv', examples)
