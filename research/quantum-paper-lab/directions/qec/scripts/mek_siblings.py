"""Two-round joint-output MEK sibling-block enumeration (Python stdlib only)."""

import argparse
import csv
import itertools
import json
import math
from pathlib import Path

from functools import lru_cache
from mek_repaired import enumerate_circuit

P = 0.01
N = 10


def categories(values):
    """Unnormalised [00,01,10,11] from accepted first/second/either events."""
    a, x, y, u = (values[k] for k in ("accept", "first", "second", "either"))
    vals = [a - u, u - x, u - y, x + y - u]
    if min(vals) < -1e-13:
        raise ValueError("inconsistent outcome probabilities")
    return [max(0, v) for v in vals]


@lru_cache(maxsize=1)
def responses():
    _, masks = enumerate_circuit("corrected_b3")
    return [categories(row) for row in masks]


def first_pair_distribution(p):
    weights = [0.0] * 4
    for mask, cats in enumerate(responses()):
        w = mask.bit_count()
        mass = p**w * (1 - p) ** (N - w)
        for i in range(4):
            weights[i] += mass * cats[i]
    accept = math.fsum(weights)
    return [x / accept for x in weights], accept


def shared_parents(pair, table):
    """Contract the two responses with a product of sibling-pair laws."""
    n = len(table).bit_length() - 1
    if len(table) != 1 << n:
        raise ValueError("incomplete response table")
    v = table[:]
    for i in range(n):
        bit = 1 << i
        for x in range(1 << n):
            if x & bit:
                continue
            left, right = v[x], v[x | bit]
            for j in (0, 1):
                v[x | (j * bit)] = [
                    pair[2 * j] * a + pair[2 * j + 1] * b for a, b in zip(left, right)
                ]
    return summarize(
        [
            math.fsum(row[a] * col[b] for row, col in zip(table, v))
            for a in range(4)
            for b in range(4)
        ]
    )


def pairings(items):
    if not items:
        yield ()
        return
    a = items[0]
    for i in range(1, len(items)):
        b = items[i]
        rest = items[1:i] + items[i + 1 :]
        for tail in pairings(rest):
            yield ((a, b),) + tail


def summarize(joint):
    total = math.fsum(joint)
    norm = [v / total for v in joint]
    # joint index is a_error*4+b_error; each error is 0,1,2,3.
    qa = [sum(norm[4 * a + b] for b in range(4)) for a in range(4)]
    qb = [sum(norm[4 * a + b] for a in range(4)) for b in range(4)]
    both = math.fsum(norm[4 * a + b] for a in (2, 3) for b in (2, 3))
    return {
        "accept_joint": total,
        "accepted_joint_00_01_10_11": norm,
        "output_A_00_01_10_11": qa,
        "output_B_00_01_10_11": qb,
        "p_A_single_error": qa[2] + qa[3],
        "p_B_single_error": qb[2] + qb[3],
        "p_either_subblock_output_error": 1 - norm[0],
        "p_both_subblocks_any_error": math.fsum(
            norm[4 * a + b] for a in (1, 2, 3) for b in (1, 2, 3)
        ),
        "p_all_four_wrong": norm[15],
        "p_both_first_outputs_wrong": both,
        "covariance_of_output_error_bits": both - (qa[2] + qa[3]) * (qb[2] + qb[3]),
    }


def paired_block(pair_probs, pairs):
    """One 10-input block with five sibling pairs among its input positions."""
    raw = [0.0] * 4
    for choices in itertools.product(range(4), repeat=5):
        mass = math.prod(pair_probs[c] for c in choices)
        if not mass:
            continue
        mask = 0
        for (i, j), state in zip(pairs, choices):
            if state & 2:
                mask |= 1 << i
            if state & 1:
                mask |= 1 << j
        outcome = SECOND[mask]
        for error in range(4):
            raw[error] += mass * outcome[error]
    accept = math.fsum(raw)
    return [x / accept for x in raw], accept


def two_block_result(single, accept):
    # The two second-round child blocks draw from disjoint parent sets.
    joint = [single[a] * single[b] for a in range(4) for b in range(4)]
    out = summarize(joint)
    out["accept_joint"] = accept * accept
    out["accept_each_block"] = accept
    return out


def independent_block(pin):
    raw = [0.0] * 4
    for mask in range(1 << N):
        mass = pin ** mask.bit_count() * (1 - pin) ** (N - mask.bit_count())
        outcome = SECOND[mask]
        for error in range(4):
            raw[error] += mass * outcome[error]
    accept = math.fsum(raw)
    return [x / accept for x in raw], accept


