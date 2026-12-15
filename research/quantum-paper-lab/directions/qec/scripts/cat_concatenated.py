"""Two-layer Fig.7 Pauli propagation and exact integer Walsh probabilities.

Standard library only. No inner conditional channel generates the main result.
Index = (syndrome << 2) | (2*logical_x + logical_z).
"""

import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path


def gates(inner, outer):
    """Decode each contiguous inner block, H roots, decode outer roots.
    Indices are zero based. Fig.7 descending targets are retained explicitly.
    """
    if type(inner) is not int or type(outer) is not int or min(inner, outer) < 1:
        raise ValueError("positive integer lengths required")
    result = []
    for b in range(outer):
        root = b * inner
        result.extend(("CX", root, root + j) for j in range(inner - 1, 0, -1))
    result.extend(("H", b * inner, b * inner) for b in range(outer))
    result.extend(("CX", 0, b * inner) for b in range(outer - 1, 0, -1))
    return result


def propagate(x, z, circuit):
    for op, c, t in circuit:
        if op == "CX":
            x ^= ((x >> c) & 1) << t
            z ^= ((z >> t) & 1) << c
        elif op == "H":
            flip = ((x ^ z) >> c) & 1
            x ^= flip << c
            z ^= flip << c
        else:
            raise ValueError(op)
    return x, z


def outcome(x, z, inner, outer):
    x, z = propagate(x, z, gates(inner, outer))
    # Every non-root output is measured in Z. Ancilla z is unobserved.
    syndrome = sum(((x >> j) & 1) << (j - 1) for j in range(1, inner * outer))
    return (syndrome << 2) | ((x & 1) << 1) | (z & 1)


def columns(inner, outer):
    return [
        (outcome(1 << j, 0, inner, outer), outcome(0, 1 << j, inner, outer))
        for j in range(inner * outer)
    ]


def fwht(values):
    """Unnormalized Walsh-Hadamard transform, in place, exact for integers."""
    width = 1
    while width < len(values):
        for base in range(0, len(values), 2 * width):
            for i in range(base, base + width):
                a, b = values[i], values[i + width]
                values[i], values[i + width] = a + b, a - b
        width *= 2


