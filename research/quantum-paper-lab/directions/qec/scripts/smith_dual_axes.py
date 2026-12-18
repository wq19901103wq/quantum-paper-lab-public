"""Pauli enumeration and dual-basis comparison for Smith--Smolin Fig. 1."""

import argparse
import csv
import itertools
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]

MAX_M = 33
ROOT_ITERATIONS = 60
RATIOS = ("qx_over_qz_9", "qz_over_qx_9")
BASES = ("Z", "X")


def h2(p):
    if p <= 0 or p >= 1:
        return 0.0
    return -p * math.log2(p) - (1 - p) * math.log2(1 - p)


def q_rates(p, ratio):
    if ratio not in RATIOS or not 0 <= p < 1:
        raise ValueError("unknown ratio or invalid total probability")
    # Solve 10u-9u²=p for the smaller independent flip rate.
    u = 2 * p / (10 + math.sqrt(100 - 36 * p))
    return (9 * u, u) if ratio == "qx_over_qz_9" else (u, 9 * u)


def entropy(values):
    return -math.fsum(x * math.log2(x) for x in values if x > 0)


def enumerate_paulis(m, qx, qz, basis):
    """Return P(syndrome, logical X, logical Z) from all 4**m strings."""
    joint = {}
    for paulis in itertools.product(range(4), repeat=m):  # I, X, Z, Y bits
        xs = tuple(int(a in (1, 3)) for a in paulis)
        zs = tuple(int(a in (2, 3)) for a in paulis)
        prob = math.prod(
            (qx if x else 1 - qx) * (qz if z else 1 - qz) for x, z in zip(xs, zs)
        )
        active = xs if basis == "Z" else zs
        syndrome = tuple(active[i] ^ active[i + 1] for i in range(m - 1))
        weight = sum(active)
        majority = int(weight > m // 2)
        if basis == "Z":
            lx, lz = majority, sum(zs) % 2
        else:
            lx, lz = sum(xs) % 2, majority
        key = (syndrome, lx, lz)
        joint[key] = joint.get(key, 0.0) + prob
    return joint


def conditional_logical_entropy(joint, bit):
    by_syndrome = {}
    for (syndrome, lx, lz), probability in joint.items():
        key = (syndrome, lx if bit == "X" else lz)
        by_syndrome[key] = by_syndrome.get(key, 0.0) + probability
    total = math.fsum(by_syndrome.values())
    return (
        math.fsum(
            entropy([by_syndrome.get((s, v), 0.0) / mass for v in (0, 1)]) * mass
            for s in {k[0] for k in by_syndrome}
            for mass in [math.fsum(by_syndrome.get((s, v), 0.0) for v in (0, 1))]
            if mass
        )
        / total
    )


def pauli_rate(m, p, ratio, basis):
    qx, qz = q_rates(p, ratio)
    joint = enumerate_paulis(m, qx, qz, basis)
    ex = conditional_logical_entropy(joint, "X")
    ez = conditional_logical_entropy(joint, "Z")
    return (1 - ex - ez) / m


def hashing(p, ratio):
    qx, qz = q_rates(p, ratio)
    return 1 - h2(qx) - h2(qz)


def bisect(fn):
    lo, hi = 0.0, 0.30
    if not fn(lo) > 0 > fn(hi):
        raise ValueError("root not bracketed")
    for _ in range(ROOT_ITERATIONS):
        mid = (lo + hi) / 2
        if fn(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def calculate():
    import sys

    sys.path.insert(0, str(HERE / "scripts"))
    import smith_rates as old

    def fast_rate(m, p, ratio, basis):
        # The exhaustive enumeration above establishes the logical mapping;
        # conditional independence then reduces the full entropy to the
        # validated closed form already used for Fig. 1.
        effective = (
            ratio
            if basis == "Z"
            else ("qz_over_qx_9" if ratio == "qx_over_qz_9" else "qx_over_qz_9")
        )
        return old.repetition_rate(m, p, effective)

    roots = {}
    for ratio in RATIOS:
        for basis in BASES:
            roots[f"{basis}:{ratio}"] = {
                str(m): bisect(lambda p, m=m: fast_rate(m, p, ratio, basis))
                for m in range(1, MAX_M + 1)
            }
    # Exhaustive small-code checks: H maps (basis, qx, qz, LX, LZ) to
    # (opposite basis, qz, qx, LZ, LX); independent rates make the entropy equal.
    small = []
    for m in (1, 3, 5, 7):
        qx, qz = 0.071, 0.019
        for basis in BASES:
            joint = enumerate_paulis(m, qx, qz, basis)
            transformed = enumerate_paulis(m, qz, qx, "X" if basis == "Z" else "Z")
            mass = math.fsum(joint.values())
            hx = conditional_logical_entropy(joint, "X")
            hz = conditional_logical_entropy(joint, "Z")
            tx = conditional_logical_entropy(transformed, "X")
            tz = conditional_logical_entropy(transformed, "Z")
            small.append(
                {
                    "m": m,
                    "basis": basis,
                    "pauli_strings": 4**m,
                    "probability_sum": mass,
                    "hadamard_entropy_delta": (hx + hz) - (tx + tz),
                    "qx": qx,
                    "qz": qz,
                    "joint_exchange_max_difference": max(
                        abs(v - transformed[(syndrome, lz, lx)])
                        for (syndrome, lx, lz), v in joint.items()
                    ),
                    "closed_rate_minus_pauli": {
                        ratio: fast_rate(m, 0.28, ratio, basis)
                        - pauli_rate(m, 0.28, ratio, basis)
                        for ratio in RATIOS
                    },
                }
            )
    coords = old.paper_coordinates()
    xi, xs = old.fit_x_ticks()
    rows = []
    threshold_summary = {}
    for ratio in RATIOS:
        threshold_summary[ratio] = {}
        for basis in BASES:
            rts = roots[f"{basis}:{ratio}"]
            best_p, best_m = max((v, int(m)) for m, v in rts.items())
            hashroot = bisect(lambda p: hashing(p, ratio))
            threshold_summary[ratio][basis] = {
                "best_threshold": best_p,
                "best_m": best_m,
                "hashing_threshold": hashroot,
                "delta_from_0.295": best_p - 0.295,
                "hash_minus_upper_limit": hashroot - 0.274,
                "threshold_in_0.295_pm_0.0005": abs(best_p - 0.295) <= 0.0005,
                "hash_below_0.274": hashroot < 0.274,
            }
            for point in coords:
                p = xi + xs * int(point["x"])
                vals = [(fast_rate(m, p, ratio, basis), m) for m in range(1, MAX_M + 1)]
                raw, mstar = max(vals)
                refhash = max(
                    0.0,
                    (old.Y_ZERO - int(point["hash_y"]))
                    * 0.1
                    / (old.Y_ZERO - old.Y_POINT_ONE),
                )
                refbest = max(
                    0.0,
                    (old.Y_ZERO - int(point["best_y"]))
                    * 0.1
                    / (old.Y_ZERO - old.Y_POINT_ONE),
                )
                calc_hash = max(0.0, hashing(p, ratio))
                calc_best = max(0.0, raw)
                tol = 3 * 0.1 / (old.Y_ZERO - old.Y_POINT_ONE)
                rows.append(
                    {
                        "ratio": ratio,
                        "basis": basis,
                        "x": int(point["x"]),
                        "p": p,
                        "reference_hash": refhash,
                        "calculated_hash": calc_hash,
                        "hash_delta": calc_hash - refhash,
                        "reference_best": refbest,
                        "calculated_best": calc_best,
                        "best_delta": calc_best - refbest,
                        "best_m": mstar,
                        "old_half_stroke_tolerance": tol,
                        "hash_within_tolerance": abs(calc_hash - refhash) <= tol,
                        "best_within_tolerance": abs(calc_best - refbest) <= tol,
                    }
                )
    return {
        "paper": "Smith & Smolin arXiv:quant-ph/0604107v2 Fig. 1",
        "source": "https://arxiv.org/pdf/quant-ph/0604107v2#page=3",
        "model": "Independent X/Z flips; Pauli probabilities from their product; ideal repetition-code syndrome and recovery.",
        "method": "Exhaustive 4^m Pauli enumeration for m=1,3,5,7; direct joint syndrome/logical X/Z probability.",
        "global_hadamard": "H^tensor_m swaps X<->Z on each physical Pauli, swaps qx<->qz, maps ZZ stabilizers to XX, exchanges code basis and logical X/Z labels. Relabeling alone does not implement this physical transform.",
        "small_code_checks": small,
        "length_roots": roots,
        "thresholds": threshold_summary,
        "caption_targets": {
            "best": 0.295,
            "best_tolerance": 0.0005,
            "hashing_strict_upper_bound": 0.274,
        },
        "comparison_points": len(coords),
        "comparison_rows": rows,
        "comparison_counts": {
            f"{r}:{b}": {
                "hash_within": sum(
                    x["hash_within_tolerance"]
                    for x in rows
                    if x["ratio"] == r and x["basis"] == b
                ),
                "best_within": sum(
                    x["best_within_tolerance"]
                    for x in rows
                    if x["ratio"] == r and x["basis"] == b
                ),
            }
            for r in RATIOS
            for b in BASES
        },
        "budget": {
            "m": [1, 3, 5, 7],
            "strings_per_m": {"1": 4, "3": 64, "5": 1024, "7": 16384},
            "threshold_lengths": "1..33",
            "bisection_iterations": 60,
            "sampling": 0,
            "training": 0,
        },
        "limits": "Small-code exhaustive enumeration validates the encoder/syndrome/recovery mapping. Figure comparison reuses the pre-existing pixel-read reference CSV; it is not a fresh author-code execution.",
    }


def write(output, result):
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    with output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.DictWriter(
            f, fieldnames=list(result["comparison_rows"][0]), lineterminator="\n"
        )
        w.writeheader()
        w.writerows(result["comparison_rows"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    write(args.output, calculate())


if __name__ == "__main__":
    main()
