"""Steane table III levels 1-7 joint Pauli Monte Carlo."""

import argparse, csv, io, json, os, subprocess, tempfile
from pathlib import Path

CPP = Path(__file__).resolve().with_suffix(".cpp")
import sys, math, statistics

sys.path.insert(0, str(CPP.parent))
import fern_adaptive as adaptive


def combine(rows):
    if len(rows) != 7 or any(len(r) != 4 for r in rows):
        raise ValueError("need seven IXYZ rows")
    u = [0.0] * 4
    for a in range(8):
        for b in range(8):
            for k in range(4):
                v = 1.0
                for j in range(7):
                    i = j + 1
                    g = ((a & i).bit_count() & 1) ^ (3 * ((b & i).bit_count() & 1))
                    v *= rows[j][g ^ k]
                u[k] += v
    z = sum(u)
    if z <= 0:
        raise ValueError("zero mass")
    return [x / z for x in u]


def sectors(ps):
    _, _, orbits = adaptive.layout("steane", "III")
    assert len(orbits) == 930
    values = [" ".join(map(str, (n, *item))) for item, n in orbits]
    for p in ps:
        groups = adaptive.class_posteriors("steane", "III", p)
        assert len(groups) == 5
        values.extend(" ".join(map(str, (w, *r))) for w, r in groups)
    return "\n".join(values) + "\n"


CONFIG = {
    1: (32, 8192, 20261218, [0.06259214551567]),
    2: (32, 8192, 20261218, [0.06267145801318]),
    3: (40, 1048576, 20261218, [0.06265, 0.062665, 0.06268, 0.062695, 0.06271]),
    4: (32, 786432, 20262218, [0.06266, 0.062675, 0.06269, 0.062705, 0.06272]),
    5: (32, 163840, 20263218, [0.062685, 0.0627, 0.062715]),
    6: (32, 49152, 20264218, [0.062685, 0.0627, 0.062715]),
    7: (32, 16384, 20265218, [0.062685, 0.0627, 0.062715]),
}


