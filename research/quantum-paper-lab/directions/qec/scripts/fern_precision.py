"""Fern et al. quant-ph/0409084v2, pp. 6, 9–10."""
import argparse
import csv
import json
from decimal import Decimal as D, localcontext, ROUND_FLOOR, ROUND_HALF_EVEN, ROUND_CEILING
from pathlib import Path

PRINT = dict(zip("25x 25z 15x 15z x k C b theta".split(), map(D,
    ".916208 .645611 .794438 .850432 .870807 1.691859 6.14726 .927334 .383572".split())))
TOL = D("1e-12")


def bisect(above, left="0", right="1"):
    lo, hi = D(left), D(right)
    for _ in range(180):
        mid = (lo+hi)/2
        if above(mid):
            hi = mid
        else:
            lo = mid
    return (lo+hi)/2


def majority(n, t):
    return (3*t-t**3)/2 if n == 3 else (15*t-10*t**3+3*t**5)/8


def axis(f):
    x = bisect(lambda t: f(t) > t)
    for end in (0, 1):
        t = x + (2*end-1)*D("1e-6")
        for _ in range(120):
            t = f(t)
            if abs(t-end) <= TOL:
                break
        else:
            raise ArithmeticError((x, end))
    return x


def g(a, b):
    return a**3*(7-3*a**4-21*b**4)/4


def disk(b, levels=120):
    a = (1-b*b).sqrt()
    for _ in range(levels):
        a, b = g(a, b), g(b, a)
    return a, b


def angle(b):
    t = (1-b*b).sqrt()/b
    return sum((-1)**j*t**(2*j+1)/(2*j+1) for j in range(100))


def derived(x, k=None):
    if k is None:
        k = 21*(x*x-x**6)/4
    return k, 63*x**3/(4*k)


def row(x, e, levels=120):
    # Three equal magnitudes stay equal. Only the common magnitude enters the first component.
    a, b = x+7*e**4, e
    norm2 = a*a+3*b*b
    for n in range(1, levels+1):
        a, b = (g(a, b)-42*a**3*b**4/4+63*a*b**6/2,
                g(b, a)-42*b**7/4+63*a*a*b**5/2)
        if max(abs(a-1), abs(b)) <= TOL or max(abs(a), abs(b)) <= TOL:
            return dict(level=n, a=a, side=b, norm2=norm2, success=a > D(".5"))
    raise ArithmeticError(e)


def joint(roots):
    trials = []
    for digits in range(5, 11):
        for mode in (ROUND_FLOOR, ROUND_HALF_EVEN, ROUND_CEILING):
            def q(v):
                return v.quantize(D(1).scaleb(-digits), rounding=mode)
            r = list(map(q, roots))
            k = q(derived(r[-1])[0])
            b = q(bisect(lambda t: disk(t, 3)[1] >= r[-1], ".9"))
            values = r+[k, q(derived(r[-1], k)[1]), b, q(angle(b))]
            for final in (ROUND_FLOOR, ROUND_HALF_EVEN, ROUND_CEILING):
                printed = {key: v.quantize(p, rounding=final)
                           for (key, p), v in zip(PRINT.items(), values)}
                trials.append(dict(digits=digits, mode=mode, final=final, printed=printed,
                                   misses=[i for i in PRINT if printed[i] != PRINT[i]]))
    return trials


def evaluate():
    with localcontext() as ctx:
        ctx.prec = 70
        codes = {}
        for a, b in ((5, 5), (3, 5), (3, 3)):
            direct = [axis(lambda t: majority(b, t**a)), axis(lambda t: majority(a, t)**b)]
            reverse = [axis(lambda t: majority(b, t)**a), axis(lambda t: majority(a, t**b))]
            codes[a*b] = dict(xz=direct, diagonal=max(direct), reverse=reverse)
        x = axis(lambda t: g(t, 0))
        roots = codes[25]["xz"]+codes[15]["xz"]+[x]
        def reaches(t):
            a, z = disk(t)
            return max(abs(a), abs(z-1)) <= TOL
        b = bisect(reaches, ".9")
        values = roots+list(derived(x))+[b, angle(b)]
        rows = []
        for (name, p), v in zip(PRINT.items(), values):
            tol = D("5e-6" if name == "C" else "5e-7")
            rows.append(dict(metric=name, paper=p, value=v, delta=v-p, tolerance=tol,
                             passed=abs(v-p) <= tol))
        xp = PRINT["x"]
        cross = bisect(lambda e: row(xp, e, 400)["success"], ".02", ".04")
        # k decreases across the printed x interval. Evaluate the lower bound
        # on k at its upper endpoint, without using a fixed-point identity.
        x_max = xp + D("5e-7")
        k_min = derived(x_max)[0]
        k_max_printed = PRINT["k"] + D("5e-7")
        return dict(derivative_check=dict(x_max=x_max, k_min=k_min, printed_max=k_max_printed,
                                          gap=k_min-k_max_printed),
                    printed_neighbors={e: row(xp, D(e)) for e in (".02786130", ".02786131")},
                    comparison=rows, codes=codes, nine_printed_formula=codes[9]["reverse"],
                    b3={str(t): bisect(lambda u: disk(u, 3)[1] >= t, ".9") for t in (x, xp)},
                    row=row(x, D(".3")), printed_row=row(xp, D(".3")),
                    printed_cross=cross, printed_x_kC=derived(xp),
                    printed_both_C=derived(xp, PRINT["k"])[1], trials=joint(roots))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    path = parser.parse_args().output
    data = evaluate()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, default=str, indent=2)+"\n", encoding="utf8")
    with path.with_name("comparison.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, data["comparison"][0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(data["comparison"])
