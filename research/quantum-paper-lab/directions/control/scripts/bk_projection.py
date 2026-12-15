"""BK98 图2：解析曲面的连续投影与归档轮廓比较；仅Python标准库。"""
import argparse
import bisect
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results/braunstein-kimble-1998-20261213/outlines.csv"
S = math.exp(-2 * 1.15) + .01 / .99


def wigner(x, p, s):
    """式(8)分别卷积两相干峰及干涉项；积分为1，不读取图像。"""
    b = 1 + 2 * s
    peaks = sum(math.exp(-2 * (x*x + (p-y)**2) / b) for y in (-1.5, 1.5))
    fringe = 2 * math.exp((-2*(x*x+p*p)-9*s)/b) * math.cos(6*x/b)
    return (peaks-fringe) / (math.pi*b*(1-math.exp(-4.5)))


def golden(f, left, right, sign=1):
    """sign=1求极小，−1求极大。"""
    ratio = (math.sqrt(5)-1)/2
    c, d = right-ratio*(right-left), left+ratio*(right-left)
    fc, fd = sign*f(c), sign*f(d)
    while right-left > 1e-10:
        if fc < fd:
            right, d, fd = d, c, fc
            c = right-ratio*(right-left)
            fc = sign*f(c)
        else:
            left, c, fc = c, d, fd
            d = left+ratio*(right-left)
            fd = sign*f(d)
    return f((left+right)/2)


def envelope(u, s, factor=1, coarse=128):
    # x=(u+C p)/A；同时满足|x|≤1.5、|p|≤2.8。
    a, c = 470/3, 276/5.6
    lo = max(-2.8, (-1.5*a-u)/c)
    hi = min(2.8, (1.5*a-u)/c)
    if lo > hi:
        raise ValueError("投影列超出几何范围")
    def f(p):
        x = (u+c*p)/a
        return 573.5-23*x-(117/5.6)*p-1174*factor*wigner(x, p, s)
    ps = [lo+(hi-lo)*i/coarse for i in range(coarse+1)]
    ys = [f(p) for p in ps]
    candidates = [ys[0], ys[-1]]
    for i in range(1, coarse):
        for sign in (1, -1):
            if sign*ys[i] <= sign*ys[i-1] and sign*ys[i] <= sign*ys[i+1]:
                candidates.append(golden(f, ps[i-1], ps[i+1], sign))
    return min(candidates), max(candidates)


def read_archive(path=ARCHIVE):
    data = {}
    with path.open(newline="") as handle:
        for row in csv.DictReader(handle):
            if row["case"] in ("input", "quantum", "display_only"):
                key = (row["case"], row["edge"])
                data.setdefault(key, []).append(tuple(float(row[k]) for k in
                    ("offset_px", "paper_y", "calc_y", "paper_to_calc_px", "calc_to_paper_px")))
    for key, rows in data.items():
        rows.sort()
        if [r[0] for r in rows] != list(range(-360, 361)):
            raise ValueError(f"归档列异常: {key}")
    return data


def distances(source, target, segments=False):
    """x有序；横向距离大于已有最近距离即可停止，精确遍历所有可能候选。"""
    xs = [p[0] for p in target]
    result = []
    for x, y in source:
        k = min(bisect.bisect_left(xs, x), len(xs)-1)
        best = (x-xs[k])**2+(y-target[k][1])**2
        if segments:
            start = min(k, len(xs)-2)
            indices = (range(start, -1, -1), range(start+1, len(xs)-1))
        else:
            indices = (range(k, -1, -1), range(k+1, len(xs)))
        for direction in indices:
            for i in direction:
                if segments:
                    ax, ay = target[i]
                    bx, by = target[i+1]
                    dx = max(ax-x, 0, x-bx)
                    if dx*dx > best:
                        break
                    vx, vy = bx-ax, by-ay
                    t = max(0, min(1, ((x-ax)*vx+(y-ay)*vy)/(vx*vx+vy*vy)))
                    d2 = (x-ax-t*vx)**2+(y-ay-t*vy)**2
                else:
                    if (x-xs[i])**2 > best:
                        break
                    d2 = (x-xs[i])**2+(y-target[i][1])**2
                best = min(best, d2)
        result.append(math.sqrt(best))
    return result


