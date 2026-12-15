"""BK98图2共同显示标尺：固定点包含与解析区间必要条件。"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from bk_projection import ARCHIVE, S, envelope, read_archive, wigner

A, C, D = 470/3, 276/5.6, 117/5.6
EPS = 1e-9


def feasible(lower, upper):
    """z>=a*k+b、z<=c*k+d；消去z，k>=0。"""
    lo, hi = 0.0, math.inf
    for a, b in lower:
        for c, d in upper:
            slope, rhs = a-c, d-b
            if slope == 0:
                if rhs < -EPS:
                    return None
            elif slope > 0:
                hi = min(hi, (rhs+EPS)/slope)
            else:
                lo = max(lo, (rhs+EPS)/slope)
    return (lo, hi) if lo <= hi else None


def square_bounds(lo, hi):
    return (0 if lo <= 0 <= hi else min(lo*lo, hi*hi),
            max(lo*lo, hi*hi))


def cos_bounds(lo, hi):
    values = [math.cos(lo), math.cos(hi)]
    values += [(-1)**n for n in range(math.ceil(lo/math.pi),
                                     math.floor(hi/math.pi)+1)]
    return min(values), max(values)


def w_bounds(xl, xh, pl, ph, s):
    """矩形上闭式各项的解析界，外扩1e-12吸收浮点舍入。"""
    b = 1+2*s
    x2l, x2h = square_bounds(xl, xh)
    p2l, p2h = square_bounds(pl, ph)
    peak_lo = peak_hi = 0.0
    for center in (-1.5, 1.5):
        ql, qh = square_bounds(pl-center, ph-center)
        peak_lo += math.exp(-2*(x2h+qh)/b)
        peak_hi += math.exp(-2*(x2l+ql)/b)
    el = 2*math.exp((-2*(x2h+p2h)-9*s)/b)
    eh = 2*math.exp((-2*(x2l+p2l)-9*s)/b)
    cl, ch = cos_bounds(6*xl/b, 6*xh/b)
    products = [e*c for e in (el, eh) for c in (cl, ch)]
    norm = math.pi*b*(1-math.exp(-4.5))
    return ((peak_lo-max(products))/norm-1e-12,
            (peak_hi-min(products))/norm+1e-12)


def fixed_constraints(data):
    lower, upper = [], []
    for case, s in (("input", 0), ("quantum", S)):
        top, bottom = data[case, "top"], data[case, "bottom"]
        for ix in range(31):
            x = -1.5+ix*.1
            for ip in range(57):
                p = -2.8+ip*.1
                u = A*x-C*p
                if not -360 <= u <= 360:
                    continue
                # Include segments touching the horizontal window: conservative relaxation.
                left = max(0, math.floor(u-12)+360)
                right = min(720, math.ceil(u+12)+360)
                yl = min(r[1] for r in top[left:right+1])-12
                yh = max(r[1] for r in bottom[left:right+1])+12
                t = -23*x-D*p
                w = wigner(x, p, s)
                lower.append((w, yl-t))
                upper.append((w, yh-t))
    return lower, upper


def reverse_valley(scale_range, upper, target, nu=24, np=560):
    """原图u=0谷底必须由±12列内某一点达到target−12。
    每个矩形用v上界，全部矩形都不可行才严格排除。
    x约束被放宽到外接矩形，只会增加可行性。
    """
    possible, best_hi = 0, -math.inf
    for iu in range(nu):
        ul, uh = -12+24*iu/nu, -12+24*(iu+1)/nu
        for ip in range(np):
            pl, ph = -2.8+5.6*ip/np, -2.8+5.6*(ip+1)/np
            xl, xh = max(-1.5, (ul+C*pl)/A), min(1.5, (uh+C*ph)/A)
            if xl > xh:
                continue
            wl, _ = w_bounds(xl, xh, pl, ph, S)
            thi = -23*xl-D*pl
            # z + thi - k*wl >= target-12.
            extra = feasible([(wl, target-12-thi)], upper)
            if extra and scale_range and max(extra[0], scale_range[0]) <= min(extra[1], scale_range[1]):
                possible += 1
            # Upper bound over original fixed-point feasible set:
            # z<=a*k+b, hence v<=min_a[(a-wl)k+b+thi].
            # Simpler independent endpoint bound remains conservative.
            kr = scale_range
            if kr and math.isfinite(kr[1]):
                bound = min(max((a-wl)*kr[0], (a-wl)*kr[1])+b+thi
                            for a, b in upper)
                best_hi = max(best_hi, bound)
    return dict(possible_boxes=possible, boxes=nu*np,
                conservative_sim_valley_y_upper=best_hi,
                paper_valley_y=target, required_y_min=target-12,
                gap_px=target-12-best_hi)


def build():
    data = read_archive()
    lower, upper = fixed_constraints(data)
    scale_range = feasible(lower, upper)
    if scale_range is None:
        reverse = None
        verdict = "excluded_by_fixed_points"
    else:
        target = data["quantum", "bottom"][360][1]
        reverse = reverse_valley(scale_range, upper, target)
        verdict = "excluded" if reverse["possible_boxes"] == 0 else "unresolved"
    reference = []
    for case, s in (("input", 0), ("quantum", S)):
        for u in range(-360, 361):
            top, bottom = envelope(u, s)
            for edge, calc in (("top", top), ("bottom", bottom)):
                paper = data[case, edge][u+360][1]
                reference.append(dict(case=case, u=u, edge=edge,
                                      paper=paper, this=calc, delta=calc-paper))
    return dict(verdict=verdict, physical_success=False,
                archive_sha256=hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),
                model=dict(s=S, r=1.15, eta_squared=.99, integral=1),
                display_only=True, fixed_lower_constraints=len(lower),
                fixed_upper_constraints=len(upper),
                necessary_k_interval=scale_range, reverse_valley=reverse,
                reference_scale=1174, reference_zero=573.5,
                reference_rows=reference,
                bound_note="解析外包界，不声称近似包络的双边误差；1e-12 W外扩及1e-9像素约束松弛。")


def run(output):
    metrics = build()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2,
                                 allow_nan=False)+"\n", encoding="utf-8")
    with output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["case", "u", "edge", "paper_px", "this_px", "delta_px"])
        for row in metrics["reference_rows"]:
            writer.writerow([row[k] for k in ("case", "u", "edge", "paper", "this", "delta")])
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    print(json.dumps(run(parser.parse_args().output), ensure_ascii=False, indent=2))
