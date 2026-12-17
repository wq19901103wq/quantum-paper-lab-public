"""Finite-depth entropy thresholds for Fern's five-qubit code, pure X/Z noise."""

import argparse
import csv
import itertools
from functools import lru_cache
import json
import math
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fern_adaptive as fa

SCALE = 1 << 50
REFERENCE = 0.993


def classes(p_num):
    w = (SCALE - 2 * p_num, p_num, 0, p_num)
    rows = fa.enumerate_joint("five", w)
    total = sum(map(sum, rows))
    counter = Counter(tuple(row) for row in rows)
    if total != SCALE**5 or sorted(counter.values()) != [1, 5, 5, 5]:
        raise ValueError("unexpected five-qubit syndrome masses")
    post = []
    for row, count in counter.items():
        mass = sum(row) * count / total
        post.append((mass, tuple(x / sum(row) for x in row)))
    return post, rows, total, counter


@lru_cache(maxsize=1)
def cyclic_orbits():
    unseen = set(itertools.product(range(4), repeat=5))
    groups = []
    while unseen:
        item = min(unseen)
        orbit = {tuple(item[j] for j in perm) for perm in fa.permutations("five")}
        unseen.difference_update(orbit)
        groups.append((item, len(orbit)))
    return tuple(groups)


def eval_entropy(p_num, level):
    if level == 0:
        p = p_num / SCALE
        return fa.shannon((1 - 2 * p, p, 0, p))
    post, _, _, _ = classes(p_num)
    if level == 1:
        return math.fsum(mass * fa.shannon(q) for mass, q in post)
    if level != 2:
        raise ValueError("level must be 0, 1, or 2")
    return math.fsum(
        n
        * math.prod(post[i][0] for i in item)
        * fa.outer_orbit_entropy("five", post, item)
        for item, n in cyclic_orbits()
    )


def root(level):
    lo, hi = 9 * SCALE // 100, 13 * SCALE // 100
    if not eval_entropy(lo, level) < 1 < eval_entropy(hi, level):
        raise ValueError("threshold is not bracketed")
    for _ in range(36):
        mid = (lo + hi) // 2
        if eval_entropy(mid, level) < 1.0:
            lo = mid
        else:
            hi = mid
    n = (lo + hi) // 2
    return n, n / SCALE, eval_entropy(n, level)


def calculate():
    out = []
    for level in (0, 1, 2):
        _, p, h = root(level)
        physical = (1 - 2 * p, p, 0, p)
        entropy = fa.shannon(physical)
        out.append(
            {
                "level": level,
                "p": p,
                "logical_entropy_bits": h,
                "physical_entropy_bits": entropy,
                "difference_from_0_993_bits": entropy - REFERENCE,
                "threshold_iterations": 36,
            }
        )
    return {
        "paper": "Jesse Fern, arXiv:quant-ph/0703258v3, p.5 §IX",
        "paper_reference_bits": REFERENCE,
        "model": "Five-qubit [[5,1,3]] code; iid Pauli (I,X,Y,Z)=(1-2p,p,0,p); adaptive syndrome retention",
        "metric": "physical p where conditional logical Shannon entropy equals 1 bit; physical four-outcome entropy at that root",
        "selection": "deterministic 36-step bisection on [0.09,0.13], finite-depth levels 0,1,2",
        "orbit_count": len(cyclic_orbits()),
        "class_combinations": sum(n for item, n in cyclic_orbits()),
        "budget": "exact single-level 4^5 error enumeration; five-position cyclic orbit aggregation at level 2",
        "results": out,
        "limitations": "The 0.993-bit paper value is rounded. Half-last-digit (0.0005 bit) is only a finite-level reference, not an extrapolated limit.",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    path = Path(ap.parse_args().output)
    result = calculate()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    with path.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(result["results"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(result["results"])


if __name__ == "__main__":
    main()
