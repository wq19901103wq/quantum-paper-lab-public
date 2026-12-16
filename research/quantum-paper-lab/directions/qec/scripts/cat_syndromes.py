"""Syndrome loss diagnostic; standard library, original Hadamard only."""

import argparse
import csv
import hashlib
import itertools as it
import json
import math
from pathlib import Path
from cat_capacity import (
    cat_flags,
    conditional_information,
    threshold,
    hashing,
    single_rate,
)
from cat_axes import BASE, REFERENCE_SHA

MODES = ("full", "weight", "folded", "binary", "total", "discard")
CODES = ((3, 5), (5, 3), (5, 5))


def channels(n, f, frame):
    if frame not in ("none", "minimum"):
        raise ValueError("unknown frame")
    result = []
    for w, (mult, p) in enumerate(cat_flags(n, f)):
        if frame == "minimum" and 2 * w > n:
            p = p[2:] + p[:2]
        result.append((mult, (p[0], p[2], p[1], p[3])))
    return result


def outer_values(ch, bits):
    values = []
    for x in (0, 1):
        a = b = 1.0
        for p, bit in zip(ch, bits):
            u, v = p[2 * (x ^ bit) : 2 * (x ^ bit) + 2]
            a *= u + v
            b *= u - v
        values.extend(((a + b) / 2, (a - b) / 2))
    return values


def block_flags(base, m):
    for indices in it.combinations_with_replacement(range(len(base)), m):
        mult = math.factorial(m)
        for i in range(len(base)):
            mult //= math.factorial(indices.count(i))
        ch = []
        for i in indices:
            k, p = base[i]
            mult *= k
            ch.append(p)
        for bits in it.product((0, 1), repeat=m - 1):
            yield mult, outer_values(ch, (0,) + bits)


def convolve(a, b):
    out = [0.0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] += x * y
    return out


def total_flags(base, m):
    # All outer syndromes with t ones are equivalent; keep t outside entropy.
    for t in range(m):
        polynomials = []
        for x in (0, 1):
            prod = [[1.0], [1.0]]
            for bit in (0,) * (m - t) + (1,) * t:
                for sign in (0, 1):
                    coeff = []
                    for mult, p in base:
                        a, b = p[2 * (x ^ bit) : 2 * (x ^ bit) + 2]
                        coeff.append(mult * (a + b if sign == 0 else a - b))
                    prod[sign] = convolve(prod[sign], coeff)
            polynomials.append(prod)
        for w in range(m * (len(base) - 1) + 1):
            vals = []
            for a, b in polynomials:
                vals.extend(((a[w] + b[w]) / 2, (a[w] - b[w]) / 2))
            yield math.comb(m - 1, t), vals


def grouped(base, labels):
    groups = {}
    for (mult, p), label in zip(base, labels):
        v = groups.setdefault(label, [0.0] * 4)
        for i in range(4):
            v[i] += mult * p[i]
    return [(1, tuple(v)) for v in groups.values()]


def rate(n, m, f, mode="full", frame="none", labels=None):
    base = channels(n, f, frame)
    if labels is not None:
        flags = block_flags(grouped(base, labels), m)
    elif mode == "total":
        flags = total_flags(base, m)
    else:
        if mode in ("full", "weight"):
            pass
        elif mode == "folded":
            base = grouped(base, [min(w, n - w) for w in range(n)])
        elif mode == "binary":
            base = grouped(base, [int(w != 0) for w in range(n)])
        elif mode == "discard":
            base = grouped(base, [0] * n)
        else:
            raise ValueError("unknown mode")
        flags = block_flags(base, m)
    return conditional_information(flags) / (n * m)


def partitions(n):
    def grow(a):
        if len(a) == n:
            yield tuple(a)
        else:
            for k in range(max(a) + 2):
                yield from grow(a + [k])

    yield from grow([0])


def partition_scan():
    result = {}
    for frame in ("none", "minimum"):
        per_n = {}
        for n, targets in ((3, ((5, 0.81112),)), (5, ((3, 0.80952), (5, 0.80944)))):
            compatible = []
            rates_at_paper = {}
            for labels in partitions(n):
                rates_at_paper["".join(map(str, labels))] = [
                    float(format(rate(n, m, f, frame=frame, labels=labels), ".12g"))
                    for m, f in targets
                ]
                if all(
                    rate(n, m, f - 5e-6, frame=frame, labels=labels) <= 0
                    and rate(n, m, f + 5e-6, frame=frame, labels=labels) >= 0
                    for m, f in targets
                ):
                    compatible.append("".join(map(str, labels)))
            per_n[str(n)] = dict(
                count=sum(1 for _ in partitions(n)),
                compatible=compatible,
                rates_at_paper=rates_at_paper,
            )
        result[frame] = per_n
    return result


def calculate():
    raw = (BASE / "reference.csv").read_bytes()
    if hashlib.sha256(raw).hexdigest() != REFERENCE_SHA:
        raise ValueError("reference version mismatch")
    refs = {r["method"]: r for r in csv.DictReader(raw.decode().splitlines())}
    rows = []
    for n, m in CODES:
        ref = refs[f"cat_{n}x{m}"]
        paper = float(ref["paper"])
        for frame in ("none", "minimum"):
            for mode in MODES:
                fn = lambda f: rate(n, m, f, mode, frame)
                root = threshold(fn)
                r = fn(paper)
                rows.append(
                    dict(
                        method=f"cat_{n}x{m}",
                        frame=frame,
                        mode=mode,
                        paper=paper,
                        threshold=root,
                        delta=root - paper,
                        passed=abs(root - paper) <= 5e-6,
                        fidelity=paper,
                        H=1 - n * m * r,
                        R=r,
                        source=ref["source"],
                    )
                )
    # All paper numerical threshold rows, with single-level baselines unchanged.
    baseline = [("hashing", hashing)]
    baseline += [(f"cat_{n}", lambda f, n=n: single_rate(n, f)) for n in range(1, 15)]

    def asymptotic(f):
        q = (1 - f) / 3
        return (f - q) ** 2 / (f + q) - math.sqrt(8 * q * (f + q))

    baseline.append(("cat_inf", asymptotic))
    for name, fn in baseline:
        ref = refs[name]
        paper = float(ref["paper"])
        root = threshold(fn)
        rows.append(
            dict(
                method=name,
                frame="",
                mode="baseline",
                paper=paper,
                threshold=root,
                delta=root - paper,
                passed=abs(root - paper) <= 5e-6,
                fidelity=None,
                H=None,
                R=None,
                source=ref["source"],
            )
        )
    return dict(
        status_scope="execution",
        paper_reproduced=False,
        reference_sha256=REFERENCE_SHA,
        root_iterations=44,
        tolerance=5e-6,
        training_steps=0,
        comparisons=rows,
        partitions=partition_scan(),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    result = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        + "\n"
    )
    with args.output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(result["comparisons"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(result["comparisons"])


if __name__ == "__main__":
    main()
