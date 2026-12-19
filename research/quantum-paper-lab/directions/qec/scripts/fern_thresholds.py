"""Fern 等 quant-ph/0409084v2 的广义 Shor 与七位 CSS 码，按级联终点求临界值。"""
import argparse
import csv
import json
from decimal import Decimal as D, ROUND_DOWN, ROUND_HALF_EVEN, localcontext
from math import comb
from pathlib import Path

from fern_shor_channel import bloch, from_bloch, recursion

BASE = Path(__file__).resolve().parents[1] / "results/fern-precision-20261218/comparison.csv"
U, TOL = D("1e-6"), D("1e-12")
CODES = {"25x": (5, 0), "25z": (5, 2), "15x": (3, 0), "15z": (3, 2)}


def majority(n, t):
    """从轴分量得到错误概率，用二项分布计算奇数多数恢复后的轴分量。"""
    p = (1-t)/2
    return 1-2*sum(comb(n, j)*p**j*(1-p)**(n-j) for j in range(n//2+1, n+1))


def shor(t, m, axis):
    """依次应用 m 位的位翻转恢复和 5 位的相位翻转恢复。"""
    return majority(5, t**m) if axis == 0 else majority(m, t)**5


def g(a, b=0, c=0, d=0):
    """计算七位 CSS 码的一个分量，后两项为零时得到 VI.A.1 的平面映射。"""
    return a**3*(7-3*a**4-21*(b**4+c**4+d**4))/4 + 63*a*(b*c*d)**2/2


def signed(v):
    """按 XI、XX、XY、XZ 的排列更新整行，只有 XY 前带负号。"""
    return tuple(s*g(*(v[i:]+v[:i])) for i, s in enumerate((1, 1, -1, 1)))


def sin_cos(t):
    """在绝对值不超过 0.6 弧度的范围内独立计算正弦、余弦。"""
    s, c, ds, dc = t, D(1), t, D(1)
    for j in range(2, 62, 2):
        ds *= -t*t/(j*(j+1))
        dc *= -t*t/(j*(j-1))
        s, c = s+ds, c+dc
    return s, c


def converge(v, step, index, tol=TOL):
    """所有分量都到达指定端点才返回结果，超过预算抛错。"""
    for level in range(1, 241):
        v = step(v)
        if max(map(abs, v)) <= tol:
            return 0, level
        if max(abs(t-int(i == index)) for i, t in enumerate(v)) <= tol:
            return 1, level
    raise ArithmeticError(("unresolved trajectory", v))


def trajectory(key, t):
    """从轴分量、圆周高度或旋转角直接判断最终去向。"""
    if key in CODES:
        return converge((t,), lambda v: (shor(v[0], *CODES[key]),), 0)
    if key == "x":
        start = D(0), t
    elif key == "b":
        start = (1-t*t).sqrt(), t
    elif key == "theta":
        start = sin_cos(t)
    else:
        raise ValueError(key)
    return converge(start, lambda v: (g(*v), g(*v[::-1])), 1)


def pauli(v, m, indices):
    """逐级传播四种 Pauli 联合概率，判断选定的轴是否到达终点。"""
    channel = from_bloch(v)
    for level in range(1, 241):
        channel = recursion(channel, m, 5)
        values = bloch(channel)
        ends = tuple(round(values[i]) for i in indices)
        if all(e in (0, 1) and abs(values[i]-e) <= 1e-12 for i, e in zip(indices, ends)):
            return ends, level, values
    raise ArithmeticError("Pauli recursion did not settle")


def bracket(run, lo, hi, high=1):
    """用两个终点不同的输入二分 50 次，保留最后两端和所需级数。"""
    lo, hi = D(lo), D(hi)
    left, right = run(lo), run(hi)
    if (left[0], right[0]) != (1-high, high):
        raise ArithmeticError("wrong endpoint order")
    for _ in range(50):
        mid = (lo+hi)/2
        result = run(mid)
        if result[0] == high:
            hi, right = mid, result
        else:
            lo, left = mid, result
    return dict(low=lo, high=hi, low_end=left[0], high_end=right[0],
                low_level=left[1], high_level=right[1], midpoint=(lo+hi)/2)


def adjacent(key, p):
    """记录印数和相邻两点的去向，另用完整 Pauli 分布或负角核对。"""
    rows = []
    for offset in (-1, 0, 1):
        t = p+offset*U
        end, level = trajectory(key, t)
        if offset and end != int((offset > 0) != (key == "theta")):
            raise ArithmeticError((key, offset))
        check = other_level = ""
        if key in CODES:
            m, axis = CODES[key]
            v = [1., 1., 1.]
            v[axis] = v[1] = float(t)
            ends, other_level, _ = pauli(v, m, [axis])
            check = ends[0]
        elif key == "theta":
            check, other_level = trajectory(key, -t)
        if check != "" and check != end:
            raise ArithmeticError((key, t, end, check))
        rows.append(dict(metric=key, offset=offset, input=t, endpoint=end, level=level,
                         pauli_or_negative_theta=check, check_level=other_level))
    return rows


def css(x, e, c):
    """从正文给出的等幅扰动初态出发，迭代至首分量到 1 或全行到零。"""
    return converge((x+c*e**4, e, e, e), signed, 0)


def coefficient(x, k):
    """从不动点和导数求三项等幅扰动的四阶系数。"""
    return 63*x**3/(4*k)


def evaluate():
    """计算各阈值与四阶系数，对照正文和旧记录，保留两种精度下的差值。"""
    with localcontext() as ctx:
        ctx.prec = 80
        with BASE.open(encoding="utf8") as f:
            ref = {r["metric"]: r for r in csv.DictReader(f)}
        paper = {key: D(r["paper"]) for key, r in ref.items()}
        if set(paper) != set(CODES) | {"x", "k", "C", "b", "theta"}:
            raise ValueError("unexpected benchmark")
        brackets, neighbors = {}, []
        for key in (*CODES, "x", "b", "theta"):
            limits = {"b": (".88", "1"), "theta": (".1", ".6", 0)}.get(key, (".5", ".99"))
            brackets[key] = bracket(lambda t: trajectory(key, t), *limits)
            neighbors.extend(adjacent(key, paper[key]))
        value = {key: r["midpoint"] for key, r in brackets.items()}
        x = ((D(57).sqrt()-3)/6).sqrt()
        h = D("1e-15")
        value["k"] = (g(x+h)-g(x-h))/(2*h)
        k = 7*(1-x*x)
        value["C"] = coefficient(x, k)
        xp, kp = paper["x"], paper["k"]
        back = coefficient(xp, kp)
        propagated = [coefficient(xp-U/2, kp+U), coefficient(xp+U, kp-U/2)]
        sweeps = []
        for j in range(3, 7):
            e = D(10)**(-j)
            r = bracket(lambda c: css(x, e, c), 0, 10)
            sweeps.append(dict(epsilon=e, **r, delta=r["midpoint"]-value["C"]))
        examples = []
        for e in [r["epsilon"] for r in sweeps]+[D(".3")]:
            end, level = css(x, e, 7)
            examples.append(dict(epsilon=e, level=level, endpoint=end, norm2=(x+7*e**4)**2+3*e*e))
        equal = {}
        for m in (3, 5):
            ends, level, axes = pauli((.88,)*3, m, [0, 1, 2])
            equal[m*5] = dict(endpoint=ends, level=level, bloch=axes,
                              threshold=max(value[f"{m*5}{i}"] for i in "xz"))
        rows = []
        for key, p in paper.items():
            v = value[key]
            unit = D(1).scaleb(p.as_tuple().exponent)
            old = ref[key]
            # A display check only. No printed decimals enter the evolution.
            display_input = back if key == "C" else v
            mode = ROUND_HALF_EVEN if key in ("b", "theta") else ROUND_DOWN
            display = display_input.quantize(unit, rounding=mode)
            rows.append(dict(metric=key, paper=p, value=v, delta=v-p, step=unit,
                             legacy_half=abs(v-p) <= unit/2, raw_one=abs(v-p) < unit,
                             old_delta=v-D(old["value"]), display_input=display_input,
                             display_delta=display_input-p, display=display,
                             within_precision=-unit/2 <= display_input-p < unit))
        errors = [abs(r["delta"]) for r in sweeps]
        tests = dict(same_values=all(abs(r["old_delta"]) < TOL for r in rows),
                     stable_legacy=all(str(r["legacy_half"]) == ref[r["metric"]]["passed"] for r in rows),
                     all_direct=all(r["within_precision"] for r in rows if r["metric"] != "C"),
                     version_display=all(r["display"] == r["paper"] for r in rows),
                     coefficient_print=abs(back-paper["C"]) < D("1e-5"),
                     propagation=propagated[0] <= value["C"] <= propagated[1],
                     convergence=all(a > b for a, b in zip(errors, errors[1:])) and errors[-1] < D("1e-9"),
                     c7=all(r["endpoint"] == 1 for r in examples),
                     derivative=abs(value["k"]-k) < D("1e-20"),
                     same_root=brackets["x"]["low"] < x < brackets["x"]["high"],
                     same_circle=abs(sin_cos(value["theta"])[1]-value["b"]) < TOL,
                     equal_axes=equal[15]["threshold"] < D(".88") < equal[25]["threshold"]
                     and equal[15]["endpoint"] == (1, 1, 1) and equal[25]["endpoint"] == (0, 0, 1))
        return dict(comparison=rows, brackets=brackets, neighbors=neighbors, sweeps=sweeps,
                    c7=examples, equal_axes=equal, x=x, derivative=k, propagated_C=propagated,
                    tests=tests, passed=all(tests.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    path = parser.parse_args().output
    data = evaluate()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, default=str, indent=2)+"\n", encoding="utf8")
    for key in ("comparison", "neighbors", "sweeps"):
        with path.with_name(key+".csv").open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, data[key][0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(data[key])
    if not data["passed"]:
        raise SystemExit(data["tests"])
