"""Python 3.11 standard-library archive comparison."""

import argparse
import csv
import hashlib
import json
import re
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/rlions-author-table-20261102/metrics.json"
KEYS = ["Opt. Gap 0", "Opt. Gap 1", "Opt. Gap 2", "Opt. Gap > 2", "Avg. Opt. Gap"]
PAPER = [
    [47.24, 36.28, 14.66, 1.82, 0.71],
    [51.28, 36.36, 12.32, 0.04, 0.61],
    [57.52, 34.08, 8.40, 0, 0.51],
    [62.32, 33.08, 4.60, 0, 0.42],
    [0, 0, 0, 100, 10.65],
    [100, 0, 0, 0, 0],
]
METHODS = ["RLIonS (ours)"] * 4 + ["Heuristic", "SAT"]
TIMES = [".1", "1", "10", "100", ".1", "12766.5"]


def number(x):
    if isinstance(x, str):
        m = re.fullmatch(r"\\SI\{([0-9.]+)\}\{(?:steps|\\second)\}", x)
        if not m:
            raise ValueError(x)
        x = m[1]
    x = D(str(x))
    if not x.is_finite():
        raise ValueError("nonfinite")
    return x


def compare(data):
    rows = data["tables"][0]
    if len(rows) != 6:
        raise ValueError("six rows required")
    cells, events, bounds = [], [], {}
    for i, row in enumerate(rows):
        if row["Method"] != METHODS[i] or number(row["Time"]) != D(TIMES[i]):
            raise ValueError("method/time mismatch")
        shares = [number(row[k]) for k in KEYS[:4]]
        if any(x < 0 or x > 1 for x in shares) or sum(shares) != 1:
            raise ValueError("invalid shares")
        counts = [x * (5000 if i < 4 else 100) for x in shares]
        if any(x != x.to_integral_value() for x in counts):
            raise ValueError("noninteger events")
        events.append(list(map(int, counts)))
        if i < 4 and counts[3] == 0:
            bounds[TIMES[i]] = 1 - 0.05 ** (1 / 5000)
        for j, key in enumerate(KEYS):
            actual = shares[j] * 100 if j < 4 else number(row[key])
            expected = D(str(PAPER[i][j]))
            delta = actual - expected
            cells.append(
                dict(
                    row=i,
                    method=METHODS[i],
                    seconds=float(TIMES[i]),
                    metric=key,
                    paper=float(expected),
                    actual=float(actual),
                    delta=float(delta),
                    within=abs(delta) <= D(".005"),
                )
            )
    return dict(
        cells=cells,
        events=events,
        zero_event_upper95=bounds,
        matched=sum(c["within"] for c in cells),
        total=30,
        paper_reproduced=False,
        scope="archived data only",
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    out = p.parse_args().output
    raw = SOURCE.read_bytes()
    result = compare(json.loads(raw))
    result["source_sha256"] = hashlib.sha256(raw).hexdigest()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    with out.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(result["cells"][0]), lineterminator="\n")
        w.writeheader()
        w.writerows(result["cells"])


if __name__ == "__main__":
    main()
