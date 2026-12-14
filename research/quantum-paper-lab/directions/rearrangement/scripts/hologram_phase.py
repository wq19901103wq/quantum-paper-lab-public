"""Archived Fig.3 phase diagnostics; standard library only."""

import argparse
import csv
import itertools
import json
import math
from pathlib import Path
import random
import statistics as st

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/hologram-ai-corrected-20261102/metrics.json"
KEYS = ("physical", "unprojected", "teacher")
FIELD = "phase_error_std_rad"


def quantile(xs, p):
    x = sorted(xs)
    t = (len(x) - 1) * p
    i = int(t)
    return x[i] + (x[min(i + 1, len(x) - 1)] - x[i]) * (t - i)


def analyze(data, repeats=10000):
    columns = [data["per_sample_metrics"][k] for k in KEYS]
    n = len(columns[0])
    if not n or any(len(c) != n for c in columns):
        raise ValueError("unaligned samples")
    rows = [[c[i][FIELD] for c in columns] for i in range(n)]
    if any(not math.isfinite(v) or v < 0 for r in rows for v in r):
        raise ValueError("invalid phase std")
    pairs = list(itertools.combinations(range(3), 2))
    draws = [[] for _ in pairs]
    rng = random.Random(19100)
    for _ in range(repeats):
        selected = [rows[rng.randrange(n)] for _ in range(n)]
        for ds, (a, b) in zip(draws, pairs):
            ds.append(st.mean(r[a] - r[b] for r in selected))
    summary = {}
    for j, k in enumerate(KEYS):
        mean = st.mean(r[j] for r in rows)
        summary[k] = dict(
            mean_rad=mean,
            minus_reference_rad=mean - 0.2,
            relative_error=(mean - 0.2) / 0.2,
            above_reference=sum(r[j] > 0.2 for r in rows),
        )
    paired = {}
    for (a, b), ds in zip(pairs, draws):
        delta = [r[a] - r[b] for r in rows]
        paired[KEYS[a] + "_minus_" + KEYS[b]] = dict(
            mean_rad=st.mean(delta),
            ci95_rad=[quantile(ds, 0.025), quantile(ds, 0.975)],
            win_tie_loss=[
                sum(v < 0 for v in delta),
                sum(v == 0 for v in delta),
                sum(v > 0 for v in delta),
            ],
        )
    return dict(
        n=n,
        reference_rad=0.2,
        summary=summary,
        paired=paired,
        rows=rows,
        seed=19100,
        repeats=repeats,
        paper_reproduced=False,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", type=Path, default=SOURCE)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    raw = args.input.read_bytes()
    data = json.loads(raw)
    result = analyze(data)
    if result["n"] != 26:
        raise ValueError("expected all 26 held-out rows")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    header = ["sample_index"]
    for k in KEYS:
        header += [
            k + "_rad",
            k + "_minus_0.2_rad",
            k + "_relative_error",
            k + "_above_0.2",
        ]
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        for i, row in enumerate(result["rows"], data["config"]["train_split"]):
            w.writerow(
                [i] + [v for x in row for v in (x, x - 0.2, (x - 0.2) / 0.2, x > 0.2)]
            )


if __name__ == "__main__":
    main()
