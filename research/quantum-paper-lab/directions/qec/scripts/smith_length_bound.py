"""Four-layer rational certificate for Smith--Smolin repetition-code lengths."""

import argparse
import csv
import json
from fractions import Fraction as F
from decimal import Decimal, localcontext
from math import comb
from pathlib import Path

NLOG = 18
STARTS = (129, 130)
ARCHIVE = (
    Path(__file__).resolve().parents[1] / "results/smith-lengths-20261218/metrics.json"
)
CASES = (
    ("正文 qx/qz=9", 9, 1, "qx_over_qz_9"),
    ("图注字面 qz/qx=9", 1, 9, "qz_over_qx_9"),
)


def check_scan(scan):
    """Check finite numerical brackets before using the winning lower endpoint."""
    rows = {r["m"]: r for r in scan["all_roots"]}
    if len(scan["all_roots"]) != 128 or set(rows) != set(range(1, 129)):
        raise ValueError("need one bracket per length, m=1..128")
    for r in rows.values():
        if not (
            r["valid_positive_to_nonpositive_bracket"]
            and F(r["rate_lo"]) > 0 > F(r["rate_hi"])
            and 0
            < F(r["bracket_lo"])
            < F(r["threshold"])
            < F(r["bracket_hi"])
            <= F(3, 10)
        ):
            raise ValueError(f"invalid finite bracket m={r['m']}")
    best = scan["best"]
    m = best["m"]
    target = F(rows[m]["bracket_lo"])
    if best["threshold"] != rows[m]["threshold"] or any(
        F(r["bracket_hi"]) >= target for k, r in rows.items() if k != m
    ):
        raise ValueError("finite optimum not separated")
    return target, rows[33]["threshold"]


def ln_bounds(x):
    """Rational lower/upper bounds for ln(x), using 18 positive atanh terms."""
    x = F(x)
    if x <= 0:
        raise ValueError("log argument must be positive")
    e = 0
    y = x
    while y >= 2:
        y /= 2
        e += 1
    while y < 1:
        y *= 2
        e -= 1

    def series(v):
        t = (v - 1) / (v + 1)
        s = sum((t ** (2 * k + 1)) / (2 * k + 1) for k in range(NLOG))
        lo = 2 * s
        tail = 2 * t ** (2 * NLOG + 1) / ((2 * NLOG + 1) * (1 - t * t))
        return lo, lo + tail

    l2, u2 = series(F(2))
    ly, uy = series(y)
    return (e * l2 + ly, e * u2 + uy) if e >= 0 else (e * u2 + ly, e * l2 + uy)


def entropy_lower(r):
    """Lower bound for binary entropy in nats, divided by ln(2) upper bound."""
    if not 0 < r < 1:
        raise ValueError("probability must be strictly between zero and one")
    _, lnr = ln_bounds(r)
    _, lnq = ln_bounds(1 - r)
    _, ln2_hi = ln_bounds(F(2))
    return (-r * lnr - (1 - r) * lnq) / ln2_hi


def four_layer_lower(m, qx):
    """Four central complementary-pair contributions to H(X|syndrome)."""
    odds = qx / (1 - qx)
    total = F(0)
    terms = []
    for j in range(4):
        w = m // 2 - j
        gap = m - 2 * w
        # Pair class mass, with the even central complement counted once.
        mass = F(comb(m, w)) * (
            qx**w * (1 - qx) ** (m - w) + qx ** (m - w) * (1 - qx) ** w
        )
        if gap == 0:
            mass /= 2
        prob = odds**gap / (1 + odds**gap)
        term = mass * entropy_lower(prob)
        total += term
        terms.append(term)
    return total, terms


def display(value):
    with localcontext() as ctx:
        ctx.prec = 50
        return format(Decimal(value.numerator) / Decimal(value.denominator), ".40g")


