"""Fern & Whaley p. 6. Independent groups of recombined 5-in-84 trees."""

import argparse, csv, hashlib, json, math, statistics, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path

SOURCE = Path(__file__).with_suffix(".cpp")
HERE = SOURCE.parents[1] / "results/fern-xz-depth-20261218"
CENTER, STEP, SE, GROUPS, BASE = 11.28061, 0.003, 0.00005, 256, 841220261218


def laws(p):
    h = (1 - (1 - 2 * p) ** 5) / 2
    z = [
        (
            math.comb(84, k) * h**k * (1 - h) ** (84 - k),
            0.5 / (1 + (h / (1 - h)) ** (84 - 2 * k)),
        )
        for k in range(85)
    ]
    mass, bias = [], []
    for d in range(3):
        a, b = p**d * (1 - p) ** (5 - d), p ** (5 - d) * (1 - p) ** d
        mass.append(math.comb(5, d) * (a + b))
        bias.append((a - b) / (a + b))
    x = []
    for i in range(85):
        for j in range(85 - i):
            n = (i, j, 84 - i - j)
            q = (
                math.comb(84, i)
                * math.comb(84 - i, j)
                * math.prod(t**k for t, k in zip(mass, n))
            )
            x.append((q, math.prod(t**k for t, k in zip(bias, n))))
    return x, z


def alias(law, bits):
    n = 1 << bits
    scale = 1 << (64 - bits)
    if abs(math.fsum(t[0] for t in law) - 1) > 1e-12:
        raise ValueError("mass")
    pairs = law + [(0.0, 0.0)] * (n - len(law))
    q = [a * n for a, _ in pairs]
    low, high = [], []
    for i, v in enumerate(q):
        (low if v < 1 else high).append(i)
    out = [(scale, x, x) for _, x in pairs]
    while low and high:
        i, j = low.pop(), high.pop()
        out[i] = (round(q[i] * scale), pairs[i][1], pairs[j][1])
        q[j] -= 1 - q[i]
        (low if q[j] < 1 else high).append(j)
    return out


@cache
def tables(k):
    x, z = laws((CENTER + STEP * (k - 1)) / 100)
    return "".join(f"{a} {b} {c}\n" for a, b, c in alias(x, 12) + alias(z, 7))


@cache
def stamp(k, fresh=False):
    return hashlib.sha256(
        (unit(fresh))
        + SOURCE.with_name("fern_entropy.cpp").read_bytes()
        + tables(k).encode()
    ).hexdigest()


def unit(fresh):
    base = SOURCE.read_bytes()
    if not fresh:
        return base
    header, delim, _ = base.partition(b"int main(")
    if not delim:
        raise ValueError("missing simulator entry point")
    return header + SOURCE.with_name("fern_xz_resampled.cpp").read_bytes()


def seed_for(k, g, fresh):
    return 841230261218 + 10000 * k + g if fresh else BASE + 1000 * k + g


def build(exe, fresh=False):
    cmd = ["c++", "-std=c++17", "-O3", "-ffp-contract=off"]
    if sys.platform == "darwin":
        sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
        cmd += ["-isystem", sdk + "/usr/include/c++/v1"]
    subprocess.run(
        [*cmd, "-I", SOURCE.parent, "-x", "c++", "-", "-o", exe],
        input=unit(fresh),
        check=True,
    )


def draw(exe, k, g, depth=9, fresh=False):
    seed = seed_for(k, g, fresh)
    n, s, s2 = subprocess.check_output(
        [exe, str(seed), str(depth)], text=True, input=tables(k)
    ).split()
    return [seed, stamp(k, fresh), int(n), float(s), float(s2)]


def validate(row, k, g, fresh=False):
    seed, h, n, s, s2 = row
    if (seed, h, n) != (seed_for(k, g, fresh), stamp(k, fresh), 9216) or not (
        0 <= s <= 2 * n and s * s / n - 1e-8 <= s2 <= 2 * s + 1e-8
    ):
        raise ValueError("invalid group")


def simulate(folder, workers, fresh=False):
    folder.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "sample"
        build(exe, fresh)

        def work(pair):
            k, g = pair
            f = folder / f"{k}-{g}.json"
            row = (
                json.loads(f.read_text())
                if f.exists()
                else draw(exe, k, g, fresh=fresh)
            )
            validate(row, k, g, fresh)
            if not f.exists():
                f.with_suffix(".tmp").write_text(json.dumps(row))
                f.with_suffix(".tmp").replace(f)
            return row

        with ThreadPoolExecutor(workers) as pool:
            rows = []
            for row in pool.map(
                work,
                ((k, g) for g in range(1024 if fresh else GROUPS) for k in range(3)),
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


def stats(rows, fresh=False):
    size = 1024 if fresh else GROUPS
    if len(rows) != 3 * size:
        raise ValueError("incomplete run")
    points = []
    samples = []
    for k in range(3):
        group = rows[k::3]
        for g, row in enumerate(group):
            validate(row, k, g, fresh)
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
        groups_per_point=size,
        leaves_per_group=8 * 5**9,
        correlated_roots_per_group=9216,
        points=points,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument(
        "--simulate", type=Path, help="checkpoint directory for a new simulation"
    )
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    a.output.parent.mkdir(exist_ok=True, parents=True)
    estimates = []
    for fresh, name in [(False, "batches.json"), (True, "resampled.json")]:
        if a.simulate:
            rows = simulate(a.simulate / Path(name).stem, a.workers, fresh)
            a.output.with_name(name).write_text(json.dumps(rows) + "\n")
        else:
            rows = json.loads((HERE / name).read_text())
        estimates.append(dict(refresh=fresh, **stats(rows, fresh)))
    a.output.write_text(json.dumps(estimates, indent=2) + "\n")
    with a.output.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[k for k in estimates[0] if k != "points"],
            lineterminator="\n",
            extrasaction="ignore",
        )
        w.writeheader()
        w.writerows(estimates)


if __name__ == "__main__":
    main()
