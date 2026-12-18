"""按归档的图6及501点本地折线，计算g²=1穿越和有符号面积。"""

import argparse, csv, json
from pathlib import Path
import sys
from bisect import bisect_right

sys.path.insert(0, str(Path(__file__).resolve().parent))
from read_birnbaum_delay import HALF

BASE = Path(__file__).resolve().parents[1] / "results" / "birnbaum-delay-20261216"


def read_curve(path):
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 501:
        raise ValueError(f"预期501点，实际{len(rows)}")
    t = [float(r["ns"]) for r in rows]
    key = "g2" if "g2" in rows[0] else "computed"
    y = [float(r[key]) for r in rows]
    if t != [2.0 * i for i in range(501)]:
        raise ValueError("时间轴须为固定0–1000 ns、步长2 ns")
    return t, y


def crossings(t, y):
    out = []
    i = 0
    while i < len(y) - 1:
        if y[i] == 1:
            j = i
            while j + 1 < len(y) and y[j + 1] == 1:
                j += 1
            before = y[i - 1] if i else None
            after = y[j + 1] if j + 1 < len(y) else None
            if before is not None and after is not None and before < 1 < after:
                out.append(
                    {"direction": "上穿", "time_ns": t[i], "plateau_ns": [t[i], t[j]]}
                )
            elif before is not None and after is not None and before > 1 > after:
                out.append(
                    {"direction": "下穿", "time_ns": t[i], "plateau_ns": [t[i], t[j]]}
                )
            i = j + 1
            continue
        if (y[i] < 1 < y[i + 1]) or (y[i] > 1 > y[i + 1]):
            f = (1 - y[i]) / (y[i + 1] - y[i])
            out.append(
                {
                    "direction": "上穿" if y[i] < y[i + 1] else "下穿",
                    "time_ns": t[i] + f * (t[i + 1] - t[i]),
                    "bracket_ns": [t[i], t[i + 1]],
                }
            )
        i += 1
    return out


def integral(t, y, start, end):
    pts = (
        [(start, interp(t, y, start))]
        + [(x, v) for x, v in zip(t, y) if start < x < end]
        + [(end, interp(t, y, end))]
    )
    pos = neg = 0.0
    for (a, va), (b, vb) in zip(pts, pts[1:]):
        u, v = va - 1, vb - 1
        dt = b - a
        if u * v < 0:
            d = dt * abs(u) / (abs(u) + abs(v))
            if u > 0:
                pos += 0.5 * abs(u) * d
                neg += 0.5 * abs(v) * (dt - d)
            else:
                neg += 0.5 * abs(u) * d
                pos += 0.5 * abs(v) * (dt - d)
        elif u >= 0 and v >= 0:
            pos += 0.5 * (u + v) * dt
        elif u <= 0 and v <= 0:
            neg += 0.5 * (-u - v) * dt
    return {"正面积_ns": pos, "负面积_ns": neg, "净面积_ns": pos - neg}


def interp(t, y, x):
    if x <= t[0]:
        return y[0]
    if x >= t[-1]:
        return y[-1]
    i = bisect_right(t, x) - 1
    return y[i] + (y[i + 1] - y[i]) * (x - t[i]) / (t[i + 1] - t[i])


def summarize(t, y):
    xs = crossings(t, y)
    bounds = [0.0] + [x["time_ns"] for x in xs] + [1000.0]
    spans = []
    for a, b in zip(bounds, bounds[1:]):
        mid = (a + b) / 2
        vals = [interp(t, y, a), interp(t, y, b)] + [
            v for x, v in zip(t, y) if a < x < b
        ]
        ym = interp(t, y, mid)
        spans.append(
            {
                "起止_ns": [a, b],
                "持续_ns": b - a,
                "相对1": "正" if ym > 1 else "负" if ym < 1 else "平台",
                "极值": {"最大": max(vals), "最小": min(vals)},
                "面积": integral(t, y, a, b),
            }
        )
    first = next((x["time_ns"] for x in xs if x["direction"] == "上穿"), None)
    first_area = integral(t, y, 0, first) if first is not None else None
    rise = lambda z: next(
        (c["time_ns"] for c in crossings(t, z) if c["direction"] == "上穿"), None
    )
    lo, hi = rise([v + HALF for v in y]), rise([v - HALF for v in y])
    # The bound must include the movement of the first crossing.
    first_limits = None
    if lo is not None and hi is not None:
        first_limits = [
            integral(t, [v + HALF for v in y], 0, lo)["负面积_ns"],
            integral(t, [v - HALF for v in y], 0, hi)["负面积_ns"],
        ]
    all_ext = {
        "最大": max(y),
        "最大时刻_ns": t[y.index(max(y))],
        "最小": min(y),
        "最小时刻_ns": t[y.index(min(y))],
    }
    area_bounds = {"负面积_ns": first_limits}
    full_area = integral(t, y, 0, 1000)
    full_err = HALF * 1000
    full_bounds = {
        "正面积_ns": [
            max(0, full_area["正面积_ns"] - full_err),
            full_area["正面积_ns"] + full_err,
        ],
        "负面积_ns": [
            max(0, full_area["负面积_ns"] - full_err),
            full_area["负面积_ns"] + full_err,
        ],
        "净面积_ns": [
            full_area["净面积_ns"] - full_err,
            full_area["净面积_ns"] + full_err,
        ],
        "保守误差界_ns": full_err,
    }
    return {
        "上/下穿": xs,
        "各段": spans,
        "全程极值": all_ext,
        "全程面积": full_area,
        "全程面积半线宽界": full_bounds,
        "首个反聚束段_ns": first,
        "首段面积": first_area,
        "首次上穿半线宽时间界_ns": [lo, hi],
        "首段面积半线宽界": area_bounds,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--reference", type=Path, default=BASE / "reference.csv")
    ap.add_argument("--local", type=Path, default=BASE / "comparison.csv")
    a = ap.parse_args()
    rt, ry = read_curve(a.reference)
    lt, ly = read_curve(a.local)
    if rt != lt:
        raise ValueError("归档与本地时间轴不一致")
    data = {
        "来源": {
            "原图折线": "birnbaum-delay-20261216/reference.csv",
            "本地折线": "birnbaum-delay-20261216/comparison.csv",
            "半线宽_g2": HALF,
        },
        "规则": "固定时间轴；逐段线性；交点相邻点插值；不加背景、不移动曲线；原点判据不变",
        "图6": summarize(rt, ry),
        "本地501点": summarize(lt, ly),
    }
    data["本地减原图"] = {
        key: data["本地501点"]["全程面积"][key] - value
        for key, value in data["图6"]["全程面积"].items()
    }
    data["本地减原图"]["上穿时间_ns"] = (
        data["本地501点"]["首个反聚束段_ns"] - data["图6"]["首个反聚束段_ns"]
    )
    data["本地减正文约80_ns"] = data["本地501点"]["首个反聚束段_ns"] - 80
    data["逐点通过数"] = sum(abs(a - b) <= HALF for a, b in zip(ry, ly, strict=True))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with a.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["曲线", "ns", "g2", "相对1"])
        for label, ts, ys in (("图6", rt, ry), ("本地", lt, ly)):
            w.writerows(
                (label, x, v, "正" if v > 1 else "负" if v < 1 else "平台")
                for x, v in zip(ts, ys)
            )


if __name__ == "__main__":
    main()
