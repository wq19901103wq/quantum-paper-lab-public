#!/usr/bin/env python3
"""Offline Fig.5c scale comparison."""

import argparse, csv, hashlib, json, math, sys, zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import atommovr_pairs as pairs
from atommovr_pairs import read_npy, require

LOCAL = ROOT / "results/atommovr-fig5c-20261210"
AUTHOR = ROOT / "results/atommovr-fig5c-author-20261106/metrics.json"
N = [4, 16, 36, 64, 100, 144]
ALGS = ["InsideOut", "NaiveParHung"]
SHOTS = 1000
ALPHA = 0.05


def fisher_two_sided(a, b, n=SHOTS):
    k = a + b
    lo, hi = max(0, k - n), min(n, k)
    w = lambda x: math.comb(n, x) * math.comb(n, k - x)
    wo = w(a)
    return sum(w(x) for x in range(lo, hi + 1) if w(x) <= wo) / math.comb(2 * n, k)


def holm(pvals):
    m = len(pvals)
    order = sorted(range(m), key=lambda i: (pvals[i], i))
    out = [0.0] * m
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * pvals[i]))
        out[i] = run
    return out


def pair_bounds(a, b, n=SHOTS):
    lo, hi = max(0, a + b - n), min(a, b)
    return {
        "n11": [lo, hi],
        "n10": [a - hi, a - lo],
        "n01": [b - hi, b - lo],
        "n00": [n - a - b + lo, n - a - b + hi],
    }


def paired_table(left, right):
    c = Counter(zip(left, right))
    return {
        "n11": c[True, True],
        "n10": c[True, False],
        "n01": c[False, True],
        "n00": c[False, False],
    }


def change_counts(t):
    return {-1: t["n10"], 0: t["n11"] + t["n00"], 1: t["n01"]}


def permutation_p(c1, c2):
    n1, n2 = sum(c1.values()), sum(c2.values())
    pool = {v: c1.get(v, 0) + c2.get(v, 0) for v in (-1, 0, 1)}
    total = sum(v * c for v, c in pool.items())
    obs = sum(v * c for v, c in c1.items())
    target = abs(obs * n2 - (total - obs) * n1)
    num = 0
    for xp in range(min(pool[1], n1) + 1):
        for xm in range(min(pool[-1], n1 - xp) + 1):
            xz = n1 - xp - xm
            if xz <= pool[0] and abs((xp - xm) * n2 - (total - xp + xm) * n1) >= target:
                num += (
                    math.comb(pool[1], xp)
                    * math.comb(pool[-1], xm)
                    * math.comb(pool[0], xz)
                )
    return num / math.comb(n1 + n2, n1)


SOURCE_SHA = "2656cb1bfcdb25d12f70b0776383fc4c589fc6b2efcf818a88897fe3f1b09c0b"
SUMMARY = ROOT / "results/atommovr-scale-20261216/author_patterns.json"


def patterns(columns):
    counts = Counter(
        "".join("1" if v else "0" for v in flags) for flags in zip(*columns)
    )
    return dict(sorted(counts.items()))


def extract(source):
    # Optional: recreate the aggregate patterns from the published NetCDF3.
    import ast
    from scipy.io import netcdf_file

    require(
        hashlib.sha256(source.read_bytes()).hexdigest() == SOURCE_SHA, "wrong archive"
    )
    with netcdf_file(source, "r", mmap=False) as nc:
        labels = [
            x.tobytes().rstrip(b"\x00").decode() for x in nc.variables["algorithm"].data
        ]
        require(labels == ALGS, "algorithm order")

        def field(name):
            values = nc.variables[name].data
            return [
                ast.literal_eval(row.tobytes().rstrip(b"\x00").decode())
                for row in values.reshape(12, -1)
            ]

        fills, targets, atoms = map(field, ["filling fraction", "n targets", "n atoms"])
        require(all(len(x) == SHOTS for x in fills + atoms), "shots")
        require(targets == [[size] * SHOTS for size in N] * 2, "targets")
        flags = [[x == 1 for x in row] for row in fills]
        require(
            [sum(f) / SHOTS for f in flags]
            == nc.variables["success rate"].data.ravel().tolist(),
            "rates",
        )
    return dict(
        source_sha256=SOURCE_SHA,
        algorithms={
            name: patterns(flags[a * 6 : (a + 1) * 6]) for a, name in enumerate(ALGS)
        },
        naive_count_disagreements_by_size=[
            sum(x != y for x, y in zip(row, atoms[6])) for row in atoms[6:]
        ],
    )


def transitions(counts):
    require(
        sum(counts.values()) == SHOTS
        and all(
            len(s) == 6 and set(s) <= set("01") and type(n) is int and n > 0
            for s, n in counts.items()
        ),
        "patterns",
    )
    return dict(
        successes=[sum(n for s, n in counts.items() if s[j] == "1") for j in range(6)],
        recovered_columns=sum(n for s, n in counts.items() if "01" in s),
        adjacent_recoveries=[
            sum(n for s, n in counts.items() if s[j : j + 2] == "01") for j in range(5)
        ],
        adjacent_failures=[
            sum(n for s, n in counts.items() if s[j : j + 2] == "10") for j in range(5)
        ],
    )


