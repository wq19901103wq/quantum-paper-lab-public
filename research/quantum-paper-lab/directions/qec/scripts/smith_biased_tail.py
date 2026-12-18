"""Exclude longer repetitions by bounding paired entropy at a fixed qx."""

import argparse, csv, json, math
from decimal import Decimal, localcontext
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ARCHIVE = HERE / "results/smith-biased-zero-20261218/metrics.json"
START, LAYERS = 400, 36
SCALE = 10**36
RADIUS = F(2, 10**10)


@lru_cache(maxsize=2048)
def scaled_log(n):
    # Correctly rounded ln of an exact positive integer. Absolute error
    # after scaling is < 1e-8 (even when ln n has five integer digits).
    if not 0 < n or n.bit_length() > 32000:
        raise ValueError("log argument out of range")
    with localcontext() as ctx:
        ctx.prec = 50
        return int(Decimal(n).ln() * SCALE)


def entropy_mass(a, b):
    """Enclose (a+b)*h(a/(a+b)) in nats times SCALE for integer masses."""
    v = (a + b) * scaled_log(a + b) - a * scaled_log(a) - b * scaled_log(b)
    error = 4 * (a + b)
    return max(0, v - error), v + error


@lru_cache(maxsize=1024)
def gap_mass(gap, a, b):
    return entropy_mass(a**gap, b**gap)


def paired_bounds(m, qx, layers=None):
    """Sum complementary pairs from the central weight outwards."""
    a = qx.numerator
    b = qx.denominator - a
    lo = hi = 0
    for j in range(m // 2 + 1 if layers is None else layers):
        w = m // 2 - j
        if w < 0:
            raise ValueError("too many layers")
        gap = m - 2 * w
        low, high = gap_mass(gap, a, b)
        factor = (math.comb(m, w) // (2 if gap == 0 else 1)) * (a * b) ** w
        lo += factor * low
        hi += factor * high
    den = SCALE * (a + b) ** m
    return F(lo, den), F(hi, den)


def defect_bounds(m, qz):
    u = (1 - 2 * qz) ** m
    d, n = u.denominator, u.numerator
    lo, hi = entropy_mass(d + n, d - n)
    return F(scaled_log(2) - 2, SCALE) - F(hi, 2 * d * SCALE), F(
        scaled_log(2) + 2, SCALE
    ) - F(lo, 2 * d * SCALE)


def signed_bounds(m, qx, qz):
    low, high = paired_bounds(m, qx)
    dl, dh = defect_bounds(m, qz)
    return (dl - high) / m, (dh - low) / m


def central_ratio(m, qx, qz, layers=1):
    v = (1 - 2 * qz) ** (2 * m)
    defect_upper = v / (2 * (1 - v))
    return paired_bounds(m, qx, layers)[0] / defect_upper


def growth(m, qx, qz):
    return 4 * qx * (1 - qx) / (1 - 2 * qz) ** 4 * F(m + 1, m + 2)


def analyze(qz, champion_qx, winner):
    qx = champion_qx - RADIUS
    rows = []
    for m in range(1, START):
        low, high = signed_bounds(m, qx, qz)
        ok = low > 0 if m == winner else high < 0
        rows.append(
            dict(
                m=m,
                rate_lower_nats=float(low),
                rate_upper_nats=float(high),
                expected_positive=m == winner,
                passed=ok,
            )
        )
    upper = signed_bounds(winner, champion_qx + RADIUS, qz)[1]
    tail = []
    for m in (START, START + 1):
        ratio = central_ratio(m, qx, qz, LAYERS)
        factor = growth(m, qx, qz)
        tail.append(
            dict(
                m=m,
                ratio_lower=float(ratio),
                growth_lower=float(factor),
                passed=ratio > 1 and factor > 1,
            )
        )
    other = max(
        (r for r in rows if r["m"] != winner), key=lambda r: r["rate_upper_nats"]
    )
    return dict(
        qz=float(qz),
        champion_m=winner,
        champion_qx=float(champion_qx),
        comparison_qx=str(qx),
        length_minus_paper_scale=winner - int(1 / qz),
        finite=rows,
        max_other_upper=other,
        winner_lower_at_left=rows[winner - 1]["rate_lower_nats"],
        winner_upper_at_right=float(upper),
        tail=tail,
        all_lengths_checked=upper < 0 and all(r["passed"] for r in rows + tail),
    )


def calculate():
    old = json.loads(ARCHIVE.read_text(encoding="utf-8"), parse_float=F)
    cases = [
        analyze(r["qz"], r["best_threshold_qx"], r["best_threshold_m"])
        for r in old["results"]
    ]
    return dict(
        paper="Smith & Smolin, arXiv:quant-ph/0604107v2 p.3",
        source="https://arxiv.org/pdf/quant-ph/0604107v2#page=3",
        metric="Largest qx zero-rate root across integer repetition lengths at fixed qz",
        model="Independent X/Z flips; Z repetition. Rate bounds reported in nats per physical bit; same zero as bits.",
        paper_scale="m approximately 1/qz, an approximate scale, not a reported global optimum",
        budget="Use archived best roots, bound signed rates at the left endpoint for m=1..399, recheck winner at right endpoint and bound both infinite tails.",
        radius=float(RADIUS),
        central_layers=LAYERS,
        cases=cases,
        all_long_lengths_excluded=all(c["all_lengths_checked"] for c in cases),
        paper_reproduced=False,
    )


def write(path, data):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with p.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        fields = ["qz", "comparison_qx", *data["cases"][0]["finite"][0]]
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for c in data["cases"]:
            for row in c["finite"]:
                w.writerow(dict(qz=c["qz"], comparison_qx=c["comparison_qx"], **row))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    a = ap.parse_args()
    write(a.output, calculate())