def sample(exe, level, config, threads):
    g, t, seed, ps = config
    inp = sectors(ps) if level >= 5 else ""
    return subprocess.check_output(
        [
            str(exe),
            str(g),
            str(t),
            str(level),
            str(threads),
            str(ps[len(ps) // 2]),
            str(seed),
            *map(str, ps),
        ],
        input=inp,
        text=True,
    )


def regression(exe):
    ps = [0.0625] * 3
    r = subprocess.run(
        [str(exe), "1", "1", "5", "1", ".0625", "123", *map(str, ps)],
        input=sectors(ps),
        capture_output=True,
        text=True,
        check=True,
    )
    values = [
        tuple(map(float, line.split()[1:]))
        for line in r.stderr.splitlines()
        if line.startswith("second ")
    ]
    if len(values) != 3 or any(
        abs(mass - 1) > 1e-10 or abs(ent - 0.9936169373241311) > 1e-10
        for mass, ent in values
    ):
        raise ValueError(values)
    return values[0]


def parse(raw, config):
    g, t, seed, ps = config
    rows = list(csv.DictReader(io.StringIO(raw)))
    if len(rows) != g * len(ps):
        raise ValueError("incomplete batch")
    values = []
    for j, row in enumerate(rows):
        if (int(row["group"]), int(row["trees"]), float(row["p"])) != (
            j // len(ps),
            t,
            ps[j % len(ps)],
        ):
            raise ValueError("group/grid mismatch")
        v = [float(row[k]) for k in ("sum_w_h_minus_1", "sum_w", "sum_w2")]
        if not all(math.isfinite(x) for x in v) or not v[1] > 0 or not v[2] > 0:
            raise ValueError("invalid sums")
        values.append(v)
    return dict(groups=g, per_group=t, seed=seed, grid=ps, sums=values)


def root(ps, ys):
    for x, y, a, b in zip(ps, ps[1:], ys, ys[1:]):
        if a <= 0 <= b and b > a:
            return x - a * (y - x) / (b - a)
    return None


def analyze(level, batch):
    g, t, ps = batch["groups"], batch["per_group"], batch["grid"]
    values = batch["sums"]
    if len(values) != len(ps) * g:
        raise ValueError("missing grid entry")
    means = []
    grid = []
    columns = []
    for i, p in enumerate(ps):
        r = values[i :: len(ps)]
        num = [v[0] / t for v in r]
        columns.append(num)
        means.append(statistics.mean(num))
        sw = math.fsum(v[1] for v in r)
        grid.append(
            dict(
                p=p,
                weighted_residual=means[-1],
                se=statistics.stdev(num) / math.sqrt(g),
                mean_weight=sw / (g * t),
                effective_trees=sw * sw / math.fsum(v[2] for v in r),
            )
        )
    data = dict(
        level=level, trees=g * t, physical_positions_per_tree=7**level, grid=grid
    )
    if level <= 2:
        data.update(
            exact_threshold_pct=ps[0] * 100,
            regression_ok=abs(means[0]) <= 3 * grid[0]["se"],
        )
        return data
    r = root(ps, means)
    omitted = [
        root(ps, [(g * m - col[k]) / (g - 1) for m, col in zip(means, columns)])
        for k in range(g)
    ]
    se = None
    if r is not None and None not in omitted:
        se = statistics.stdev(omitted) * (g - 1) / math.sqrt(g)
    paper = [6.268, 6.269, 6.270, 6.270, 6.270][level - 3]
    delta = r * 100 - paper if r is not None else None
    three = se * 300 if se is not None else None
    data.update(
        paper_percent=paper,
        estimate_percent=r * 100 if r is not None else None,
        delta_pp=delta,
        three_se_pp=three,
        point_pass=delta is not None and abs(delta) <= 0.0005,
        precision_pass=three is not None and three <= 0.0005,
    )
    data["passed"] = data["point_pass"] and data["precision_pass"]
    # Supplemental reading only. Do not use this to determine "passed".
    extra = [6.2688, 6.2696, 6.2700, 6.2703, 6.2703][level - 3]
    diff = None if r is None else 100 * r - extra
    data.update(
        next_digit_pct=extra,
        next_digit_delta_pp=diff,
        next_digit_intersects=None if three is None else abs(diff) <= three + 0.00005,
        next_digit_point=None if diff is None else abs(diff) <= 0.00005,
    )
    return data


def compile_engine(exe):
    flags = [os.environ.get("CXX", "c++"), "-O3", "-std=c++17", "-ffp-contract=off"]
    if sys.platform == "darwin":
        sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
        flags += ["-isystem", sdk + "/usr/include/c++/v1"]
    subprocess.run([*flags, str(CPP), "-o", str(exe)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--groups", type=int)
    ap.add_argument("--per-group", type=int)
    ap.add_argument("--threads", type=int, default=5)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    out = args.output
    out.parent.mkdir(parents=True, exist_ok=True)
    archive = CPP.parents[1] / "results/fern-steane-joint-20261218/batches.json"
    custom = args.groups is not None or args.per_group is not None
    if custom and not args.fresh:
        ap.error("overrides require --fresh")
    if (
        args.threads < 1
        or (args.groups is not None and args.groups < 2)
        or (args.per_group is not None and args.per_group < 1)
    ):
        ap.error("need >=2 groups, >=1 tree, >=1 thread")
    if args.fresh:
        if custom and out.parent.resolve() == archive.parent.resolve():
            ap.error("use a separate output directory for custom budgets")
        batches = {}
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "steane"
            compile_engine(exe)
            regression(exe)
            for l, (g, t, seed, ps) in CONFIG.items():
                config = (args.groups or g, args.per_group or t, seed, ps)
                batches[str(l)] = parse(sample(exe, l, config, args.threads), config)
        out.with_name("batches.json").write_text(
            json.dumps(batches, separators=(",", ":")) + "\n"
        )
    else:
        batches = json.loads(archive.read_text())
        for l, (g, t, seed, ps) in CONFIG.items():
            b = batches[str(l)]
            if (b["groups"], b["per_group"], b["seed"], b["grid"]) != (g, t, seed, ps):
                raise ValueError("unexpected archive configuration")
    records = [analyze(l, batches[str(l)]) for l in CONFIG]
    result = dict(
        source="Jesse Fern quant-ph/0703258v3 Table III [[7,1,3]]",
        channel="IXYZ=(1-3p,p,p,p)",
        tolerance_pp=0.0005,
        records=records,
        custom_budget=custom,
        passed_levels=[r["level"] for r in records[2:] if r["passed"]],
    )
    out.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    fields = "level trees paper_percent estimate_percent delta_pp three_se_pp point_pass precision_pass passed next_digit_pct next_digit_delta_pp next_digit_intersects next_digit_point".split()
    with out.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=fields, extrasaction="ignore", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(records[2:])


if __name__ == "__main__":
    main()