class Physical:
    def __init__(self, inner, outer):
        gates(inner, outer)  # validate even when the physical-column loop is empty
        self.inner, self.outer = inner, outer
        self.n = inner * outer
        self.cols = columns(inner, outer)
        self.size = 1 << (self.n + 1)
        # For one site: I,X,Z,Y character sum = 3 or -1.
        # Thus eigenvalue is 1 or (4F-1)/3, without conditional channels.
        self.weights = [
            sum(
                bool((u & x).bit_count() % 2 or (u & z).bit_count() % 2)
                for x, z in self.cols
            )
            for u in range(self.size)
        ]
        self.weight_histogram = [self.weights.count(w) for w in range(self.n + 1)]

    def joint(self, numerator, denominator):
        """Return exact integer joint numerators over (3*denominator)**N.

        F=numerator/denominator, including arbitrary rationals. The inverse
        Walsh division is exact. No clipping, renormalizing or float subtraction.
        """
        if not (
            type(numerator) is int
            and type(denominator) is int
            and denominator > 0
            and 0 <= numerator <= denominator
        ):
            raise ValueError("F must be an integer ratio in [0,1]")
        scale = 3 * denominator
        contrast = 4 * numerator - denominator
        powers = [scale ** (self.n - w) * contrast**w for w in range(self.n + 1)]
        values = [powers[w] for w in self.weights]
        fwht(values)
        if any(v % self.size for v in values):
            raise ArithmeticError("nonintegral inverse transform")
        values = [v // self.size for v in values]
        total = scale**self.n
        if min(values) < 0 or sum(values) != total:
            raise ArithmeticError("invalid exact probability table")
        return values, total

    def entropy(self, a, d):
        return conditional_entropy(*self.joint(a, d))

    def root(self, bits=36):
        """All bisection points are dyadic; final bracket width 2**(-bits)."""
        d = 1 << bits
        lo, hi = 3 * d // 4, d
        if not self.entropy(lo, d) > 1 > self.entropy(hi, d):
            raise ArithmeticError("root not bracketed")
        evaluations = 2
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if self.entropy(mid, d) < 1:
                hi = mid
            else:
                lo = mid
            evaluations += 1
        return dict(
            calculated=(lo + hi) / (2 * d),
            bracket=[lo / d, hi / d],
            bracket_width=(hi - lo) / d,
            evaluations=evaluations,
        )


def conditional_entropy(values, total):
    terms = []
    for i in range(0, len(values), 4):
        block = values[i : i + 4]
        mass = sum(block)
        if mass:
            terms.append(
                math.fsum((v / total) * math.log2(mass / v) for v in block if v)
            )
    return math.fsum(terms)


def summary(values, total):
    masses = [sum(values[i : i + 4]) for i in range(0, len(values), 4)]
    positive = [v for v in values if v]
    minimum = min(positive)
    return dict(
        joint_entries=len(values),
        syndrome_count=len(masses),
        positive_syndromes=sum(v > 0 for v in masses),
        positive_joint_entries=len(positive),
        zero_joint_entries=values.count(0),
        min_positive_probability=minimum / total,
        min_positive_numerator=str(minimum),
        denominator=str(total),
        min_positive_count=values.count(minimum),
        min_syndrome_probability=min(v for v in masses if v) / total,
        max_probability=max(values) / total,
        exact_total_matches=sum(values) == total,
        numerator_sha256=hashlib.sha256(
            ",".join(map(str, values)).encode()
        ).hexdigest(),
        conditional_entropy=conditional_entropy(values, total),
    )


def rank(vectors):
    basis = {}
    for v in vectors:
        while v:
            pivot = v.bit_length() - 1
            if pivot not in basis:
                basis[pivot] = v
                break
            v ^= basis[pivot]
    return len(basis)


def map_checks(model):
    """Independent encoded observables: inverse circuit stabilizer commutators."""
    inverse = list(reversed(gates(model.inner, model.outer)))
    observables = [propagate(1, 0, inverse), propagate(0, 1, inverse)]
    observables += [propagate(0, 1 << j, inverse) for j in range(1, model.n)]
    mismatches = 0
    for j, (xcol, zcol) in enumerate(model.cols):
        for x, z, observed in (
            (1 << j, 0, xcol),
            (0, 1 << j, zcol),
            (1 << j, 1 << j, xcol ^ zcol),
        ):
            bits = [
                ((x & oz).bit_count() + (z & ox).bit_count()) % 2
                for ox, oz in observables
            ]
            expected = bits[0] | (bits[1] << 1)
            expected |= sum(b << (i + 2) for i, b in enumerate(bits[2:]))
            mismatches += expected != observed
    return dict(
        no_error=outcome(0, 0, model.inner, model.outer) == 0,
        single_errors=3 * model.n,
        commutator_mismatches=mismatches,
        joint_map_rank=rank([v for pair in model.cols for v in pair]),
        syndrome_map_rank=rank([v >> 2 for pair in model.cols for v in pair]),
        physical_errors_per_joint_cell=1 << (model.n - 1),
        columns_x_z=model.cols,
        gates=[list(g) for g in gates(model.inner, model.outer)],
    )


def ordered_reference(inner, outer, f):
    """Existing cat_capacity masses expanded to *ordered* flags, comparison only."""
    import cat_capacity

    base = cat_capacity.cat_flags(inner, f)
    # Decode-output order: positions 1..N-1, with block roots interleaved.
    for bits in itertools.product((0, 1), repeat=inner * outer - 1):
        channels = []
        for b in range(outer):
            weight = sum(bits[b * inner + j - 1] for j in range(1, inner))
            p = base[weight][1]
            channels.append((p[0], p[2], p[1], p[3]))
        vals = []
        for lx in (0, 1):
            product = contrast = 1.0
            for b, channel in enumerate(channels):
                sx = 0 if b == 0 else bits[b * inner - 1]
                a, c = channel[2 * (sx ^ lx) : 2 * (sx ^ lx) + 2]
                product *= a + c
                contrast *= a - c
            vals.extend(((product + contrast) / 2, (product - contrast) / 2))
        index = sum(bit << j for j, bit in enumerate(bits))
        yield index, vals


def compare_existing(model, a, d):
    import cat_capacity
    import cat_axes

    f = a / d
    vals, total = model.joint(a, d)
    h = conditional_entropy(vals, total)
    error = max(
        abs(vals[4 * s + i] / total - p)
        for s, masses in ordered_reference(model.inner, model.outer, f)
        for i, p in enumerate(masses)
    )
    capacity_h = 1 - model.n * cat_capacity.two_rate(model.inner, model.outer, f)
    axes_h = 1 - model.n * cat_axes.rate(model.inner, model.outer, f, "ZYX")
    return dict(
        fidelity=f,
        joint_max_abs_error=error,
        cat_capacity_entropy=capacity_h,
        cat_axes_ZYX_entropy=axes_h,
        entropy_difference=h - capacity_h,
        axes_entropy_difference=h - axes_h,
    )


def single_network_check():
    import cat_network

    rows = []
    for n in (3, 5):
        counts, _, checks = cat_network.profile(n)
        # No H for a single Fig.7 stage; convert its circuit columns directly.
        cols = []
        circuit = [("CX", 0, j) for j in range(n - 1, 0, -1)]
        for j in range(n):
            pair = []
            for x, z in ((1 << j, 0), (0, 1 << j)):
                x, z = propagate(x, z, circuit)
                pair.append(((x >> 1) << 2) | ((x & 1) << 1) | (z & 1))
            cols.append(pair)
        # Exact physical-site XOR recurrence: F=13/16, q=1/16.
        # Use common denominator 48 (weights 39,3,3,3).
        values = [0] * (1 << (n + 1))
        values[0] = 1
        for x, z in cols:
            values = [
                39 * v + 3 * (values[i ^ x] + values[i ^ z] + values[i ^ x ^ z])
                for i, v in enumerate(values)
            ]
        ref = cat_network.distribution(counts, 13 / 16)
        error = max(
            abs(values[4 * sum(b << j for j, b in enumerate(s)) + i] / 48**n - p)
            for s, masses in ref.items()
            for i, p in enumerate(masses)
        )
        rows.append(
            dict(n=n, physical_errors=checks["errors"], joint_max_abs_error=error)
        )
    return rows


def calculate():
    rows, runs = [], []
    for inner, outer, paper in ((3, 5, 0.81112), (5, 3, 0.80952)):
        model = Physical(inner, outer)
        root = model.root()
        vals, total = model.joint(round(paper * 100000), 100000)
        h = conditional_entropy(vals, total)
        checks = map_checks(model)
        if checks["commutator_mismatches"] or checks["joint_map_rank"] != 16:
            raise AssertionError(checks)
        row = dict(
            method=f"cat_{inner}x{outer}",
            metric="critical_fidelity",
            paper=paper,
            calculated=root["calculated"],
            delta=root["calculated"] - paper,
            tolerance=5e-6,
            passed=abs(root["calculated"] - paper) <= 5e-6,
            entropy_at_paper=h,
            rate_at_paper=(1 - h) / model.n,
            source="quant-ph/9706061v3 Note 36",
        )
        try:
            import cat_capacity

            old = cat_capacity.threshold(
                lambda f: cat_capacity.two_rate(inner, outer, f)
            )
            row.update(
                cat_capacity_threshold=old,
                cat_axes_ZYX_threshold=cat_capacity.threshold(
                    lambda f: __import__("cat_axes").rate(inner, outer, f, "ZYX")
                ),
                delta_capacity=root["calculated"] - old,
            )
            comparisons = [
                compare_existing(model, a, d)
                for a, d in (
                    (0, 1),
                    (3, 4),
                    (81, 100),
                    (round(paper * 100000), 100000),
                    (1, 1),
                )
            ]
            if (
                max(
                    max(
                        abs(c[k])
                        for k in (
                            "joint_max_abs_error",
                            "entropy_difference",
                            "axes_entropy_difference",
                        )
                    )
                    for c in comparisons
                )
                > 1e-12
            ):
                raise AssertionError(comparisons)
        except ModuleNotFoundError as exc:
            comparisons = dict(unavailable=str(exc))
        samples = []
        for a, d in (
            (0, 1),
            (1, 4),
            (3, 4),
            (81, 100),
            (round(paper * 100000), 100000),
            ((1 << 30) - 1, 1 << 30),
            (1, 1),
        ):
            v, t = model.joint(a, d)
            samples.append(dict(fidelity=a / d, **summary(v, t)))
        runs.append(
            dict(
                inner=inner,
                outer=outer,
                root=root,
                checks=checks,
                walsh_weight_histogram=model.weight_histogram,
                at_paper=summary(vals, total),
                samples=samples,
                existing_comparisons=comparisons,
            )
        )
        rows.append(row)
    try:
        network = single_network_check()
        if max(x["joint_max_abs_error"] for x in network) > 1e-12:
            raise AssertionError(network)
    except ModuleNotFoundError as exc:
        network = dict(unavailable=str(exc))
    return dict(
        source_url="https://arxiv.org/pdf/quant-ph/9706061v3",
        scope="two 15-qubit concatenations only",
        model="iid I=F,X=Y=Z=(1-F)/3; ideal gates; all syndromes",
        algorithm="physical Pauli columns; exact integer inverse Walsh",
        threshold_tolerance=5e-6,
        root_bits=36,
        training_steps=0,
        random_samples=0,
        paper_reproduced=False,
        comparisons=rows,
        runs=runs,
        cat_network_single_layer=network,
        figure8_status="unchanged; prior continuous-curve mismatch retained",
        note36_status="3x5 discrepancy retained; 5x3 within tolerance",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, separators=(",", ":"), allow_nan=False) + "\n"
    )
    with args.output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(result["comparisons"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(result["comparisons"])
    print(json.dumps(result["comparisons"], ensure_ascii=False))


if __name__ == "__main__":
    main()
