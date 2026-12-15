"""Monotone assignment upper bound; no path or scheduling claim. Standard library."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import random

from qrm_reachable import reachable


def validate(rows, target):
    n = len(rows)
    if (
        not n
        or any(len(row) != n for row in rows)
        or any(x not in (0, 1) for row in rows for x in row)
        or type(target) is not int
        or not 0 <= target <= n
    ):
        raise ValueError("expected binary square and integer target in [0,n]")
    return n


def max_fill(rows, target):
    """Maximum distinct atoms assigned to bottom-right target, i<=r and j<=c.

    Sweep target rows and columns increasingly. Among available columns <=c,
    take the largest. Counts retain all as-yet-unused atoms from earlier rows.
    """
    n = validate(rows, target)
    counts = [0] * n
    filled = 0
    for r in range(n):
        for c, x in enumerate(rows[r]):
            counts[c] += x
        if r < n - target:
            continue
        for c in range(n - target, n):
            j = c
            while j >= 0 and not counts[j]:
                j -= 1
            if j >= 0:
                counts[j] -= 1
                filled += 1
    return filled


def bipartite_fill(rows, target):
    """Independent augmenting-path maximum matching (no greedy reuse)."""
    n = validate(rows, target)
    atoms = [(r, c) for r in range(n) for c in range(n) if rows[r][c]]
    sites = [(r, c) for r in range(n - target, n) for c in range(n - target, n)]
    edges = [
        [a for a, (i, j) in enumerate(atoms) if i <= r and j <= c] for r, c in sites
    ]
    owner = [-1] * len(atoms)

    def augment(s, seen):
        for a in edges[s]:
            if a in seen:
                continue
            seen.add(a)
            if owner[a] < 0 or augment(owner[a], seen):
                owner[a] = s
                return True
        return False

    return sum(augment(s, set()) for s in range(len(sites)))


def rows_from_mask(s, n=4):
    return [[(s >> (r * n + c)) & 1 for c in range(n)] for r in range(n)]


def exhaustive():
    good = reachable()
    histogram = [0] * 5
    mismatch = violations = gap = 0
    example = None
    for s in range(65536):
        rows = rows_from_mask(s)
        k = max_fill(rows, 2)
        histogram[k] += 1
        mismatch += k != bipartite_fill(rows, 2)
        violations += bool(good[s]) and k != 4
        if k == 4 and not good[s]:
            gap += 1
            if example is None:
                example = {
                    "mask": s,
                    "rows": rows,
                    "max_fill": k,
                    "serial_reachable": False,
                }
    if mismatch or violations:
        raise AssertionError((mismatch, violations))
    return {
        "states": 65536,
        "greedy_bipartite_mismatches": mismatch,
        "reachable_upper_bound_violations": violations,
        "max_fill_histogram": histogram,
        "matching_full": histogram[4],
        "serial_reachable": sum(good),
        "matching_full_serial_unreachable": gap,
        "first_counterexample": example,
    }


def wilson(k, n):
    z = 1.959963984540054
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [max(0.0, mid - half), min(1.0, mid + half)]


def quadrants(board):
    n = len(board) // 2
    for south, east in ((False, False), (False, True), (True, False), (True, True)):
        rr = range(2 * n - 1, n - 1, -1) if south else range(n)
        cc = list(range(2 * n - 1, n - 1, -1)) if east else list(range(n))
        yield [[board[r][c] for c in cc] for r in rr]


def sample():
    rng = random.Random(20261216)
    counts = {"all_quadrants_supply": 0, "all_quadrants_match": 0}
    per = [{"supply": 0, "match": 0} for _ in range(4)]
    deficits = {}
    digest = hashlib.sha256()
    for _ in range(10000):
        board = [[int(rng.random() < 0.5) for _ in range(50)] for _ in range(50)]
        digest.update(bytes(x for row in board for x in row))
        supplies, matches, fills = [], [], []
        for q, rows in enumerate(quadrants(board)):
            supply = sum(map(sum, rows)) >= 225
            fill = max_fill(rows, 15)
            match = fill == 225
            if match and not supply:
                raise AssertionError("supply bound")
            supplies.append(supply)
            matches.append(match)
            fills.append(fill)
            per[q]["supply"] += supply
            per[q]["match"] += match
        counts["all_quadrants_supply"] += all(supplies)
        counts["all_quadrants_match"] += all(matches)
        deficit = 900 - sum(fills)
        deficits[deficit] = deficits.get(deficit, 0) + 1

    def rate(k):
        return {
            "count": k,
            "total": 10000,
            "rate": k / 10000,
            "wilson95": wilson(k, 10000),
        }

    return {
        "seed": 20261216,
        "boards": 10000,
        "rng": "random.Random; row-major random()<0.5",
        "initial_bytes_sha256": digest.hexdigest(),
        "board": {k: rate(v) for k, v in counts.items()},
        "quadrants_NW_NE_SW_SE": [{k: rate(v) for k, v in q.items()} for q in per],
        "board_missing_target_histogram": dict(sorted(deficits.items())),
    }


def paired():
    """Return to the fixed schedule's actual inputs, including deficient boards."""
    base = Path(__file__).resolve().parents[1] / "results"
    boards = (base / "qrm-supply-20261216/initial.txt").read_text().splitlines()
    archive = json.loads((base / "qrm-functional-20261102/metrics.json").read_text())
    (sample,) = (s for s in archive["results"] if s["summary"]["width"] == 50)
    if len(boards) != 100 or sample["summary"]["target_side"] != 30:
        raise ValueError("expected all 100 archived trials")
    bounds, fills, per_round = [], [], [0] * 4
    for trial, (line, r) in enumerate(zip(boards, sample["records"], strict=True)):
        raw = bytes.fromhex(line)
        if len(raw) != 313 or raw[-1] & 15 or r["seed"] != [20261102, 50, trial]:
            raise ValueError("invalid input or trial order")
        bits = [b >> i & 1 for b in raw for i in reversed(range(8))]
        board = [bits[i : i + 50] for i in range(0, 2500, 50)]
        parts = list(quadrants(board))
        counts = [sum(map(sum, q)) for q in parts]
        if sum(counts) != r["atoms"] or counts != [
            r["atoms_per_quadrant"][k] for k in ("NW", "NE", "SW", "SE")
        ]:
            raise ValueError("inconsistent quadrant counts")
        bound = sum(max_fill(q, 15) for q in parts)
        if r["filled"] > bound or r["progress"][-1]["filled"] != r["filled"]:
            raise ValueError("inconsistent schedule")
        bounds.append(bound)
        fills.append(r["filled"])
        for i, rec in enumerate(r["progress"]):
            per_round[i] += 900 - rec["filled"]
    return dict(
        boards=len(boards),
        all_match=bounds.count(900),
        fixed_full=fills.count(900),
        matched_sites=sum(bounds),
        fixed_sites=sum(fills),
        total_sites=90000,
        missing_by_round=per_round,
        gap=sum(bounds) - sum(fills),
    )


