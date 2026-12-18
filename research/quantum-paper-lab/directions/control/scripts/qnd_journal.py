"""Read PRD Fig. 4 independently of the spectra, then compare amplitudes."""
import argparse
import csv
import json
import re
from collections import defaultdict
from math import cos, exp, hypot, log, log10, pi, sin, sqrt
from pathlib import Path

import qnd_optics as model
from qnd_dashed import LAYER, OLD, SOURCE, TOL

REFERENCE = OLD.parents[1] / "qnd-journal-20261219/reference.csv"
WINDOWS = [(372, 451, 15, 95), (474, 512, 178, 253),
           (510, 549, 202, 250), (551, 591, 148, 174)]
CURVES = ("fixed", "conv", "SQL", "si", "vo", "sv")
FIELDS = "code,col,row,half_width,half_height".split(",")


def bitmap(path):
    data = path.read_bytes()
    header = re.match(rb"P4(?:\s|#[^\n]*\n)+850\s+505(?:\r\n|\s)", data)
    if not header or len(data)-header.end() != 107*505:
        raise ValueError("expected raw P4 850x505")
    bits = data[header.end():]
    return {(x, y) for y in range(505) for x in range(850)
            if bits[y*107+x//8] & (128 >> (x % 8))}


def runs(values):
    spans = []
    for i in sorted(values):
        if not spans or i > spans[-1][1]+1:
            spans.append([i, i])
        else:
            spans[-1][1] = i
    return spans


def axes(ink):
    """Use labeled ticks, since three edges of the box extend past the ticks."""
    def locate(pixels, center, radius=4):
        found = runs(p for p in range(center-radius, center+radius+1) if p in pixels)
        if len(found) == 1:
            a, b = found[0]
            if b-a < 4:
                return (a+b)/2, (b-a+1)/2
        return None

    x_ticks = {x for x, y in ink if y == 426}
    y_ticks = {y for x, y in ink if x == 172}
    for code, marks, centers in [(10, x_ticks, [185, 830, 282, 410, 508, 605, 733]),
                                 (20, y_ticks, [12, 347, 62, 129, 180, 230, 297])]:
        for i, center in enumerate(centers):
            tick = locate(marks, center)
            if tick is None:
                if i < 2:
                    raise ValueError(f"unresolved endpoint near {center}")
                continue
            pos, width = tick
            yield ((code+i, pos, 0, width, 0) if code == 10 else
                   (code+i, 0, pos, 0, width))


def strokes(ink):
    """Isolated eight-connected dashes, allowing for diagonal rasterization."""
    todo = {(x, y) for x, y in ink if 350 <= x <= 610 and 0 <= y <= 280}
    while todo:
        stack = [todo.pop()]
        rows = defaultdict(list)
        while stack:
            x, y = stack.pop()
            rows[y].append(x)
            for i in range(x-1, x+2):
                for j in range(y-1, y+2):
                    if (i, j) in todo:
                        todo.remove((i, j))
                        stack.append((i, j))
        if 5 <= len(rows) <= 20:
            spans = [runs(rows[y]) for y in sorted(rows)]
            if all(len(r) == 1 and r[0][1]-r[0][0] < 7 for r in spans):
                yield [sum(r[0])/2 for r in spans], rows


def extract(ink):
    yield from axes(ink)
    dashes = list(strokes(ink))
    for index, (left, right, top, bottom) in enumerate(WINDOWS):
        direction = 1 if index < 2 else -1
        allowed = set()
        for centers, rows in dashes:
            u = [direction*c for c in centers]
            if u[-1] > u[0] and all(-.5 <= b-a <= 2 for a, b in zip(u, u[1:])):
                allowed.update((x, y) for y, xs in rows.items() for x in xs)
        for y in range(top, bottom+1):
            spans = runs(x for x in range(left, right+1) if (x, y) in ink)
            candidates = [(a, b) for a, b in spans if left < a <= b < right
                          and (a, y) in allowed]
            for a, b in spans:
                ok = len(candidates) == 1 and (a, b) == candidates[0]
                yield (0 if ok else -1-index, (a+b)/2, y, (b-a+1)/2, .5)

    # Read separated solid traces by rank. No spectrum or EPS lookup here.
    for start, end, low, high, codes in [(281, 305, 21, 90, (3, 2)),
                                         (281, 305, 301, 317, (4,)),
                                         (656, 680, 132, 156, (1,)),
                                         (655, 682, 292, 339, (5,))]:
        for x in range(start, end+1):
            spans = runs(y for y in range(low, high+1) if (x, y) in ink)
            clear = (len(spans) == len(codes)
                     and all(low < a and b < high and b-a < 9 for a, b in spans)
                     and all(c-b > 3 for (_, b), (c, _) in zip(spans, spans[1:])))
            if not spans:
                yield (-codes[0]-4, x, 0, 0, 0)
            for i, (a, b) in enumerate(spans):
                continuous = all(any((x+d, y) in ink for y in range(a-2, b+3))
                                 for d in (-2, -1, 1, 2))
                yield (codes[i] if clear and continuous else -codes[0]-4,
                       x, (a+b)/2, .5, (b-a+1)/2)


def amplitude(x, name, s=.1):
    if name == "SQL":
        return 1/x
    if name != "fixed":
        return model.fig4_curve(x, name, s=s)
    k = model.Kc(x, 1)
    angle = -pi/4
    # Project (-K,1) onto the two independent input quadratures.
    first = sqrt(s)*(sin(angle)-k*cos(angle))
    second = (cos(angle)+k*sin(angle))/sqrt(s)
    return hypot(first, second)/(sqrt(2*k)*x)


def ruler(records):
    marks = {code: (x+y, w+h) for code, x, y, w, h in records if code >= 10}
    result = {}
    for code, label, ticks in [(10, "x", (.2, .5, 1, 2, 5)), (20, "y", (5, 2, 1, .5, .2))]:
        a, b = marks[code][0], marks[code+1][0]
        offsets = {}
        for i, value in enumerate(ticks):
            if code+2+i in marks:
                pos = marks[code+2+i][0]
                offsets[value] = dict(pixel=pos, residual=pos-a-(1+(1 if label == "x" else -1)*log10(value))*(b-a)/2)
        err = max([1., marks[code][1], marks[code+1][1]] +
                  [abs(v["residual"])+.5 for v in offsets.values()])
        missing = [v for v in ticks if v not in offsets]
        if missing:
            err = max(err, 7.5)  # conservative fallback for an unreadable tick
        result[label] = dict(start=a, end=b, ticks=offsets, missing=missing, uncertainty_px=err)
    return result


def convert(scale, pixel, width, sign):
    span = scale["end"]-scale["start"]
    value = 10**(sign*(2*(pixel-scale["start"])/span-1))
    factor = 10**(2*(width+scale["uncertainty_px"])/span)
    return value, value/factor, value*factor


def bounds(name, lo, hi):
    if name != "fixed":
        # |d ln A / d ln x| <= 3 for the reference spectra.
        mid = amplitude(sqrt(lo*hi), name)
        factor = (hi/lo)**1.5
        return mid/factor, mid*factor
    terms = [(sqrt(k)-1/sqrt(k))**2 for k in (model.Kc(lo, 1), model.Kc(hi, 1))]
    if lo <= 1 <= hi:
        terms.append(0.)
    return (1-1e-13)*sqrt(.1+10.1*min(terms)/4)/hi, (1+1e-13)*sqrt(.1+10.1*max(terms)/4)/lo


def interpolate(points, x):
    for (a, u), (b, v) in zip(points, points[1:]):
        if a <= x <= b:
            return u*exp(log(v/u)*log(x/a)/log(b/a))
    raise ValueError("outside EPS path")


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def compare(records):
    scale = ruler(records)
    eps = defaultdict(list)
    for row in read(SOURCE):
        eps[row["curve"]].append((float(row["x"]), float(row["paper"])))
    a, b, c, d = json.loads(LAYER.read_text())["comparisons"]["R1_xy"]["parameters"][:4]
    for code, col, row, w, h in records:
        if code not in range(6):
            continue
        name = CURVES[code]
        x, xl, xh = convert(scale["x"], col, w, 1)
        y, yl, yh = convert(scale["y"], row, h, -1)
        value = amplitude(x, name)
        low, high = bounds(name, xl, xh)
        rlo, rhi = low/yh-1, high/yl-1
        path = eps[name]
        old = interpolate(path, x)
        ys = [interpolate(path, t) for t in (xl, xh)] + [v for t, v in path if xl<t<xh]
        locked = exp(c)*amplitude(exp((log(x)-a)/b), name, exp(-2))**d if code == 0 else ""
        yield dict(curve=name, col=float(col), row=float(row), x=x, paper=y, simulation=value,
                   delta=value-y, relative=value/y-1, tolerance=TOL, passed=abs(value/y-1)<=TOL,
                   x_low=xl, x_high=xh, paper_low=yl, paper_high=yh,
                   relative_low=rlo, relative_high=rhi, reliable_fail=rlo>TOL or rhi<-TOL,
                   eps=old, eps_relative=old/y-1, eps_compatible=min(ys)<=yh and max(ys)>=yl,
                   locked=locked, locked_relative=locked/y-1 if code == 0 else "")


def archive():
    groups = defaultdict(list)
    for r in read(OLD):
        fig, name = r["figure"], r["curve"]
        x, y = float(r["x"]), float(r["paper"])
        if fig == "4":
            value = amplitude(x, name)
        elif fig == "10":
            value = model.filters(x)[("xi1", "xi2", "d1", "d2").index(name)]
        elif fig == "12":
            value = model.universal(x)
        elif fig == "13":
            value = model.fig13_curve(x, float(name))
        elif fig == "14":
            value = 1/sqrt(x) if name == "SQL" else model.fig14_curve(x, float(name))
        else:
            raise ValueError(fig)
        group = fig+"_"+name if fig == "4" else fig
        groups[group].append(abs(value-y) if fig == "10" else abs(value/y-1))
    for r in read(SOURCE):
        name = r["curve"]
        groups["eps_"+name].append(abs(amplitude(float(r["x"]), name)/float(r["paper"])-1))
    for r in read(OLD.with_name("table.csv")):
        mu, p = model.minimum(r["mode"])
        groups["II_mu"].append(abs(mu-float(r["paper_mu"])))
        groups["II_p"].append(abs(p-float(r["paper_p"])))
    result = {}
    for key, errors in groups.items():
        tol = {"10": .02, "II_mu": .005, "II_p": .05}.get(key, TOL)
        result[key] = dict(total=len(errors), passed=sum(e<=tol for e in errors),
                           max_error=max(errors), tolerance=tol)
    return result


def run(output, pbm=None, reference=REFERENCE):
    output.parent.mkdir(parents=True, exist_ok=True)
    if pbm:
        records = list(extract(bitmap(pbm)))
        ruler(records)
        with output.with_name("reference.csv").open("w", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(FIELDS)
            writer.writerows(records)
    else:
        records = [(int(r["code"]), *(float(r[k]) for k in FIELDS[1:]))
                   for r in read(reference)]
    rows = list(compare(records))
    if not rows:
        raise ValueError("no readable samples")
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    stats = {}
    for curve in CURVES:
        sample = [r for r in rows if r["curve"] == curve]
        failures = [r for r in sample if r["reliable_fail"]]
        stats[curve] = dict(total=len(sample), passed=sum(r["passed"] for r in sample),
                            max_relative=max((abs(r["relative"]) for r in sample), default=None),
                            reliable_fail=len(failures),
                            reliable_fail_x=sorted(r["x"] for r in failures),
                            eps_compatible=sum(r["eps_compatible"] for r in sample))
    report = dict(axes=ruler(records), journal=stats, archive=archive(),
                  rejected_spans=sum(r[0]<0 for r in records), paper_reproduced=False)
    output.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pbm", type=Path)
    args = parser.parse_args()
    run(args.output, args.pbm)