def analyze(summary=None):
    if summary is None:
        summary = json.loads(SUMMARY.read_text())
    require(summary["source_sha256"] == SOURCE_SHA, "summary source")
    ver, _ = pairs.analyze()  # validates arrays, 240 batches, shared pool, both metrics
    require(
        ver["shots_per_algorithm_point"] == SHOTS
        and "local shots paired" in ver["pairing_status"],
        "pairing",
    )
    au = json.loads(AUTHOR.read_text())
    with zipfile.ZipFile(LOCAL / "arrays.npz") as z:
        shape, fill = read_npy(z.read("filling_fraction.npy"))
    require(shape == (2, 6, SHOTS), "shape")

    def flag(a, p):
        off = (a * 6 + p) * SHOTS
        return [fill[off + j] == 1 for j in range(SHOTS)]

    rows = []
    tests = []
    algs = []
    for a, name in enumerate(ALGS):
        pts = []
        for p, target in enumerate(N):
            ls = ver["algorithms"][a]["points"][p]["successes"]
            as_ = au["successes"][a][p]
            require(0 <= as_ <= SHOTS, "author count")
            item = dict(
                algorithm=name,
                n_targets=target,
                shots=SHOTS,
                author_successes=as_,
                local_successes=ls,
                author_rate=as_ / SHOTS,
                local_rate=ls / SHOTS,
                difference_pp=(ls - as_) / 10.0,
                fisher_p=fisher_two_sided(ls, as_),
            )
            pts.append(item)
            tests.append(item)
            rows.append(item)
        algs.append(dict(algorithm=name, points=pts))
    for item, q in zip(tests, holm([x["fisher_p"] for x in tests])):
        item.update(holm_p=q, reject_holm=q < ALPHA)
    eps = {}
    for a, name in enumerate(ALGS):
        left, right = flag(a, 0), flag(a, 5)
        lt = paired_table(left, right)
        require(
            all(
                lo <= lt[k] <= hi
                for k, (lo, hi) in pair_bounds(sum(left), sum(right)).items()
            ),
            "local pair",
        )
        ab = pair_bounds(au["successes"][a][0], au["successes"][a][-1])
        narrow = all(lo == hi for lo, hi in ab.values())
        at = {k: v[0] for k, v in ab.items()} if narrow else None
        author_counts = summary["algorithms"][name]
        local_counts = patterns([flag(a, p) for p in range(len(N))])
        joint = {
            key: transitions(data)
            for key, data in (("author", author_counts), ("local", local_counts))
        }
        require(joint["author"]["successes"] == au["successes"][a], "author patterns")
        require(
            joint["local"]["successes"]
            == [p["local_successes"] for p in algs[a]["points"]],
            "local patterns",
        )
        algs[a]["by_column"] = joint
        require(
            narrow
            and at["n11"]
            == sum(n for s, n in author_counts.items() if s[0] == s[-1] == "1"),
            "author endpoint",
        )
        lc = (lt["n01"] - lt["n10"]) / SHOTS
        ac = (au["successes"][a][-1] - au["successes"][a][0]) / SHOTS
        eps[name] = dict(
            first_n=N[0],
            last_n=N[-1],
            local_paired_table=lt,
            local_marginal_table_bounds=pair_bounds(sum(left), sum(right)),
            author_joint_table_available=True,
            author_marginal_table_bounds=ab,
            author_paired_table_if_identifiable=at,
            local_change_pp=100 * lc,
            author_change_pp=100 * ac,
            difference_in_differences_pp=100 * (lc - ac),
            paired_change_exact_p=permutation_p(change_counts(lt), change_counts(at))
            if narrow
            else None,
        )
    for name, q in zip(ALGS, holm([eps[n]["paired_change_exact_p"] for n in ALGS])):
        eps[name].update(endpoint_holm_p=q, reject_endpoint_holm=q < ALPHA)
    for a, name in enumerate(ALGS):
        algs[a]["endpoint"] = eps[name]
    files = [
        LOCAL / "arrays.npz",
        LOCAL / "batches.zip",
        LOCAL / "initial-pool.npy",
        LOCAL / "metrics.json",
        AUTHOR,
    ]
    metrics = dict(
        scope="AtomMovr Fig.5c offline comparison",
        new_simulation_shots=0,
        alpha=ALPHA,
        pointwise_family=dict(
            definition="2 algorithms x 6 scales local vs author Fisher",
            tests=12,
            correction="Holm",
            zero_cells_included=True,
        ),
        endpoint_family=dict(
            definition="first-last paired change, 2 algorithms",
            tests=2,
            correction="Holm",
        ),
        pairing=dict(
            local_columns_verified=True,
            local_basis="arrays.npz + batches + shared pool",
            author_columns_verified=False,
            author_basis="stored shot order, initial arrays unavailable",
            author_source_sha256=SOURCE_SHA,
            naive_count_disagreements_by_size=summary[
                "naive_count_disagreements_by_size"
            ],
            initial_species_min=ver["initial_species_min"],
        ),
        algorithms=algs,
        input_sha256={
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in files
        },
        notes=["p/sqrt(1000) is not a CI.", "Non-rejection is not equivalence."],
    )
    return metrics, rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--source", type=Path, help="Original NetCDF3 (requires SciPy)")
    args = ap.parse_args()
    summary = extract(args.source) if args.source else None
    metrics, rows = analyze(summary)
    require(args.output.name == "metrics.json", "output must be DIR/metrics.json")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if summary is not None:
        args.output.with_name("author_patterns.json").write_text(
            json.dumps(summary, indent=2) + "\n"
        )
    args.output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    fields = [
        "algorithm",
        "n_targets",
        "shots",
        "author_successes",
        "local_successes",
        "author_rate",
        "local_rate",
        "difference_pp",
        "fisher_p",
        "holm_p",
        "reject_holm",
    ]
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows({k: r[k] for k in fields} for r in rows)


if __name__ == "__main__":
    main()
