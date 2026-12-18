"""Recombine independent sibling pools for the 5 in 56 depolarizing threshold."""

import argparse, csv, hashlib, json, math, statistics, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path

import fern_lower as old

SOURCE = Path(__file__).with_suffix(".cpp")
HERE = SOURCE.parents[1] / "results/fern-depol-depth-20261218"
CENTER, STEP, SE, GROUPS = old.PAPER[0], 0.00035, old.ERROR[0], 768
BASE = 561020261218


@cache
def table(k):
    # Retain the exact 7-block law and alias construction, with a closer grid.
    return old.table(0, 1 + (k - 1) * STEP / old.STEP)


def unit():
    prefix, delim, _ = old.SOURCE.read_bytes().partition(b"int main(")
    if not delim:
        raise ValueError("missing simulator definitions")
    return prefix + SOURCE.read_bytes()


@cache
def stamp(k):
    return hashlib.sha256(
        unit() + SOURCE.with_name("fern_entropy.cpp").read_bytes() + table(k).encode()
    ).hexdigest()


def build(exe):
    cmd = ["c++", "-O3", "-std=c++17", "-ffp-contract=off"]
    if sys.platform == "darwin":
        sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
        cmd += ["-isystem", sdk + "/usr/include/c++/v1"]
    subprocess.run(
        [*cmd, "-I", SOURCE.parent, "-x", "c++", "-", "-o", exe],
        input=unit(),
        check=True,
    )


def draw(exe, k, g, depth=10):
    seed = BASE + 10000 * k + g
    n, s, q = subprocess.check_output(
        [exe, str(seed), str(depth)], text=True, input=table(k)
    ).split()
    return [seed, stamp(k), int(n), float(s), float(q)]


def validate(row, k, g):
    seed, h, n, s, q = row
    if (seed, h, n) != (BASE + 10000 * k + g, stamp(k), 26244) or not (
        0 <= s <= 2 * n and s * s / n - 1e-7 <= q <= 2 * s + 1e-7
    ):
        raise ValueError(f"invalid group {k} {g}")


def simulate(folder, workers):
    folder.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / "sample"
        build(exe)

        def work(pair):
            k, g = pair
            f = folder / f"{k}-{g}.json"
            row = json.loads(f.read_text()) if f.exists() else draw(exe, k, g)
            validate(row, k, g)
            if not f.exists():
                f.with_suffix(".tmp").write_text(json.dumps(row))
                f.with_suffix(".tmp").replace(f)
            return row

        rows = []
        with ThreadPoolExecutor(workers) as pool:
            for row in pool.map(
                work, ((k, g) for g in range(GROUPS) for k in range(3))
            ):
                rows.append(row)
                if len(rows) % 24 == 0:
                    print(len(rows), flush=True)
        return rows


def root(y):
    a, b, c = y
    if not a < b < c or not a <= 1 <= c:
        raise ValueError("no bracket")
    return STEP * (1 - b) / ((c - b) if b < 1 else (b - a))


def stats(rows):
    size = GROUPS
    if len(rows) != 3 * size:
        raise ValueError("incomplete run")
    points = []
    samples = []
    for k in range(3):
        group = rows[k::3]
        for g, row in enumerate(group):
            validate(row, k, g)
        y = [r[3] / r[2] for r in group]
        samples.append(y)
        points.append(
            dict(
                percent=CENTER + (k - 1) * STEP,
                entropy=statistics.mean(y),
                se=statistics.stdev(y) / math.sqrt(size),
            )
        )
    means = [x["entropy"] for x in points]
    delta = root(means)
    sensitivity = abs(delta - STEP * (2 - means[0] - means[2]) / (means[2] - means[0]))
    deleted = [
        root([(size * m - v[g]) / (size - 1) for m, v in zip(means, samples)])
        for g in range(size)
    ]
    se = statistics.pstdev(deleted) * math.sqrt(size - 1)
    return dict(
        paper_pct=CENTER,
        paper_se_pp=SE,
        local_pct=CENTER + delta,
        delta_pp=delta,
        se_pp=se,
        sensitivity_pp=sensitivity,
        threshold_passed=se <= SE
        and sensitivity <= SE
        and abs(delta) <= 3 * math.hypot(se, SE),
        paper_F=0.80869740,
        paper_F_se=0.00000018,
        local_F=1 - 3 * (CENTER + delta) / 100,
        delta_F=1 - 3 * (CENTER + delta) / 100 - 0.80869740,
        se_F=3 * se / 100,
        groups_per_point=size,
        leaves_per_group=5**10,
        correlated_roots_per_group=26244,
        points=points,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument(
        "--simulate", type=Path, help="draw or resume in this checkpoint directory"
    )
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    if a.simulate:
        rows = simulate(a.simulate, a.workers)
        a.output.with_name("batches.json").write_text(json.dumps(rows) + "\n")
    else:
        rows = json.loads((HERE / "batches.json").read_text())
    result = stats(rows)
    a.output.write_text(json.dumps(result, indent=2) + "\n")
    with a.output.with_name("comparison.csv").open("w", newline="") as fp:
        w = csv.DictWriter(
            fp,
            fieldnames=[k for k in result if k != "points"],
            lineterminator="\n",
            extrasaction="ignore",
        )
        w.writeheader()
        w.writerow(result)


if __name__ == "__main__":
    main()
