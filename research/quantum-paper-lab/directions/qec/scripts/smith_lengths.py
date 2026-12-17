"""High precision finite length check for Smith--Smolin Fig. 1."""

import argparse
import csv
import json
from math import comb
from functools import lru_cache
from decimal import Decimal, localcontext
from pathlib import Path


MAX_M = 128
P_MAX = Decimal("0.3")
RATIOS = ("qx_over_qz_9", "qz_over_qx_9")
TARGETS = (32, 33, 34, 36)


def h2(x):
    if x == 0 or x == 1:
        return Decimal(0)
    return -(x * x.ln() + (1 - x) * (1 - x).ln()) / Decimal(2).ln()


def probabilities(p, ratio_name):
    ratio = Decimal(1) / 9 if ratio_name == "qx_over_qz_9" else Decimal(9)
    qx = 2 * p / ((1 + ratio) + ((1 + ratio) ** 2 - 4 * ratio * p).sqrt())
    return qx, ratio * qx


@lru_cache(maxsize=None)
def multiplicities(m):
    return tuple(comb(m, w) // (2 if 2 * w == m else 1) for w in range(m // 2 + 1))


def repetition_rate(m, p, ratio_name):
    if p == 0:
        return Decimal(1) / m
    qx, qz = probabilities(p, ratio_name)
    # P(low)/P(high) is an integer power of the single-bit odds.
    odds = qx / (1 - qx)
    log_inv_odds = -odds.ln()
    high = (1 - qx) ** m
    conditional = Decimal(0)
    for w, mult in enumerate(multiplicities(m)):
        gap = m - 2 * w
        small = odds**gap
        conditional += (
            mult * high * ((1 + small) * (1 + small).ln() + gap * log_inv_odds * small)
        )
        high *= odds
    z = (1 - 2 * qz) ** m
    phase = ((1 + z) * (1 + z).ln() + (1 - z) * (1 - z).ln()) / 2
    return (phase - conditional) / (Decimal(2).ln() * m)


def direct_rate(m, p, ratio_name):
    # Independent cross-check using the two class probabilities directly.
    qx, qz = probabilities(p, ratio_name)
    conditional = Decimal(0)
    for w in range(m // 2 + 1):
        a = qx**w * (1 - qx) ** (m - w)
        b = qx ** (m - w) * (1 - qx) ** w
        conditional += comb(m, w) * (a + b) * h2(b / (a + b)) / (2 if 2 * w == m else 1)
    parity = (1 - (1 - 2 * qz) ** m) / 2
    return (1 - conditional - h2(parity)) / m


def hashing_rate(p, ratio_name):
    qx, qz = probabilities(p, ratio_name)
    return 1 - h2(qx) - h2(qz)


def root_for(m, ratio_name):
    lo, hi = Decimal(0), P_MAX
    flo, fhi = repetition_rate(m, lo, ratio_name), repetition_rate(m, hi, ratio_name)
    if not flo > 0 > fhi:
        return None
    for _ in range(128):
        mid = (lo + hi) / 2
        fm = repetition_rate(m, mid, ratio_name)
        if fm > 0:
            lo, flo = mid, fm
        else:
            hi, fhi = mid, fm
    return {"root": (lo + hi) / 2, "lo": lo, "hi": hi, "f_lo": flo, "f_hi": fhi}


def fmt(x):
    return format(x, ".45g")


def calculate():
    output = {
        "paper": "Smith & Smolin, arXiv:quant-ph/0604107v2, Fig. 1, p. 3",
        "scope": "finite check only: p<=0.3 and integer m=1..128",
        "precision_digits": 110,
        "iterations_per_root": 128,
        "figure_caption_threshold": "0.295 +/- 0.0005",
        "hashing_caption_upper_bound": "0.274",
        "paper_reproduced": False,
        "interpretations": {},
    }
    rows = []
    with localcontext() as ctx:
        ctx.prec = 110
        for ratio in RATIOS:
            roots = {m: root_for(m, ratio) for m in range(1, MAX_M + 1)}
            valid = [(v["root"], m) for m, v in roots.items() if v]
            ranked = sorted(valid, reverse=True)
            best, second = ranked[:2]
            at_threshold = {
                str(m): {
                    "root": fmt(roots[m]["root"]),
                    "difference_from_best": fmt(roots[m]["root"] - best[0]),
                }
                for m in (*TARGETS, best[1], second[1])
            }
            # Independently reevaluate root signs at 150-digit precision around
            # every member within 0.01 of the winner and all requested lengths.
            candidates = sorted(
                {m for value, m in valid if best[0] - value <= Decimal("0.01")}
                | set(TARGETS)
                | {best[1], second[1]}
            )
            checks = {}
            with localcontext() as hi_ctx:
                hi_ctx.prec = 150
                for m in candidates:
                    z = roots[m]
                    low = direct_rate(m, z["lo"], ratio)
                    high = direct_rate(m, z["hi"], ratio)
                    checks[str(m)] = {
                        "lo_rate": fmt(low),
                        "hi_rate": fmt(high),
                        "bracket_width": fmt(z["hi"] - z["lo"]),
                        "signs_valid": low > 0 > high,
                    }
            hashing = roots[1]  # m=1 is the hashing expression.
            hashing_root = hashing["root"]
            ordered = [
                {
                    "m": m,
                    "threshold": fmt(v["root"]),
                    "bracket_lo": fmt(v["lo"]),
                    "bracket_hi": fmt(v["hi"]),
                    "rate_lo": fmt(v["f_lo"]),
                    "rate_hi": fmt(v["f_hi"]),
                    "valid_positive_to_nonpositive_bracket": v["f_lo"] > 0 > v["f_hi"],
                }
                for m, v in roots.items()
                if v
            ]
            output["interpretations"][ratio] = {
                "length_count": MAX_M,
                "positive_rate_lengths": len(valid),
                "best": {"m": best[1], "threshold": fmt(best[0])},
                "second": {"m": second[1], "threshold": fmt(second[0])},
                "best_minus_second": fmt(best[0] - second[0]),
                "requested_lengths": at_threshold,
                "hashing_threshold": fmt(hashing_root),
                "hashing_below_0_274": hashing_root < Decimal("0.274"),
                "best_within_caption_tolerance": abs(best[0] - Decimal("0.295"))
                <= Decimal("0.0005"),
                "independent_150_digit_checks": checks,
                "all_roots": ordered,
                "bracket_sign_self_test": all(
                    x["valid_positive_to_nonpositive_bracket"] for x in ordered
                ),
                "possible_first_place_candidates": candidates,
            }
            for m, v in roots.items():
                if v:
                    rows.append(
                        {
                            "ratio_interpretation": ratio,
                            "m": m,
                            "threshold": fmt(v["root"]),
                            "bracket_lo": fmt(v["lo"]),
                            "bracket_hi": fmt(v["hi"]),
                            "rate_lo": fmt(v["f_lo"]),
                            "rate_hi": fmt(v["f_hi"]),
                            "difference_from_best": fmt(v["root"] - best[0]),
                            "is_best": m == best[1],
                            "is_second": m == second[1],
                        }
                    )
    return output, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data, rows = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    fields = list(rows[0])
    with args.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
