"""Replay Fig. 3 and test whether archived EPS knots explain Table II."""
import argparse
import csv
import itertools
import json
from pathlib import Path

from shor_smolin import TABLE_II, TOLERANCE, threshold, yield_rate
from shor_smolin_figure import ARCHIVE, EPS, compare, points

# A is the out-of-frame start. B and C are the first two positive knots
# identified in the archived path analysis, before the intervening vertices.
KNOTS = {1: ((891, 19087), (917, 1466), (944, 1353)),
         3: ((652, 19087), (678, 1806), (705, 1584)),
         5: ((599, 19087), (625, 1861), (652, 1706)),
         7: ((625, 19087), (652, 2085), (678, 1872))}
SOURCES = ARCHIVE.parent.parent / "shor-common-roots-20261218/sources.json"


def fidelity(x):
    return 0.8095 + (x - 572) * 0.0055 / 1461


def rate(y):
    return 10 ** (-1 - (y - 601) * 5 / 1744)


def zero(f1, d1, f2, d2):
    return f1 - d1 * (f2 - f1) / (d2 - d1)


def estimate(k, a, b, method, padding):
    x1, y1 = a
    x2, y2 = b
    f1, f2 = fidelity(x1), fidelity(x2)
    fa = (fidelity(x1 - .5), fidelity(x1 + .5))
    fb = (fidelity(x2 - .5), fidelity(x2 + .5))
    rb = (rate(y2 + padding), rate(y2 - padding))
    if method == "positive_secant":
        d1, ra = rate(y1), (rate(y1 + padding), rate(y1 - padding))
    elif method == "signed_secant":
        d1, ra = yield_rate(k, f1), tuple(yield_rate(k, f) for f in fa)
    else:
        return f1, *fa
    # Independent coordinate boxes give a conservative envelope. On these
    # boxes the denominator is positive and each partial has constant sign.
    if ra[1] >= rb[0]:
        raise ValueError("yield boxes overlap")
    corners = [zero(*args) for args in itertools.product(fa, ra, fb, rb)]
    return zero(f1, d1, f2, rate(y2)), min(corners), max(corners)


def analyze(eps=None):
    with ARCHIVE.open(newline="") as stream:
        archived = [(int(k), float(x), float(y)) for k, x, y in list(csv.reader(stream))[1:]]
    original = [(k, float(x), float(y)) for k, x, y in points(eps)] if eps else archived
    if original != archived:
        raise ValueError("EPS extraction differs from archived coordinates")
    sources = json.loads(SOURCES.read_text())
    if sources[1]["figure_sha256"] != EPS:
        raise ValueError("source manifest differs from v2 EPS")
    rows, counts = [], {}
    for k, x, y in original:
        _, _, _, f, paper, local, delta, dy, passed = compare(k, x, y)
        counts[k] = counts.get(k, 0) + passed
        rows.append(dict(kind="figure", k=k, x=x, y=y, f=f, paper=paper, local=local,
                         delta=delta, dy=dy, passed=passed))
    later_matches = 0
    for (k, paper), old, later in zip(TABLE_II, sources[1]["thresholds"], sources[2]["thresholds"], strict=True):
        if paper != float(old):
            raise ValueError("Table II differs from archived source")
        root = threshold(k)
        floor = max(0., yield_rate(k, paper - TOLERANCE))
        later_matches += abs(root - float(later)) <= .000005
        rows.append(dict(kind="table", k=k, paper=paper, local=root, delta=root-paper,
                         passed=abs(root-paper) <= TOLERANCE, nearest_quantum_min=2*floor,
                         truncate_quantum_min=floor))
    for k, (a, b, c) in KNOTS.items():
        if any((k, *p) not in original for p in (b, c)):
            raise ValueError("archived positive knot missing from path")
        for x, y in (b, c):
            _, _, _, f, paper, local, delta, dy, passed = compare(k, x, y)
            rows.append(dict(kind="knot", k=k, x=x, y=y, f=f, paper=paper,
                             local=local, delta=delta, dy=dy, passed=passed))
        paper = dict(TABLE_II)[k]
        for method, p, q in (("positive_secant", b, c), ("signed_secant", a, b),
                             ("zeroed_endpoint", a, b)):
            value, lo, hi = estimate(k, p, q, method, .5)
            _, wide_lo, wide_hi = estimate(k, p, q, method, 2.5)
            rows.append(dict(kind=method, k=k, x=p[0], y=p[1], x2=q[0], y2=q[1],
                             d1=(yield_rate(k, fidelity(p[0])) if method == "signed_secant"
                                 else 0. if method == "zeroed_endpoint" else rate(p[1])),
                             d2=rate(q[1]), paper=paper, local=value, delta=value-paper,
                             passed=abs(value-paper)<=TOLERANCE, lo=lo, hi=hi,
                             wide_lo=wide_lo, wide_hi=wide_hi,
                             overlaps=wide_lo<=paper+TOLERANCE and wide_hi>=paper-TOLERANCE))
    # If all plotted and tabulated D values used a common quantization step,
    # every positive displayed D would be at least that step. Allow the full
    # plotting uncertainty before comparing it with the table requirement.
    lower = max((r for r in rows if r["kind"] == "table"), key=lambda r: r["truncate_quantum_min"])
    upper = min((r for r in rows if r["kind"] == "knot"), key=lambda r: r["paper"])
    limit = rate(upper["y"] - 2.5)
    bound = dict(table_k=lower["k"], truncation_min=lower["truncate_quantum_min"],
                 rounding_min=lower["nearest_quantum_min"], knot_k=upper["k"],
                 positive_knot_max=limit, excludes_both=limit < lower["truncate_quantum_min"])
    return dict(inputs=[f"results/{ARCHIVE.parent.name}/{ARCHIVE.name}",
                        f"results/{SOURCES.parent.name}/{SOURCES.name}",
                        "scripts/shor_smolin.py", "scripts/shor_smolin_figure.py"],
                eps=EPS if eps else None, figure_points=len(original),
                common_yield_quantization=bound,
                figure_passed=sum(counts.values()), figure_passed_by_k=counts,
                table_passed=sum(r["passed"] for r in rows if r["kind"] == "table"),
                later_table_passed=later_matches,
                shared_plot_digest=len({s["lines_105_to_4973_sha256"] for s in sources}) == 1,
                unidentified_knots=[k for k, _ in TABLE_II if k not in KNOTS],
                comparisons=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--eps", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    output = args.output if args.output.suffix == ".json" else args.output / "metrics.json"
    result = analyze(args.eps)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n")
    rows = result["comparisons"]
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(key for row in rows for key in row)), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