def build():
    global SECOND
    SECOND = responses()
    sibling, first_accept = first_pair_distribution(P)
    first_single = sibling[2] + sibling[3]
    independent, independent_accept = independent_block(first_single)
    original = shared_parents(sibling, SECOND)
    original["acceptance_covariance"] = original["accept_joint"] - independent_accept**2
    adjacent = [(i, i + 1) for i in range(0, 10, 2)]
    paired, paired_accept = paired_block(sibling, adjacent)
    paired_two = two_block_result(paired, paired_accept)
    all_rows = []
    for pairs in pairings(tuple(range(10))):
        distribution, acceptance = paired_block(sibling, pairs)
        all_rows.append((pairs, distribution, acceptance))
    best = min(all_rows, key=lambda x: x[1][2] + x[1][3])
    worst = max(all_rows, key=lambda x: x[1][2] + x[1][3])
    paired_metrics = {
        "accept_each_block": paired_accept,
        "output_A_00_01_10_11": paired,
        "p_single_output_error": paired[2] + paired[3],
        "p_either_two_block_output_error": 1
        - paired_two["accepted_joint_00_01_10_11"][0],
        "two_independent_child_blocks": paired_two,
    }
    independent_metrics = {
        "accept_each_block": independent_accept,
        "output_A_00_01_10_11": independent,
        "p_single_output_error": independent[2] + independent[3],
        "two_shared_parent_blocks": original,
    }

    def pair_record(item):
        return {
            "pairs": [list(x) for x in item[0]],
            "accept_each_block": item[2],
            "output_00_01_10_11": item[1],
            "p_single_output_error": item[1][2] + item[1][3],
            "two_independent_child_blocks": two_block_result(item[1], item[2]),
        }

    window_counts = dict(first=0, second=0, mean=0, both=0)

    def hit(x):
        return 6.5e-6 <= x < 7.5e-6

    for _, law, _ in all_rows:
        x, y = law[2] + law[3], law[1] + law[3]
        window_counts["first"] += hit(x)
        window_counts["second"] += hit(y)
        window_counts["mean"] += hit((x + y) / 2)
        window_counts["both"] += hit(x) and hit(y)
    return {
        "pairing_window_counts": window_counts,
        "closest_first_output": pair_record(
            min(all_rows, key=lambda item: abs(item[1][2] + item[1][3] - 7e-6))
        ),
        "source": "Meier, Eastin & Knill, arXiv:1204.4221v1 §§III–IV, Lemma IV.1, Table I",
        "p": P,
        "first_round_model": "corrected_b3; ten independent Y-noisy inputs; all 1024 masks; joint outputs recovered by inclusion-exclusion",
        "first_round_acceptance": first_accept,
        "first_round_accepted_output_00_01_10_11": sibling,
        "second_round": "two 10-input child blocks; ideal Clifford/measurement; full 1024-mask response table",
        "normalization": "All output 00/01/10/11 vectors are conditional on that block accepting. First-round sibling vector is conditional on first-round acceptance. The original split shares ten accepted parents in the same order. Rewired blocks use disjoint sets of five parents. Joint distributions condition on both accepting, single-block observations only on their own acceptance.",
        "paper_table_I_AA": {
            "paper_error": 7e-6,
            "paper_cost": 27.9,
            "paper_improvement": 9.4,
            "source_locator": "§V Table I; p=0.01, printed precision",
        },
        "original_split_blocks": independent_metrics,
        "five_neighbor_pairs": paired_metrics,
        "perfect_pairing_count": len(all_rows),
        "min_pairing_metrics": pair_record(best),
        "max_pairing_metrics": pair_record(worst),
        "limits": "Ideal gates, independent initial Y noise, exact conditional sibling law from the repaired first-round circuit; no inter-round gate noise, finite-population depletion or recursive global resource accounting. Rewiring siblings into a child block is a local extension, not the paper's prescribed partition.",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    result = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    rows = []
    cases = (
        ("original_split_blocks", result["original_split_blocks"], None),
        ("five_neighbor_pairs", result["five_neighbor_pairs"], None),
        (
            "best_of_945_pairings",
            result["min_pairing_metrics"],
            result["min_pairing_metrics"]["pairs"],
        ),
        (
            "worst_of_945_pairings",
            result["max_pairing_metrics"],
            result["max_pairing_metrics"]["pairs"],
        ),
    )
    for name, value, pairs in cases:
        dist = value.get("output_A_00_01_10_11", value.get("output_00_01_10_11", []))
        both = value.get(
            "two_independent_child_blocks", value.get("two_shared_parent_blocks")
        )
        joint = both.get("accepted_joint_00_01_10_11", [])
        row = {
            "case": name,
            "pairs": json.dumps(pairs, separators=(",", ":")) if pairs else "",
            "accept_each_block": value.get("accept_each_block"),
            "accept_both_blocks": both.get("accept_joint"),
            "p_single_output_error": value.get("p_single_output_error"),
        }
        row.update(
            paper_AA=7e-6,
            delta=value["p_single_output_error"] - 7e-6,
            second_error=dist[1] + dist[3],
            first_error_given_both=both["p_A_single_error"],
        )
        row.update({f"output_{i:02b}": dist[i] for i in range(4)})
        row.update({f"two_block_{i:02x}": joint[i] for i in range(16)})
        rows.append(row)
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with args.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
