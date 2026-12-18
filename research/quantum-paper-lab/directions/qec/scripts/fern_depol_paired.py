"""Use the archived centre and the same random streams at two closer endpoints."""

import argparse
import csv
import json
import math
import statistics
import subprocess
from pathlib import Path
import fern_depol_resampled as prior

HERE = prior.HERE.with_name("fern-depol-paired-20261218")
BASE = prior.BASE + prior.STRIDE


def configured():
    d = prior.configured()
    d.HERE, d.STEP = HERE, 0.00010
    center = json.loads((prior.HERE / "batches.json").read_text())[1::3]
    if len(center) != d.GROUPS:
        raise ValueError("incomplete archived centre")
    check = d.validate

    def validate(row, k, g):
        if k not in (0, 1, 2) or not 0 <= g < d.GROUPS:
            raise ValueError("bad index")
        # Validate all moment bounds using the original centre's seed rule,
        # but check the table hash for each point separately.
        if row[1] != d.stamp(k) or (k == 1 and row != center[g]):
            raise ValueError("wrong noise table or changed centre")
        check([row[0], d.stamp(1), *row[2:]], 1, g)

    def draw(exe, k, g):
        if k == 1:
            return center[g]
        seed = BASE + g
        n, s, q = subprocess.check_output(
            [exe, str(seed), "10"], text=True, input=d.table(k)
        ).split()
        return [seed, d.stamp(k), int(n), float(s), float(q)]

    d.draw, d.validate = draw, validate
    return d, center


def estimate(d, rows):
    r = d.stats(rows)
    samples = [[x[3] / x[2] for x in rows[k::3]] for k in range(3)]
    r["left_center_r"], r["right_center_r"] = (
        statistics.correlation(samples[k], samples[1]) for k in (0, 2)
    )
    r["F_limit"] = 3 * math.hypot(r["se_F"], r["paper_F_se"])
    r["F_compatible"] = abs(r["delta_F"]) <= r["F_limit"]
    return r


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--simulate", type=Path)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    d, center = configured()
    if a.simulate:
        rows = d.simulate(a.simulate, a.workers)
        wings = [x for i, x in enumerate(rows) if i % 3 != 1]
        a.output.with_name("wings.json").write_text(json.dumps(wings) + "\n")
    else:
        wings = json.loads((HERE / "wings.json").read_text())
        rows = [
            x
            for triplet in zip(wings[::2], center, wings[1::2], strict=True)
            for x in triplet
        ]
    r = estimate(d, rows)
    a.output.write_text(json.dumps(r, indent=2) + "\n")
    with a.output.with_name("comparison.csv").open("w", newline="") as fp:
        w = csv.DictWriter(
            fp,
            fieldnames=[k for k in r if k != "points"],
            lineterminator="\n",
            extrasaction="ignore",
        )
        w.writeheader()
        w.writerow(r)


if __name__ == "__main__":
    main()
