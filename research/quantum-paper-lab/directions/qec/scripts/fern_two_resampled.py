"""Two-Pauli channel, fixed 5 in 84 followed by eight levels of [[5,1,3]]."""

import argparse, csv, hashlib, json, math, statistics, subprocess, sys, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from functools import cache
import fern_depol_depth as pools

HERE = Path(__file__).resolve().parents[1] / "results/fern-two-resampled-20261218"
CENTER, SE, STEP = pools.old.PAPER[2], pools.old.ERROR[2], 0.001
BASE, GROUPS, WIDTH = 848202612180, 1536, 2916


REPS = 16


def source(reps=1):
    code = pools.unit()
    # Same sibling pools. A leaf now consumes 12 groups of 7 inner blocks.
    if code.count(b"leaf<8>()") != 1:
        raise ValueError("unexpected leaf implementation")
    code = code.replace(b"leaf<8>()", b"leaf<12>()")
    if reps == 1:
        return code
    body = b"""    sample.fill(depth,pool.data());
    Moments moments;
    for (const auto& row:pool) moments.add(row);"""
    if code.count(body) != 1:
        raise ValueError("unexpected sampling loop")
    return code.replace(
        body,
        f"""    Moments moments;
    for (int i=0;i<{reps};++i) {{
        sample.fill(depth,pool.data());
        for (const auto& row:pool) moments.add(row);
    }}""".encode(),
    )


def build(exe, reps=1):
    flags = ["c++", "-std=c++17", "-O3", "-ffp-contract=off"]
    if sys.platform == "darwin":
        sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
        flags += ["-isystem", sdk + "/usr/include/c++/v1"]
    subprocess.run(
        flags + ["-I", pools.SOURCE.parent, "-x", "c++", "-", "-o", exe],
        input=source(reps),
        check=True,
    )


@cache
def law(k, reps=1):
    table = pools.old.table(2, 1 + (k - 1) * STEP / pools.old.STEP)
    digest = hashlib.sha256(
        source(reps)
        + pools.SOURCE.with_name("fern_entropy.cpp").read_bytes()
        + table.encode()
        + b"depth=8"
    ).hexdigest()
    return table, digest


def draw(exe, k, g, depth=8, reps=1):
    table, h = law(k, reps)
    seed = BASE + (0 if reps == 1 else 100000) + k * 10000 + g
    n, s, q = subprocess.check_output(
        [exe, str(seed), str(depth)], input=table, text=True
    ).split()
    return [seed, h, int(n), float(s), float(q)]


def validate(row, k, g, reps):
    seed, h, n, s, q = row
    if (seed, h, n) != (
        BASE + (0 if reps == 1 else 100000) + k * 10000 + g,
        law(k, reps)[1],
        WIDTH * reps,
    ) or not (0 <= s <= 2 * n and s * s / n - 1e-7 <= q <= 2 * s + 1e-7):
        raise ValueError(f"invalid group {k} {g}")


def simulate(folder, workers, reps):
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / "sample"
        build(exe, reps)

        def work(i):
            g, k = divmod(i, 3)
            f = folder / f"{k}-{g}.json"
            if f.exists():
                row = json.loads(f.read_text())
            else:
                row = draw(exe, k, g, reps=reps)
                validate(row, k, g, reps)
                tmp = f.with_suffix(".tmp")
                tmp.write_text(json.dumps(row))
                tmp.replace(f)
            validate(row, k, g, reps)
            return row

        rows = []
        with ThreadPoolExecutor(workers) as pool:
            for row in pool.map(work, range(3 * GROUPS)):
                rows.append(row)
                if len(rows) % 96 == 0:
                    print(len(rows), flush=True)
        return rows


def root(y):
    a, b, c = y
    if not a < b < c or not a <= 1 <= c:
        raise ValueError("no bracket")
    return STEP * (1 - b) / ((c - b) if b < 1 else (b - a))


def stats(rows, reps):
    if len(rows) != 3 * GROUPS:
        raise ValueError("incomplete run")
    points = []
    for k in range(3):
        for g, row in enumerate(rows[k::3]):
            validate(row, k, g, reps)
        y = [r[3] / (WIDTH * reps) for r in rows[k::3]]
        points.append(
            dict(
                percent=CENTER + (k - 1) * STEP,
                entropy=statistics.mean(y),
                se=statistics.stdev(y) / math.sqrt(GROUPS),
            )
        )
    means = [x["entropy"] for x in points]
    delta = root(means)
    sensitivity = abs(delta - STEP * (2 - means[0] - means[2]) / (means[2] - means[0]))
    deleted = [
        root(
            [
                (GROUPS * m - rows[3 * g + k][3] / (WIDTH * reps)) / (GROUPS - 1)
                for k, m in enumerate(means)
            ]
        )
        for g in range(GROUPS)
    ]
    se = statistics.pstdev(deleted) * math.sqrt(GROUPS - 1)
    p = (CENTER + delta) / 100
    entropy = -sum(x * math.log2(x) for x in (1 - 2 * p, p, p))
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
        physical_entropy=entropy,
        table_entropy=1.00250,
        entropy_delta_if_extra_digit=entropy - 1.00253,
        entropy_delta=entropy - 1.00250,
        groups_per_point=GROUPS,
        leaves_per_group=5**8 * reps,
        correlated_roots_per_group=WIDTH * reps,
        points=points,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--simulate", type=Path)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    a.output.parent.mkdir(exist_ok=True, parents=True)
    results = []
    for name, reps in [("pilot", 1), ("expanded", REPS)]:
        filename = name + "_batches.json"
        if a.simulate:
            rows = simulate(a.simulate / name, a.workers, reps)
            a.output.with_name(filename).write_text(json.dumps(rows) + "\n")
        else:
            rows = json.loads((HERE / filename).read_text())
        results.append(dict(budget=name, **stats(rows, reps)))
    a.output.write_text(json.dumps(results, indent=2) + "\n")
    with a.output.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(
            f,
            [k for k in results[0] if k != "points"],
            extrasaction="ignore",
            lineterminator="\n",
        )
        w.writeheader()
        w.writerows(results)


if __name__ == "__main__":
    main()
