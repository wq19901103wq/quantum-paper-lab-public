"""Recompute the four printed thresholds from the original logical failure counts."""

import argparse
import csv
import json
from pathlib import Path
from hashlib import sha256
import sys
from fit_graphqec_matching import FILES

INITIAL = "b1cab7acaafb7eb2b128b566cd14d606c5185910c4380b2f17e97974e40028b5"
PRINTED = {
    "BBCode/BPOSD": 0.007582,
    "BBCode/GraphQEC": 0.007619,
    "ColorCode/ConcatMatching": 0.005299,
    "ColorCode/GraphQEC": 0.007101,
}


def extract(path):
    if sha256(path.read_bytes()).hexdigest() != INITIAL:
        raise ValueError("wrong original count table")
    rows = []
    with path.open() as f:
        for line, raw in enumerate(csv.DictReader(f), 2):
            key = raw["code"] + "/" + raw["decoder"]
            d, p = int(raw["d"]), round(float(raw["p"]), 4)
            if key not in PRINTED:
                continue
            if key.startswith("ColorCode") and (d == 3 or p > 0.0055):
                continue
            if key == "BBCode/GraphQEC" and int(raw["n"]) == 144 and p <= 0.002:
                continue
            if p <= 0.0075:
                rows.append(
                    dict(
                        series=key,
                        line=line,
                        n=int(raw["n"]),
                        k=int(raw["k"]),
                        rounds=int(raw["rmax"]) + 1,
                        p=p,
                        errors=int(raw["failed qubits"]),
                        shots=int(raw["sampled shots"]),
                    )
                )
    if len(rows) != 132:
        raise ValueError("expected 40+39+25+28 rows")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("source", "initial", "output"):
        parser.add_argument("--" + flag, type=Path, required=True)
    args = parser.parse_args()
    for name, h in FILES.items():
        if (
            sha256((args.source / "graphqec/benchmark" / name).read_bytes()).hexdigest()
            != h
        ):
            raise ValueError("wrong authors' function")
    sys.path.insert(0, str(args.source.resolve()))
    from graphqec.benchmark.threshold import legacy_fit, per_round_parity

    rows = extract(args.initial)
    out = {}
    for group, printed in PRINTED.items():
        points = [r for r in rows if r["series"] == group]
        per_round = per_round_parity(
            [r["errors"] / r["shots"] / r["k"] for r in points],
            [r["rounds"] for r in points],
        )
        fit = legacy_fit([r["p"] for r in points], [r["n"] for r in points], per_round)
        if not fit["ok"]:
            raise ArithmeticError("fit failed")
        delta = fit["p_th"] - printed
        out[group] = dict(
            **fit, printed=printed, delta=delta, within=abs(delta) <= 5e-7
        )
        print(group, fit["p_th"], delta)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    with args.output.with_name("threshold-inputs.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
