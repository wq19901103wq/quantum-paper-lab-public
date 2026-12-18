"""Exact Fig. 18 Werner fidelities from the archived Bell-label channel."""

import argparse
import csv
import json
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results/bdsw-recovery-20261215/comparison.csv"
LABELS = "IXZY"


def histogram():
    counts = {f"{i:04b}": {p: [0] * 6 for p in LABELS} for i in range(16)}
    codes = {}
    seen = set()
    with ARCHIVE.open(newline="", encoding="utf-8") as source:
        for r in csv.DictReader(source):
            if r["implementation"] != "figure18":
                continue
            s, code, bits = r["measurement"], r["recovery"], r["input"]
            w = sum(bits[i : i + 2] != "00" for i in range(0, 10, 2))
            if (
                bits in seen
                or w != int(r["weight"])
                or codes.setdefault(s, code) != code
            ):
                raise ValueError(f"inconsistent archive at {bits}")
            seen.add(bits)
            # Undo the archived Table 1 correction, ignoring Pauli phases.
            raw = LABELS[LABELS.index(r["logical"]) ^ int(code, 2)]
            counts[s][raw][w] += 1
    if seen != {f"{i:010b}" for i in range(1024)}:
        raise ValueError("expected all five-pair inputs")
    return counts, codes


def shifted(c):
    """Coefficients of (F-q)^k q^(5-k) for k=0,...,5."""
    return [sum(n * comb(5 - w, k) for w, n in enumerate(c)) for k in range(6)]


def dominates(a, b):
    # Strict for F>q>0. At q=0 only the weight-zero count survives.
    gap = shifted([x - y for x, y in zip(a, b)])
    return min(gap) >= 0 and max(gap) > 0


def numerator(c):
    """Ascending F powers after multiplication by 3**5."""
    out = [0] * 6
    for w, n in enumerate(c):
        for j in range(w + 1):
            out[5 - w + j] += n * 3 ** (5 - w) * comb(w, j) * (-1) ** j
    return out


def analyze():
    counts, codes = histogram()
    rows = []
    totals = {name: [0] * 6 for name in ("table1", "eq73", "ml")}
    for s, classes in counts.items():
        winners = [
            p
            for p, a in classes.items()
            if all(dominates(a, b) for other, b in classes.items() if other != p)
        ]
        if len(winners) != 1:
            raise ValueError(f"strict dominance not established for {s}")
        idx = int(codes[s], 2)
        choices = dict(table1=LABELS[idx], eq73="IZXY"[idx], ml=winners[0])
        for name, p in choices.items():
            for w, n in enumerate(classes[p]):
                totals[name][w] += n
        best = max(c[0] for c in classes.values())
        ties = "".join(p for p, c in classes.items() if c[0] == best)
        rows.append(
            dict(
                measurement=s,
                recovery_bits=codes[s],
                **choices,
                ml_at_one=ties,
                **classes,
            )
        )
    totals["table1_minus_eq73"] = [
        a - b for a, b in zip(totals["table1"], totals["eq73"])
    ]
    return dict(
        source=str(ARCHIVE.relative_to(ROOT)),
        implementation="figure18",
        interval="[1/2,1]",
        ml_interval="[1/2,1)",
        q="(1-F)/3",
        weight_counts=totals,
        denominator=243,
        F_numerators_ascending={k: numerator(c) for k, c in totals.items()},
        gap_F_minus_q_ascending=shifted(totals["table1_minus_eq73"]),
        syndromes=rows,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    path = parser.parse_args().output
    result = analyze()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    rows = result["syndromes"]
    with path.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
