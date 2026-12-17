"""Read Smith & Smolin Fig. 1 from the v2 MATLAB PostScript source."""

import argparse
import csv
import hashlib
from pathlib import Path


def vertices(lines):
    # MATLAB MP pops the absolute starting point, then the increments backwards.
    points = []
    values = []
    for line in lines:
        if " MP stroke" not in line:
            values.extend(map(int, line.split()))
            continue
        values.extend(map(int, line.split(" MP stroke")[0].split()))
        n = values.pop()
        assert len(values) == 2 * n
        y, x = values.pop(), values.pop()
        path = [(x, y)]
        while values:
            y += values.pop()
            x += values.pop()
            path.append((x, y))
        points.extend(reversed(path))
    assert not values
    points.reverse()
    assert all(a[0] <= b[0] for a, b in zip(points, points[1:]))
    return list(dict.fromkeys(points))


def extract(eps, dest):
    data = eps.read_bytes()
    if (
        hashlib.sha256(data).hexdigest()
        != "35a61f9b2242f0b8901f733e5f3c41c72ea773d6ad766ff7c10be191cac36db6"
    ):
        raise ValueError(
            "expected Indep10PercentBestRateFig.eps from quant-ph/0604107v2"
        )
    lines = data.decode("latin1").splitlines()
    a, b, c = [
        vertices(lines[start:end])
        for start, end in [(263, 360), (360, 457), (458, 555)]
    ]
    assert all(y == 3315 for x, y in b)
    assert [x for x, y in a] == [x for x, y in c]
    with dest.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["x", "hash_y", "best_y"])
        writer.writerows((x, y, z) for (x, y), (_, z) in zip(a, c, strict=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("eps", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    extract(args.eps, args.dest)
