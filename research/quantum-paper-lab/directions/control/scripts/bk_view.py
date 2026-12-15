"""BK98图2：单特征显示标定与留出轮廓；不改变归一Wigner。"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from bk_projection import (ARCHIVE, S, distances, envelope,
                           read_archive, stats, wigner)
from bk_scale import w_bounds

A, C, D, ZERO = 470/3, 276/5.6, 117/5.6, 573.5


def calibrate(s, target):
    """只读取中心下缘；factor是像素/W系数比，不乘物理态。"""
    lo, hi = 0.0, 4000.0
    def bottom(k):
        return envelope(0, s, k/1174)[1]
    if not bottom(lo) <= target <= bottom(hi):
        raise ValueError("中心特征无正标尺根")
    for _ in range(48):
        mid = (lo+hi)/2
        if bottom(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def necessary_interval(data, case, s):
    """矩形外包：包含条件及中心反向可达条件，均只作必要条件。"""
    low, high = 0.0, math.inf
    for ix in range(31):
        x0 = -1.5+ix*.1
        for ip in range(57):
            p = -2.8+ip*.1
            # Use only integer columns required by the discrete test.
            u = round(A*x0-C*p)
            x = (u+C*p)/A
            if abs(x) > 1.5 or not -360 <= u <= 360:
                continue
            left, right = max(0, math.floor(u-12)+360), min(720, math.ceil(u+12)+360)
            ymin = min(r[1] for r in data[case, "top"][left:right+1])-12
            ymax = max(r[1] for r in data[case, "bottom"][left:right+1])+12
            t, w = ZERO-23*x-D*p, wigner(x, p, s)
            if w == 0:
                if not ymin <= t <= ymax:
                    raise ValueError("固定点无可行标尺")
            else:
                ends = sorted(((t-ymin)/w, (t-ymax)/w))
                low, high = max(low, ends[0]), min(high, ends[1])
    fixed = [low, high]
    # 图的中心下缘必须在模拟±12列中有点至少到达target−12。
    target = data[case, "bottom"][360][1]-12
    candidates = []
    for iu in range(24):
        ul, uh = -12+iu, -11+iu
        for ip in range(560):
            pl, ph = -2.8+ip*.01, -2.8+(ip+1)*.01
            xl, xh = max(-1.5, (ul+C*pl)/A), min(1.5, (uh+C*ph)/A)
            if xl > xh:
                continue
            wl, _ = w_bounds(xl, xh, pl, ph, s)
            tmax = ZERO-23*xl-D*pl
            # v <= tmax-k*wl; intersect with fixed interval.
            bl, bh = low, high
            if wl < 0:
                bl = max(bl, (target-tmax)/(-wl))
            elif wl > 0:
                bh = min(bh, (tmax-target)/wl)
            elif tmax < target:
                continue
            if bl <= bh:
                candidates.append((bl, bh))
    if not candidates:
        return dict(fixed_points=fixed, interval=None)
    return dict(fixed_points=fixed,
                interval=[min(a for a, _ in candidates), max(b for _, b in candidates)],
                note="必要外包区间，非充分条件；1e-12 W外扩，浮点实现非形式化证明")


def score(paper, calc, omit_anchor=False):
    result = {}
    for name, source, target in (("paper_to_sim", paper, calc),
                                 ("sim_to_paper", calc, paper)):
        source = [p for p in source if not (omit_anchor and p[0] == 0)]
        result[name] = dict(stats(distances(source, target), source), n=len(source))
    return result


def build():
    data = read_archive()
    ticks = Path(__file__).resolve().parents[1]/"results/bk-view-20261216/ticks.json"
    scales = {key: panel["scale"] for key, panel in json.loads(ticks.read_text())["panels"].items()}
    result = dict(physical_success=False, display_only=True,
                  independent_tick_calibration=scales,
                  tick_ratio=scales["quantum"]/scales["input"],
                  archive_sha256=hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),
                  model=dict(alpha_imag=1.5, phase_pi=1, eta_squared=.99, r=1.15,
                             s=S, integral_input=1, integral_output=1),
                  tolerance=dict(p95_px=6, max_px=12, physical_center=.01),
                  projection=dict(zero=ZERO, x_u=A, p_u=-C, x_v=-23, p_v=-D),
                  panels={}, rows=[])
    for case, s, paper_center in (("input", 0, -.636), ("quantum", S, -.270)):
        anchor = data[case, "bottom"][360][1]
        k = calibrate(s, anchor)
        curve = [envelope(u, s, k/1174) for u in range(-360, 361)]
        check = [envelope(u, s, k/1174, 256) for u in range(-360, 361)]
        panel = dict(scale_px_per_W=k, scale_over_reference=k/1174,
                     anchor=dict(u=0, edge="bottom", paper_px=anchor,
                                 predicted_px=curve[360][1]),
                     necessary_scale=necessary_interval(data, case, s),
                     coarse_max_delta_px=max(abs(a-b) for xy, zw in zip(curve, check)
                                             for a, b in zip(xy, zw)),
                     full={}, heldout={}, original={}, fixed_reference={}, tick_prediction={},
                     center=dict(paper_estimate=paper_center, this=wigner(0, 0, s),
                                 delta=wigner(0, 0, s)-paper_center))
        tick_curve = [envelope(u, s, scales[case]/1174) for u in range(-360,361)]
        for j, edge in enumerate(("top", "bottom")):
            archived = data[case, edge]
            paper = [(r[0], r[1]) for r in archived]
            calc = [(u, xy[j]) for u, xy in zip(range(-360, 361), curve)]
            by_ticks = [(u, xy[j]) for u, xy in zip(range(-360, 361), tick_curve)]
            panel["tick_prediction"][edge] = score(paper, by_ticks)
            panel["full"][edge] = score(paper, calc)
            panel["heldout"][edge] = score(paper, calc, edge == "bottom")
            panel["original"][edge] = score(paper, [(r[0], r[2]) for r in archived])
            fixed = [(u, envelope(u, s)[j]) for u in range(-360, 361)]
            panel["fixed_reference"][edge] = score(paper, fixed)
            for (u, y), (_, py), (_, yt) in zip(calc, paper, by_ticks):
                result["rows"].append([case, edge, u, py, y, y-py, yt, yt-py,
                                       "calibration" if edge == "bottom" and u == 0 else "heldout"])
        panel["heldout_passed"] = all(v["passed"] for g in panel["heldout"].values() for v in g.values())
        result["panels"][case] = panel
    ki, ko = (result["panels"][c]["scale_px_per_W"] for c in ("input", "quantum"))
    il, ih = result["panels"]["input"]["necessary_scale"]["interval"]
    ol, oh = result["panels"]["quantum"]["necessary_scale"]["interval"]
    result["output_over_input_scale"] = ko/ki
    result["necessary_output_over_input_interval"] = [ol/ih, oh/il]
    return result


def run(output):
    metrics = build()
    rows = metrics.pop("rows")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    with output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["case", "edge", "u", "paper_px", "this_px", "delta_px", "tick_px", "tick_delta_px", "role"])
        writer.writerows(rows)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    m = run(args.output)
    print(json.dumps({k: m[k] for k in ("physical_success", "output_over_input_scale",
                                      "necessary_output_over_input_interval")}, ensure_ascii=False))
