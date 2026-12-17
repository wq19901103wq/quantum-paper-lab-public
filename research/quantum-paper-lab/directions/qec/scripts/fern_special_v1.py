"""Jesse Fern, quant-ph/0703258v1 p.4, Tables III and IV, Special code."""

import argparse
import csv
import json
from pathlib import Path

import fern_depolarizing
import fern_independent

SIZES = ((1, 1), (5, 1), (5, 5), (5, 25))
TABLES = {
    "III": (fern_depolarizing, ("6.30965616", "6.34520294", "6.35204743", "6.368(1)")),
    "IV": (
        fern_independent,
        ("11.00278644", "11.21042175", "11.22022045", "11.25155077"),
    ),
}


def calculate():
    rows = []
    for table, (channel, targets) in TABLES.items():
        for level, ((inner, outer), printed) in enumerate(
            zip(SIZES, targets, strict=True)
        ):
            p = channel.threshold(inner, outer)
            residual = channel.logical_conditional_entropy(inner, outer, p) - 1
            if abs(residual) > 1e-11:
                raise ArithmeticError("threshold does not satisfy the entropy equation")
            center, _, tail = printed.partition("(")
            delta = p * 100 - float(center)
            tolerance = 0.0005 if tail else 5e-9
            rows.append(
                dict(
                    table=table,
                    level=level,
                    inner=inner,
                    outer=outer,
                    paper_pct=printed,
                    local_pct=p * 100,
                    delta_pp=delta,
                    tolerance_pp=tolerance,
                    passed=abs(delta) <= tolerance,
                    residual_bits=residual,
                    extra_digit_delta_pp=p * 100 - float(center + tail.rstrip(")"))
                    if tail
                    else None,
                )
            )
    return dict(
        source="quant-ph/0703258v1 p.4, Special code",
        comparisons=rows,
        passed=sum(x["passed"] for x in rows),
        paper_reproduced=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    path = parser.parse_args().output
    result = calculate()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    with path.with_name("comparison.csv").open("w", newline="") as f:
        rows = result["comparisons"]
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
