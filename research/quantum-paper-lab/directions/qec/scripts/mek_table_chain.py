"""Exact shared-prefix Table I replay and a minimum-conflict certificate."""
import argparse
import csv
import json
from fractions import Fraction
from pathlib import Path

from mek_rounds import advance, baseline, inside, load

PAPER_INPUT = Fraction("0.01")
# At each probe the first cell exceeds its upper bound and the second
# remains below its lower bound. Each of the eight cells occurs once.
PROBES = (
    (("AA", "error"), ("B", "error"), "0.00989"),
    (("AAAA", "error"), ("AA", "cost"), "0.00994"),
    (("AAA", "error"), ("BBA", "cost"), "0.00999"),
    (("AAAA", "cost"), ("BAA", "cost"), "0.0099985"),
)


def states_at(sequences, p):
    states = {"": (p, Fraction(1))}
    for sequence in sequences:
        for end, letter in enumerate(sequence, 1):
            prefix = sequence[:end]
            if prefix not in states:
                states[prefix] = advance(letter, states[prefix[:-1]])
    return states


def compare(table, p):
    pure = ("B", "BB", "BBB")
    states = states_at((*table, *pure), p)
    pure_states = {seq: states[seq] for seq in pure}
    rows = []
    for seq, cells in table.items():
        label, factor = baseline(states[seq], pure_states)
        for axis, value in zip(("error", "cost", "factor"), (*states[seq], factor)):
            paper = cells["printed"][axis]
            lower, upper = cells[axis]
            rows.append(dict(sequence=seq, metric=axis, baseline=label,
                             paper=float(paper), value=float(value),
                             delta=float(value - paper), lower=float(lower),
                             upper=float(upper), passed=inside(value, (lower, upper))))
    return rows


def certificate(table):
    pairs = []
    used = set()
    for above, below, probe in PROBES:
        p = Fraction(probe)
        states = states_at((above[0], below[0]), p)
        margins = []
        for index, (seq, axis) in enumerate((above, below)):
            value = states[seq][("error", "cost").index(axis)]
            lower, upper = table[seq][axis]
            margin = (value - upper) if index == 0 else (lower - value)
            if margin <= 0 or (seq, axis) in used:
                raise ValueError(f"Invalid conflict certificate at {seq}:{axis}")
            used.add((seq, axis))
            margins.append(float(margin))
        pairs.append(dict(exceeds_upper=":".join(above), below_lower=":".join(below),
                          probe=probe, margins=margins))
    return pairs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    output = parser.parse_args().output
    table = load()
    rows = compare(table, PAPER_INPUT)
    failures = [f"{r['sequence']}:{r['metric']}" for r in rows if not r["passed"]]
    pairs = certificate(table)
    good = len(table) - len({r["sequence"] for r in rows if not r["passed"]})
    summary = dict(p=str(PAPER_INPUT), rows_passed=good, rows_total=len(table),
                   cells_total=len(rows), failed_cells=failures, disjoint_conflicts=pairs,
                   minimum_conflicting_cells_bounds=[len(pairs), len(failures)])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    with output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