def make_case(name, nx, nz, scan):
    target, threshold_33 = check_scan(scan)
    # qx:n and qz:n are exact rational proportions. Search downward on a
    # 10^-12 grid until the exact p is below the archived root bracket.
    with localcontext() as ctx:
        ctx.prec = 60
        td = Decimal(target.numerator) / Decimal(target.denominator)
        t0 = (Decimal(10) - (Decimal(100) - Decimal(36) * td).sqrt()) / Decimal(18)
        n = int(t0 * Decimal(10**12))
    while True:
        qx, qz = F(nx * n, 10**12), F(nz * n, 10**12)
        p = qx + qz - qx * qz
        if p < target:
            break
        n -= 1
    a = qx * (1 - qx)
    b = (1 - 2 * qz) ** 2
    entries = []
    for m in STARTS:
        lower, terms = four_layer_lower(m, qx)
        phase_upper = b**m  # D_Z <= b^m
        ratio_lower = lower / phase_upper
        entries.append(
            {
                "m": m,
                "p": display(p),
                "conditional_entropy_lower": display(lower),
                "phase_defect_upper": display(phase_upper),
                "ratio_lower": display(ratio_lower),
                "positive_terms": all(t > 0 for t in terms),
                "four_term_bounds": [display(t) for t in terms],
                "strict_negative": lower > phase_upper,
            }
        )
    # The least two-step growth across the four fixed offsets is at the
    # central layer; retain the exact central recurrence at both parities.
    growth_factor = a / (b * b)
    recurrences = {}
    recurrence_decimals = {}
    for m in STARTS:
        w = m // 2
        factor = F(m + 2, 1) * F(m + 1, 1) / (F(w + 1) * F(m + 1 - w))
        recurrences[str(m)] = str(growth_factor * factor)
        recurrence_decimals[str(m)] = display(growth_factor * factor)
    return {
        "direction": name,
        "qx": str(qx),
        "qz": str(qz),
        "p": str(p),
        "archived_best_bracket_lo": str(target),
        "m33_threshold": threshold_33,
        "m33_minus_caption": display(F(threshold_33) - F("0.295")),
        "hashing_threshold": scan["hashing_threshold"],
        "hashing_below_caption_bound": F(scan["hashing_threshold"]) < F("0.274"),
        "growth_above_one": all(F(v) > 1 for v in recurrences.values()),
        "noise_ratio_valid": 0 < qx < F(1, 2)
        and 0 < qz < F(1, 2)
        and qx * nz == qz * nx,
        "p_strictly_below_archived_bracket": p < target,
        "a": str(a),
        "b": str(b),
        "four_layer_start_values": entries,
        "central_two_step_growth_lower_bounds": recurrences,
        "central_two_step_growth_decimal": recurrence_decimals,
        "method": "exact Fraction probability construction; 18-term positive atanh log lower series with rational tail upper bound; compare four-layer H_X lower bound directly to D_Z <= b^m",
    }


def calculate():
    scans = json.loads(ARCHIVE.read_text(encoding="utf-8"))["interpretations"]
    cases = [make_case(name, nx, nz, scans[key]) for name, nx, nz, key in CASES]
    return {
        "paper": "Smith & Smolin, arXiv:quant-ph/0604107v2, Fig. 1, p. 3",
        "scope": "four-layer certificates for 0 <= p <= 0.3, all m >= 129 (odd/even starts); does not alter archived m<=128 scan",
        "log_series_terms": NLOG,
        "finite_champions": {name: scans[key]["best"] for name, _, _, key in CASES},
        "cases": cases,
        "all_certificates_strict": all(
            case["p_strictly_below_archived_bracket"]
            and case["growth_above_one"]
            and case["noise_ratio_valid"]
            and all(
                row["strict_negative"] and row["positive_terms"]
                for row in case["four_layer_start_values"]
            )
            for case in cases
        ),
        "paper_reproduced": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with args.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "direction",
                "m",
                "qx",
                "qz",
                "p",
                "four_layer_HX_lower",
                "DZ_upper_b_pow_m",
                "ratio_lower",
                "strict_negative",
            ]
        )
        for case in data["cases"]:
            for row in case["four_layer_start_values"]:
                writer.writerow(
                    [
                        case["direction"],
                        row["m"],
                        case["qx"],
                        case["qz"],
                        row["p"],
                        row["conditional_entropy_lower"],
                        row["phase_defect_upper"],
                        row["ratio_lower"],
                        row["strict_negative"],
                    ]
                )


if __name__ == "__main__":
    main()
