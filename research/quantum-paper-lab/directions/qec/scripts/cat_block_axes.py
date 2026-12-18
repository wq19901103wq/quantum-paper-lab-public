"""Independent blockwise Clifford check by sequential syndrome convolution."""

import argparse
import csv
import json
from collections import Counter
from itertools import product
from math import comb
from fractions import Fraction
import shor_tail as cert
from pathlib import Path

from cat_axes import AXES, permute
from cat_capacity import cat_flags, conditional_information

RESULTS = Path(__file__).resolve().parents[1] / "results"


def classes(m):
    counts = Counter(
        sum(a.endswith("Z") for a in seq) for seq in product(AXES, repeat=m)
    )
    if counts != {k: comb(m, k) * 2**k * 4 ** (m - k) for k in range(m + 1)}:
        raise ArithmeticError("axis multiplicities")
    return counts


def canonical(a, b, c, d):
    # Swap z labels separately for each x, then allow a reference x flip.
    u, v = sorted((sorted((a, b)), sorted((c, d))))
    return (*u, *v)


def flags(n, axes, f):
    return convolve(cat_flags(n, f), axes)


def convolve(inner, axes):
    states = Counter()
    for axis in axes:
        block = Counter()
        for weight, p in inner:
            block[canonical(*permute(p, axis))] += weight
        if not states:
            states = block
            continue
        merged = Counter()
        for (a, b, c, d), count in states.items():
            for (i, j, u, v), mult in block.items():
                # Both outcomes of x_ref XOR x_new. Convolve phase parity.
                for r, s, t, w in ((i, j, u, v), (u, v, i, j)):
                    merged[
                        canonical(
                            a * r + b * s, a * s + b * r, c * t + d * w, c * w + d * t
                        )
                    ] += count * mult
        states = merged
    return [(count, p) for p, count in states.items()]


def exact_rate_bounds(n, axes, f):
    # All inner joint masses use (3*denominator)^n as a common denominator.
    a, b = f.numerator, f.denominator
    I, q = 3 * a, b - a
    inner = []
    for w in range(n):
        raw = []
        for j in (w, n - w):
            total = (I + q) ** (n - j) * (2 * q) ** j
            contrast = (I - q) ** n if j == 0 else 0
            if (total - contrast) % 2:
                raise ArithmeticError("nonintegral parity weights")
            raw.extend(((total + contrast) // 2, (total - contrast) // 2))
        inner.append((comb(n - 1, w), tuple(raw)))
    norm = (3 * b) ** (n * len(axes))
    mass = lo = hi = 0
    for mult, block in convolve(inner, axes):
        s = sum(block)
        mass += s * mult
        for x in block:
            if x:
                lower, upper = cert.log_bounds(Fraction(2 * x, s))
                lo += mult * x * lower
                hi += mult * x * upper
    if mass != norm:
        raise ArithmeticError("probability mass mismatch")
    denom = norm * n * len(axes)
    log2_lo, log2_hi = cert.log_bounds(Fraction(2))
    lower = denom * (log2_hi if lo >= 0 else log2_lo)
    upper = denom * (log2_lo if hi >= 0 else log2_hi)
    return lo * cert.SCALE // lower, -(-hi * cert.SCALE // upper)


def window(n, axes, paper):
    out = {}
    signs = []
    for direction, key in ((-1, "low"), (1, "high")):
        f = Fraction(paper) + Fraction(direction, 200000)
        lo, hi = exact_rate_bounds(n, axes, f)
        signs.append(1 if lo > 0 else -1 if hi < 0 else 0)
        out[key + "_lo_scaled"] = str(lo)
        out[key + "_hi_scaled"] = str(hi)
    if signs == [1, -1]:
        raise ArithmeticError("inconsistent with data processing")
    out["window"] = (
        "unresolved" if 0 in signs else "crossing" if signs == [-1, 1] else "excluded"
    )
    return out


def rate(n, axes, f):
    return conditional_information(flags(n, axes, f)) / (n * len(axes))


def bracket(fn):
    lo, hi = 0.75, 1.0
    left, right = fn(lo), fn(hi)
    for _ in range(36):
        mid = (lo + hi) / 2
        value = fn(mid)
        if value < 0:
            lo, left = mid, value
        else:
            hi, right = mid, value
    if not left < 0 < right:
        raise ArithmeticError("missing sign change")
    return lo, hi, left, right


def archive(path):
    with (RESULTS / path).open() as stream:
        return list(csv.DictReader(stream))


def compare():
    old = {
        (r["method"], r["axes"]): float(r["calculated"])
        for r in archive("cat-axes-20261215/comparison.csv")
        if r["metric"] == "critical_fidelity"
    }
    gates = {
        r["method"]: float(r["calculated"])
        for r in archive("cat-concatenated-20261216/comparison.csv")
    }
    refs = {r["method"]: r for r in archive("cat-capacity-20261214/reference.csv")}
    for n, m in ((3, 5), (5, 3), (5, 5)):
        name = f"cat_{n}x{m}"
        paper = float(refs[name]["paper"])
        counts = classes(m)
        rows = []
        for k in range(m + 1):
            axes = ["XYZ"] * k + ["ZYX"] * (m - k)
            lo, hi, left, right = bracket(lambda f: rate(n, axes, f))
            root = (lo + hi) / 2
            common = [a for a in AXES if m * a.endswith("Z") == k]
            errors = [
                root - old[name, a] for a in common + [f"blockwise_fixed_Z={k}/{m}"]
            ]
            if k == 0 and m * n == 15:
                errors.append(root - gates[name])
            regression = max(map(abs, errors))
            if regression > 1e-10:
                raise ArithmeticError((name, k, regression))
            rows.append(
                dict(
                    method=name,
                    source="Sec V B" if name == "cat_5x5" else refs[name]["source"],
                    paper=paper,
                    fixed_z=k,
                    sequences=counts[k],
                    common=" ".join(common),
                    lo=lo,
                    hi=hi,
                    rate_lo=left,
                    rate_hi=right,
                    calculated=root,
                    delta=root - paper,
                    passed=max(abs(lo - paper), abs(hi - paper)) <= 5e-6,
                    max_archive_error=regression,
                    **window(n, axes, refs[name]["paper"]),
                )
            )
        best = min(rows, key=lambda r: abs(r["delta"]))
        for row in rows:
            yield dict(row, closest=row is best)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    path = parser.parse_args().output
    rows = list(compare())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            dict(tolerance=5e-6, scale_digits=cert.SCALE_DIGITS, rows=rows), indent=2
        )
        + "\n"
    )
    with path.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