def compute():
    return {
        "paper": "2411.12401v1",
        "paper_reproduced": False,
        "identity": "monotone_assignment_upper_bound_not_schedule",
        "exhaustive_4_to_2": exhaustive(),
        "sample_50_to_30": sample(),
        "paper_four_round_success_probability": None,
        "paired_50_to_30": paired(),
        "training": None,
        "timing_measured": False,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    out = parser.parse_args().output
    data = compute()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with out.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "scope",
                "metric",
                "count",
                "total",
                "rate",
                "wilson95_low",
                "wilson95_high",
                "paper_rate",
                "difference",
            ]
        )
        for k, v in data["sample_50_to_30"]["board"].items():
            w.writerow(
                [
                    "50_to_30_board",
                    k,
                    v["count"],
                    v["total"],
                    v["rate"],
                    *v["wilson95"],
                    "",
                    "",
                ]
            )
        paired_data = data["paired_50_to_30"]
        for k in ("all_match", "fixed_full", "matched_sites", "fixed_sites"):
            n = paired_data[
                "boards" if k in ("all_match", "fixed_full") else "total_sites"
            ]
            w.writerow(
                [
                    "archived_50_to_30",
                    k,
                    paired_data[k],
                    n,
                    paired_data[k] / n,
                    "",
                    "",
                    "",
                    "",
                ]
            )
        e = data["exhaustive_4_to_2"]
        for k in (
            "matching_full",
            "serial_reachable",
            "matching_full_serial_unreachable",
        ):
            w.writerow(
                ["4_to_2_quadrant", k, e[k], 65536, e[k] / 65536, "", "", "", ""]
            )


if __name__ == "__main__":
    main()
