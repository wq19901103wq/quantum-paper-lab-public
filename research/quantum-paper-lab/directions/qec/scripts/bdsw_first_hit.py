"""First success vs. selected winner in the BDSW five-pair search."""

import argparse
from collections import Counter
import csv
from fractions import Fraction
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).with_suffix(".cpp")
BLOCKS = SOURCE.parents[1] / "results/bdsw-sequential-20261218/blocks.json"
TARGET = (11, 6)


def enumerate_paths(prefix=()):
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "first"
        args = ["c++", "-O3", "-std=c++17"]
        if sys.platform == "darwin":
            sdk = subprocess.check_output(
                ["xcrun", "--show-sdk-path"], text=True
            ).strip()
            args.extend(["-isystem", sdk + "/usr/include/c++/v1"])
        subprocess.run([*args, SOURCE, "-o", exe], check=True)
        output = subprocess.check_output([exe, *map(str, prefix)], text=True)
    header, *rows = (list(map(int, line.split())) for line in output.splitlines())
    if header[:2] != [782595, 2592] or header[2:] != [9, 6]:
        raise ValueError(header)
    if any(not 0 <= first <= final <= 80**t for t, b, final, first in rows):
        raise ValueError(rows)
    return header, rows


def selection(trials, target, better):
    # No better first hit, and at least one target among the remaining trials.
    def seen(p):
        return -math.expm1(trials * math.log1p(-p))

    return dict(
        misses=math.exp(trials * math.log1p(-target)),
        appears=seen(target),
        selected=math.exp(trials * math.log1p(-better)) * seen(target / (1 - better)),
    )


def summarize(header, rows):
    probabilities = {(t, b): Fraction(first, 80**t) for t, b, end, first in rows}
    target = probabilities[TARGET]
    better = sum(p for k, p in probabilities.items() if k < TARGET)
    fewer_bxor = sum(p for k, p in probabilities.items() if k[::-1] < TARGET[::-1])
    # Six BXORs are necessary at ANY length. Neither order can rank a longer
    # circuit above (11,6), even in the batch without a length cutoff.
    if header[-1] != TARGET[1]:
        raise ValueError("need additional lengths")
    blocks = json.loads(BLOCKS.read_text())
    batches, comparison = [], []
    for limit in (0, 16):
        group = sorted(
            (b for b in blocks if b["limit"] == limit), key=lambda b: b["start"]
        )
        n, counts = 0, Counter()
        for block in group:
            if block["start"] != n:
                raise ValueError("overlap or gap")
            n += block["trials"]
            for t, b, hits, _ in block["short"]:
                if t <= 11:
                    counts[t, b] += hits
        if not counts.keys() <= probabilities.keys() or n != (
            2**31 if limit else 2**18
        ):
            raise ValueError("incompatible archive")
        best = [
            min(
                (block["best"][i] for block in group),
                key=lambda k: (k[i], k[1 - i], k[2]),
            )[:2]
            for i in (0, 1)
        ]
        batches.append(
            dict(
                limit=limit or None,
                trials=n,
                observed=counts[TARGET],
                expected=float(n * target),
                winners=best,
                cost_deltas=[[a - 11, b - 6] for a, b in best],
                selected_bxor_first=selection(n, target, fewer_bxor)["selected"],
                **selection(n, target, better),
            )
        )
        for t, b, end, first in rows:
            expected = float(n * probabilities[t, b])
            comparison.append(
                [
                    n,
                    t,
                    b,
                    end,
                    first,
                    80**t,
                    counts[t, b],
                    expected,
                    counts[t, b] - expected,
                ]
            )
    return dict(
        paper="quant-ph/9604024v2 section 6.3",
        paper_reproduced=False,
        paper_cost=TARGET,
        spaces=header[0],
        passing=header[1],
        minimum_steps=header[2],
        minimum_bxor=header[3],
        target_probability=str(target),
        better_steps_first=str(better),
        better_bxor_first=str(fewer_bxor),
        batches=batches,
    ), comparison


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    output = parser.parse_args().output
    data, rows = summarize(*enumerate_paths())
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, indent=2) + "\n")
    with output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            "trials steps bxor end_paths first_paths slots observed expected observed_minus_expected".split()
        )
        writer.writerows(rows)


if __name__ == "__main__":
    main()
