"""Certify continuous Fig. 9b stabilizer-baseline quadratic-fit bounds."""

import argparse
import csv
import json
import math
from fractions import Fraction
from pathlib import Path

import zen_coefficients as zc
import zen_curve_classes as classes

ROOT = Path(__file__).resolve().parents[1]
LIMIT = Fraction(301, 20)  # lower edge of the paper's 15.1 rounding window
P_MAX = Fraction(317, 1000)  # rational outward enclosure of 10^-0.5


def _power_to_bernstein(poly, lo, hi):
    """Bernstein coefficients of polynomial in t on p=lo+(hi-lo)t."""
    n = len(poly) - 1
    q = [Fraction(0) for _ in range(n + 1)]
    width = hi - lo
    for k, a in enumerate(poly):
        for j in range(k + 1):
            q[j] += Fraction(a) * math.comb(k, j) * lo ** (k - j) * width**j
    return tuple(
        sum(q[j] * Fraction(math.comb(i, j), math.comb(n, j)) for j in range(i + 1))
        for i in range(n + 1)
    )


def certify(poly, lo=Fraction(0), hi=P_MAX, depth=0):
    """Return a Bernstein certificate for poly<0, subdividing as needed."""
    b = _power_to_bernstein(poly, lo, hi)
    if max(b) < 0:
        return {
            "interval": [float(lo), float(hi)],
            "bernstein_max": str(max(b)),
            "depth": depth,
        }

    # A nonnegative endpoint or midpoint is an exact counterexample; stop early.
    def value(x):
        total = Fraction(0)
        for c in reversed(poly):
            total = total * x + c
        return total

    mid = (lo + hi) / 2
    for x in (lo, mid, hi):
        if value(x) >= 0:
            return {"counterexample_p": str(x), "nonnegative_margin": str(value(x))}
    if depth >= 24:
        return None
    left, right = certify(poly, lo, mid, depth + 1), certify(poly, mid, hi, depth + 1)
    if left and "counterexample_p" in left:
        return left
    if right and "counterexample_p" in right:
        return right
    return (
        {"interval": [float(lo), float(hi)], "children": [left, right]}
        if left and right
        else None
    )


def _bound(curve):
    accept, fail = curve
    a, f = zc._low_order(accept), zc._low_order(fail)
    ao, ap = a
    fo, fp = f
    if (
        ao != 0
        or accept[0] <= 0
        or len(accept) != len(fail)
        or any(not 0 <= y <= x for x, y in zip(accept, fail))
    ):
        raise ValueError("need a positive zero-fault path and nonnegative path counts")
    if fo != ao + 2:
        raise ValueError("conditional error does not begin at p^2")
    apoly, fpoly = ap, fp
    # Polynomial numerator after cancelling p^(ao+2); A(p)>0 on [0,pmax].
    numerator = [Fraction(x) for x in fpoly[2:]]
    den = [Fraction(x) for x in apoly]
    out = [Fraction(0)] * max(len(numerator), len(den))
    for i, x in enumerate(numerator):
        out[i] += x
    for i, x in enumerate(den):
        out[i] -= LIMIT * x
    while len(out) > 1 and out[-1] == 0:
        out.pop()
    return certify(out)


def run():
    groups = zc._curves_by_class()
    if len(groups) != 73:
        raise ValueError("expected 73 archived exact curve classes")
    table = json.loads(classes.ARCHIVE.read_text())["printed_order_original_table"][
        "table"
    ]
    baseline = classes._curves(
        classes.zf.build_circuit(classes.FIG["msmt"]), "msmt", int(table, 16)
    )
    rows = []
    for i, g in [*enumerate(groups, 1), ("printed", {"curves": {"msmt": baseline}})]:
        cert = _bound(g["curves"]["msmt"])
        if not cert:
            raise ValueError(f"Bernstein subdivision unresolved for class {i}")
        c = zc._strict_coefficient(g["curves"]["msmt"])
        rows.append(
            dict(
                candidate_class=i,
                strict_limit=float(c),
                delta_from_15_1=float(c) - 15.1,
                certifies_below_15_05="bernstein_max" in cert or "children" in cert,
                certificate=cert,
            )
        )
    printed = rows.pop()
    return {
        "scope": "continuous p in [0,10^-0.5], exact integer fault-path polynomials; candidate classes plus printed baseline",
        "paper_fit": 15.1,
        "rounding_window": [15.05, 15.15],
        "threshold_certified": 15.05,
        "p_max": float(P_MAX),
        "certification_interval": "[0,317/1000], a rational outward enclosure of [0,10^-0.5]",
        "acceptance_denominator": "retained as A(p); positive on interval; p=0 interpreted by cancelled p^2 limit",
        "method": "Exact rational Bernstein coefficients with dyadic interval subdivision; each leaf has all coefficients <0.",
        "printed_table": table,
        "printed_result": printed,
        "candidate_classes": len(rows),
        "candidate_all_certified": all(r["certifies_below_15_05"] for r in rows),
        "results": rows,
        "limitations": "The certificate addresses the 73 archived candidate curve classes under the inherited circuit and postselection rules. The printed baseline uses the original archived recovery table; this run does not claim a new author fit or training reproduction.",
        "counterexamples": [
            {"curve_class": r["candidate_class"], **r["certificate"]}
            for r in [*rows, printed]
            if "counterexample_p" in r["certificate"]
        ],
        "sources": [
            "results/zen-curve-classes-20261218/metrics.json",
            "results/zen-joint-recovery-20261218/metrics.json",
            "references/zen-fig9.json",
            "references/zen-table1.json",
        ],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, required=True)
    out = ap.parse_args().output
    d = run()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with out.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            lineterminator="\n",
            fieldnames=[
                "candidate_class",
                "strict_limit",
                "delta_from_15_1",
                "certifies_below_15_05",
            ],
        )
        w.writeheader()
        for r in [*d["results"], d["printed_result"]]:
            w.writerow({k: r[k] for k in w.fieldnames})


if __name__ == "__main__":
    main()
