"""Finite scans of the near-pure-flip asymptotic claim in Smith--Smolin."""

import argparse
import csv
import json
import math
from pathlib import Path

QZS = (0.01, 0.005, 0.002, 0.001)
LN2 = math.log(2)


def h2(p):
    if p <= 0 or p >= 1:
        return 0.0
    return (-p * math.log(p) - (1 - p) * math.log1p(-p)) / LN2


def binom_logpmf(m, k, p):
    return (
        math.lgamma(m + 1)
        - math.lgamma(k + 1)
        - math.lgamma(m - k + 1)
        + k * math.log(p)
        + (m - k) * math.log1p(-p)
    )


def hx(m, qx):
    """Average the posterior uncertainty of paired complementary strings."""
    a = math.log((1 - qx) / qx)

    def term(k):
        odds = math.exp(-abs((m - 2 * k) * a))
        return math.exp(binom_logpmf(m, k, qx)) * h2(odds / (1 + odds))

    return math.fsum(term(k) for k in range(m + 1))


def solve_qx(qz):
    lo, hi = 1e-12, 0.5
    for _ in range(80):
        mid = (lo + hi) / 2
        if h2(mid) + h2(qz) > 1:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def values(qz, m, qx):
    phase = (1 - (1 - 2 * qz) ** m) / 2
    entropy = hx(m, qx)
    conditional = entropy + h2(phase)
    rate = (1 - conditional) / m
    return phase, entropy, conditional, rate


def calculate(qzs=QZS):
    rows = []
    summaries = []
    for qz in qzs:
        qx = solve_qx(qz)
        n = round(2 / qz)
        scan = [(m, *values(qz, m, qx)) for m in range(1, n + 1)]
        e = min(scan, key=lambda x: (x[3], x[0]))
        r = max(scan, key=lambda x: (x[4], -x[0]))
        rule = min(scan, key=lambda x: (abs(x[0] - 1 / qz), x[0]))
        asym = 2 * qz * math.log(1 / qz) / math.log(math.log(1 / qz))
        for label, item in (("entropy_min", e), ("rate_max", r), ("inverse_qz", rule)):
            m, phase, hxv, cond, rate = item
            rows.append(
                dict(
                    qz=qz,
                    point=label,
                    m=m,
                    qx=qx,
                    phase_error=phase,
                    hx=hxv,
                    conditional_entropy=cond,
                    rate_per_physical_bit=rate,
                    asymptotic_rate=asym,
                    rate_difference=rate - asym,
                    rate_ratio=rate / asym,
                    one_bit_ceiling=1 / m,
                )
            )
        # m>n: H_Z increases and every block carries at most one bit.
        tail_h = h2((1 - (1 - 2 * qz) ** (n + 1)) / 2)
        tail_r = 1 / (n + 1)
        summaries.append(
            dict(
                qz=qz,
                tail_entropy_lower=tail_h,
                tail_rate_upper=tail_r,
                tail_excluded=tail_h > e[3] and tail_r < r[4],
                qx=qx,
                m_count=n,
                entropy_min_m=e[0],
                minimum_conditional_entropy=e[3],
                maximum_rate_m=r[0],
                maximum_rate=r[4],
                inverse_qz_m=rule[0],
                asymptotic_rate=asym,
                maximum_rate_difference=r[4] - asym,
                maximum_rate_ratio=r[4] / asym,
            )
        )
    return {
        "paper": "Smith & Smolin, arXiv:quant-ph/0604107v2 p.3",
        "source": "https://arxiv.org/pdf/quant-ph/0604107v2#page=3",
        "model": "px=qx(1-qz), py=qx*qz, pz=qz(1-qx); h2(qx)+h2(qz)=1; Z repetition code phase error [1-(1-2qz)^m]/2; H_X is the conditional entropy from complementary strings/syndrome, evaluated as Binomial(m,qx) expectation.",
        "metrics": {
            "primary": "(1-H_X-H2(qz_logical))/m; separately minimize H_X+H2(qz_logical)",
            "paper_asymptotic": "2 qz ln(1/qz)/ln ln(1/qz)",
        },
        "baseline": "Hashing boundary h2(qx)+h2(qz)=1; finite-m comparisons use the paper's stated asymptotic rate.",
        "budget": {
            "qz": list(qzs),
            "m": "1..2/qz inclusive",
            "hashing_root_solves_per_qz": 1,
            "threshold_search_per_m": False,
            "training": 0,
            "sampling": 0,
        },
        "selection": "Report global finite-grid entropy minimum, maximum per physical-bit rate, and nearest integer to 1/qz independently. No threshold-optimal claim is inferred.",
        "tolerance": "No self-defined pass tolerance; finite scans do not prove the asymptotic limit.",
        "results": summaries,
        "representative_points": rows,
    }


def write(output, data):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.DictWriter(
            f, fieldnames=list(data["representative_points"][0]), lineterminator="\n"
        )
        w.writeheader()
        w.writerows(data["representative_points"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True)
    a = p.parse_args()
    write(a.output, calculate())