def percentile(values, q=.95):
    values = sorted(values)
    t = q*(len(values)-1)
    i = int(t)
    return values[i]+(values[min(i+1, len(values)-1)]-values[i])*(t-i)


def stats(ds, points):
    i = max(range(len(ds)), key=ds.__getitem__)
    return dict(p95_px=percentile(ds), max_px=ds[i], max_at_offset=points[i][0],
                count_over_12=sum(d > 12 for d in ds),
                passed=percentile(ds) <= 6 and ds[i] <= 12)


def interpolate(points, subdivisions):
    return [(x+j/subdivisions, y+(points[i+1][1]-y)*j/subdivisions)
            for i, (x, y) in enumerate(points[:-1]) for j in range(subdivisions)] + [points[-1]]


def compare(paper, calc, segments):
    return {name: stats(distances(a, b, segments), a) for name, a, b in
            (("paper_to_sim", paper, calc), ("sim_to_paper", calc, paper))}


def run(output, archive=ARCHIVE, levels=(1, 2, 4, 8, 16, 32)):
    data = read_archive(archive)
    result = dict(archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
                  model=dict(s=S, b=1+2*S, eta_squared=.99, r=1.15),
                  archived_discrete={}, analytic_discrete={}, continuous_supplement={},
                  coarse_grid_max_delta_px={}, physical_success=False)
    curves = {}
    for case, s, factor in (("input", 0, 1), ("quantum", S, 1),
                            ("display_only", S, 1+2*S)):
        for n in levels:
            us = [-360+i/n for i in range(720*n+1)]
            curves[case, n] = [envelope(u, s, factor) for u in us]
        check = [envelope(u, s, factor, 256) for u in range(-360, 361)]
        result["coarse_grid_max_delta_px"][case] = max(
            abs(a-b) for xy, zw in zip(check, curves[case, 1]) for a, b in zip(xy, zw))
        for edge_index, edge in enumerate(("top", "bottom")):
            key = case+"_"+edge
            rows = data[case, edge]
            paper = [(r[0], r[1]) for r in rows]
            old = [(r[0], r[2]) for r in rows]
            original = compare(paper, old, False)
            original["max_distance_recalc_delta_px"] = max(
                abs(d-r[col]) for a, b, col in ((paper, old, 3), (old, paper, 4))
                for d, r in zip(distances(a, b), rows))
            original["over_12_offsets"] = {
                name: [p[0] for p, d in zip(a, distances(a, b)) if d > 12]
                for name, a, b in (("paper_to_sim", paper, old), ("sim_to_paper", old, paper))}
            result["archived_discrete"][key] = original
            result["analytic_discrete"][key] = compare(paper, [
                (u, xy[edge_index]) for u, xy in zip(range(-360, 361), curves[case, 1])], False)
            result["continuous_supplement"][key] = {}
            for n in levels:
                source = interpolate(paper, n)
                calc = [(-360+i/n, xy[edge_index]) for i, xy in enumerate(curves[case, n])]
                result["continuous_supplement"][key][str(n)] = compare(source, calc, True)
    result["continuous_last_level_max_change_px"] = {
        key: {d: abs(v[str(levels[-1])][d]["max_px"]-v[str(levels[-2])][d]["max_px"])
              for d in ("paper_to_sim", "sim_to_paper")}
        for key, v in result["continuous_supplement"].items()}
    result["centers"] = {case: dict(paper=target, calc=wigner(0, 0, s)*factor,
        delta=wigner(0, 0, s)*factor-target, integral=factor)
        for case, s, factor, target in (("input", 0, 1, -.636),
            ("quantum", S, 1, -.270), ("display_only", S, 1+2*S, -.270))}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+"\n")
    with output.with_name("comparison.csv").open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["comparison", "case_edge", "subdivisions", "direction",
                         "p95_px", "max_px", "max_at_offset", "count_over_12", "passed"])
        for category in ("archived_discrete", "analytic_discrete", "continuous_supplement"):
            for key, group in result[category].items():
                for n, values in (group.items() if category == "continuous_supplement" else [(1, group)]):
                    for direction in ("paper_to_sim", "sim_to_paper"):
                        v = values[direction]
                        writer.writerow([category, key, n, direction]+[
                            v[k] for k in ("p95_px", "max_px", "max_at_offset", "count_over_12", "passed")])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="指标JSON路径；同目录写comparison.csv")
    args = parser.parse_args()
    metrics = run(args.output)
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
