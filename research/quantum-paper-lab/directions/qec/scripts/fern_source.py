"""Compare the printed CSS threshold to a different calculation in the TeX source."""

import argparse
import csv
import json
from decimal import Decimal as D, ROUND_DOWN, ROUND_HALF_EVEN, localcontext
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "results/fern-precision-20261218/comparison.csv"
DRAFT = D("15.03241")
GRID = (D("0.05"), *(D(10) ** -n for n in range(2, 7)))


def step(a, b):
    """Magnitudes in the three minor entries agree after every iteration."""
    return (a**3 * (7 - 3*a**4 - 63*b**4)/4 + 63*a*b**6/2,
            abs(b**3 * (7 - 21*a**4 - 45*b**4 + 126*a*a*b*b)/4))


def boundary(x, e, first):
    def gap(c):
        start = x + c*e**4
        a, b = start, e
        for _ in range(1 if first else 3):
            a, b = step(a, b)
        return a - (start if first else x)

    lo, hi = D(0), D(20)
    if not gap(lo) < 0 < gap(hi):
        raise ValueError("No bracket")
    for _ in range(160):
        mid = (lo+hi)/2
        if gap(mid) < 0:
            lo = mid
        else:
            hi = mid
    if not gap(lo) < 0 <= gap(hi):
        raise ArithmeticError("Lost bracket")
    return (lo+hi)/2


def trajectory(x, e):
    start = x + 7*e**4
    a, b = start, e
    for level in range(1, 121):
        a, b = step(a, b)
        if level == 1:
            change = a-start
        error = max(abs(1-a), b)
        if error <= D("1e-12"):
            break
    return dict(epsilon=e, first_change=change, level=level, error=error,
                reached=error <= D("1e-12"), row_bound=start+D(3).sqrt()*e)


def coefficients(x, k):
    return 63*x**3/(4*k), 63*x**3/(4*(k-1))


def evaluate():
    with localcontext() as ctx:
        ctx.prec = 90
        with BASE.open(encoding="utf8") as f:
            reference = list(csv.DictReader(f))
        exact = {r["metric"]: D(r["value"]) for r in reference}
        paper = {r["metric"]: D(r["paper"]) for r in reference}
        x = ((D(57).sqrt()-3)/6).sqrt()
        k = 7*(1-x*x)
        c, m = coefficients(x, k)
        for key, number in (("x", x), ("k", k), ("C", c)):
            if abs(exact[key]-number) > D("1e-44"):
                raise ArithmeticError(key)
        rows = []
        for e in GRID:
            u, v = boundary(x, e, False), boundary(x, e, True)
            rows.append(dict(epsilon=e, third_to_x=u, delta_C=u-c, delta_print=u-paper["C"],
                             first_to_initial=v, delta_M=v-m, delta_draft=v-DRAFT))

        down = {s: value.quantize(paper[s], rounding=ROUND_DOWN) for s, value in exact.items()}
        paths = []
        for a in (x, down["x"]):
            for b in (k, down["k"]):
                left, right = coefficients(a, b)
                for mode in (ROUND_DOWN, ROUND_HALF_EVEN):
                    p = left.quantize(paper["C"], rounding=mode)
                    q = right.quantize(DRAFT, rounding=mode)
                    paths.append(dict(truncate_x=a != x, truncate_k=b != k, rounding=mode,
                                      C=left, M=right, display_C=p, display_M=q,
                                      both=p == paper["C"] and q == DRAFT))
        nearest = {s: value.quantize(paper[s], rounding=ROUND_HALF_EVEN) for s, value in exact.items()}
        early = {s: down[s] for s in ("25x", "25z", "15x", "15z", "x", "k")}
        early["C"] = coefficients(down["x"], down["k"])[0].quantize(paper["C"], rounding=ROUND_DOWN)
        return dict(comparison=rows, c7=[trajectory(x, e) for e in (*GRID, D("0.3"))],
                    formulas=dict(x=x, k=k, C=c, M=m), paper=paper, draft_M=DRAFT,
                    draft_theta=D("0.383571"), single_truncation=down, nearest=nearest,
                    early_with_truncated_inputs=early, paths=paths,
                    original_pass=[r["metric"] for r in reference if r["passed"] == "True"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    output = parser.parse_args().output
    result = evaluate()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, default=str, indent=2)+"\n", encoding="utf8")
    with output.with_name("comparison.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, result["comparison"][0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["comparison"])
