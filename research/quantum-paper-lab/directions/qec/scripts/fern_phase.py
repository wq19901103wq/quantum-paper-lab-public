"""Independent posterior enumeration for Fern's Steane pure-phase threshold."""
import argparse
import csv
import itertools
import json
import math
from pathlib import Path

import fern_phase_two as level2

RESULTS = Path(__file__).resolve().parents[1] / "results"
PAPER = {"critical_p_percent": 10.963, "minimum_entropy_bits": 0.4988,
         "maximum_entropy_bits": 0.9976}
TOL_P = 0.0005
TOL_H = 0.00005
COLS = range(1, 8)


def h2(x):
    if x <= 0 or x >= 1:
        return 0.0
    return -x*math.log2(x)-(1-x)*math.log2(1-x)


def posterior(p):
    """Return probability, P(logical=1 | syndrome) for each of 8 syndromes."""
    masses = [[0.0, 0.0] for _ in range(8)]
    for bits in itertools.product((0, 1), repeat=7):
        s = 0
        for b, col in zip(bits, COLS):
            if b:
                s ^= col
        prob = math.prod(p if b else 1-p for b in bits)
        masses[s][sum(bits) & 1] += prob
    return [(a+b, b/(a+b) if a+b else 0.0) for a, b in masses]


def axis_entropy(p):
    return math.fsum(w*h2(min(q, 1-q)) for w, q in posterior(p))


def root(target):
    lo, hi = 1e-8, 0.25
    for _ in range(55):
        mid = (lo+hi)/2
        if axis_entropy(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def invert_entropy(h):
    lo, hi = 0.0, 0.5
    for _ in range(55):
        mid = (lo + hi) / 2
        if h2(mid) < h:
            lo = mid
        else:
            hi = mid
    return 100 * (lo + hi) / 2


def joint_interval():
    # All three rounding intervals constrain the same (unrounded) p, in percent.
    p = PAPER["critical_p_percent"]
    lower, upper = [p - TOL_P], [p + TOL_P]
    for label, n in (("minimum_entropy_bits", 1), ("maximum_entropy_bits", 2)):
        lower.append(invert_entropy((PAPER[label] - TOL_H) / n))
        upper.append(invert_entropy((PAPER[label] + TOL_H) / n))
    return max(lower), min(upper)


def finite_levels():
    roots = {1: 100 * root(0.5), 2: 100 * level2.root()}
    for series in ("bits", "high"):
        path = RESULTS / ("fern-steane-" + series + "-20261217") / "comparison.csv"
        with path.open(encoding="utf-8") as src:
            for row in csv.DictReader(src):
                k = int(row["level"])
                archived = float(row["calculated_percent"])
                estimate = roots.get(k, archived)
                ref = float(row.get("paper_percent") or row["target_percent"])
                yield dict(level=k, source="enumeration" if k in roots else "archive",
                           root_pct=estimate, delta_from_archive_pp=estimate - archived if k in roots else None,
                           table_IV_pct=ref, delta_pp=estimate - ref,
                           se_pp=float(row["se_pp"]) if "se_pp" in row else None)


def calculate():
    p = PAPER["critical_p_percent"] / 100
    phase = h2(p)
    pauli = ((1-p)**2, p-p*p, p*p, p-p*p)
    joint = -math.fsum(x*math.log2(x) for x in pauli if x)
    low, high = joint_interval()
    rows = []

    def compare(kind, label, paper, value, tolerance):
        rows.append(dict(comparison=kind, quantity=label, paper=paper, value=value,
                         difference=value-paper, tolerance=tolerance, within=abs(value-paper) <= tolerance))

    for label, value in (("minimum_entropy_bits", phase), ("maximum_entropy_bits", joint)):
        compare("substitution", label, PAPER[label], value, TOL_H)
    levels = list(finite_levels())
    if [row["level"] for row in levels] != list(range(8)):
        raise ValueError("need one record for each level 0 through 7")
    for row in levels:
        if row["source"] == "enumeration":
            compare("table_IV", "level_%s_percent" % row["level"], row["table_IV_pct"], row["root_pct"], 5e-9)
    return dict(paper="quant-ph/0703258v3, pp. 4–5, Table IV and section IX",
                paper_reproduced=False, printed_p_percent=PAPER["critical_p_percent"],
                joint_p_interval_percent=[low, high], compatible=low <= high,
                pure_phase_limit_percent=None, comparisons=rows,
                syndrome_posterior_at_printed_p=posterior(p),
                single_axis_bits_at_printed_p=[axis_entropy(p), level2.axis_entropy(p)],
                finite_H_half_diagnostic=levels)


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)+"\n", encoding="utf-8")
    rows = data["comparisons"]
    with path.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    write(parser.parse_args().output, calculate())
