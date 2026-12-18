"""Finite-depth dual-Pauli thresholds for Fern's five-qubit code."""

import sys
import argparse, csv, io, json, math, os, subprocess, tempfile
from pathlib import Path

P0 = 0.11230
REFERENCE = 0.993
HERE = Path(__file__).resolve()


def build(binary):
    extra = []
    if sys.platform == "darwin":
        sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
        extra = ["-isystem", sdk + "/usr/include/c++/v1"]
    subprocess.run(
        [
            os.environ.get("CXX", "c++"),
            "-O3",
            "-std=c++17",
            "-ffp-contract=off",
            *extra,
            str(HERE.with_suffix(".cpp")),
            "-o",
            str(binary),
        ],
        check=True,
    )


def sample(level, groups, per_group, seed, binary):
    data = subprocess.check_output(
        [str(binary), str(level), str(P0), str(groups), str(per_group), str(seed)],
        text=True,
    )
    return [
        {k: (int(v) if k in ("group", "trees") else float(v)) for k, v in r.items()}
        for r in csv.DictReader(io.StringIO(data))
    ]


def interpolate_root(rows, groups, omit=None):
    ps = sorted({r["p"] for r in rows})
    means = []
    for p in ps:
        rr = [r for r in rows if r["p"] == p and r["group"] != omit]
        means.append(sum(r["score"] for r in rr) / sum(r["weight"] for r in rr))
    for i in range(len(ps) - 1):
        if means[i] <= 0 <= means[i + 1]:
            return ps[i] + (ps[i + 1] - ps[i]) * (-means[i]) / (means[i + 1] - means[i])
    raise ValueError("fixed p grid does not bracket root")


def jackknife(rows, groups):
    roots = [interpolate_root(rows, groups, g) for g in range(groups)]
    avg = sum(roots) / groups
    se = math.sqrt((groups - 1) / groups * sum((x - avg) ** 2 for x in roots))
    return avg, se, roots


BATCH = HERE.parents[1] / "results/fern-two-depths-20261218/batches.json"


def budget(lev):
    return 65536 >> (lev - 3)


def validate(rows, groups, per):
    expected = [(g, P0 + i * 1e-5, per) for g in range(groups) for i in range(-10, 11)]
    if [(r["group"], r["p"], r["trees"]) for r in rows] != expected:
        raise ValueError("incomplete grid")
    for r in rows:
        if not (
            -r["weight"] <= r["score"] <= r["weight"]
            and 0 < r["weight"] ** 2 <= per * r["square"] * (1 + 1e-10)
        ):
            raise ValueError("inconsistent sums")
        if r["p"] == P0 and not (r["weight"] == r["square"] == per):
            raise ValueError("center weight")


def calculate(
    groups=32, per_group=None, level=None, seed=20261218, binary=None, archive=None
):
    from fern_five_two import root as exact_root

    result = []
    for lev in range(3, 8) if level is None else (level,):
        per = per_group or budget(lev)
        if archive is None:
            with tempfile.TemporaryDirectory() as td:
                exe = Path(binary) if binary else Path(td) / "fern_two_depths"
                if not binary:
                    build(exe)
                rows = sample(lev, groups, per, seed + lev, exe)
        else:
            rows = archive[str(lev)]
        validate(rows, groups, per)
        p = interpolate_root(rows, groups)
        _, se, jroots = jackknife(rows, groups)
        h = -(1 - 2 * p) * math.log2(1 - 2 * p) - 2 * p * math.log2(p)
        # At each grid point, report pooled weighted ESS; root uncertainty is group-delete jackknife.
        near = min({r["p"] for r in rows}, key=lambda x: abs(x - p))
        rr = [r for r in rows if r["p"] == near]
        sw = sum(r["weight"] for r in rr)
        sw2 = sum(r["square"] for r in rr)
        result.append(
            dict(
                level=lev,
                p_root=p,
                p_root_se=se,
                physical_entropy_bits=h,
                difference_from_0_993_bits=h - REFERENCE,
                three_se_entropy_bits=3 * se * abs(2 * math.log2((1 - 2 * p) / p)),
                groups=groups,
                seed=seed + lev,
                trees_per_group=per,
                total_trees=groups * per,
                root_bracket=[min(r["p"] for r in rows), max(r["p"] for r in rows)],
                root_interpolation="linear on fixed 1e-5 p grid; per-group delete-one roots",
                effective_sample_size=sw * sw / sw2,
                meets_both_0_0005_gates=abs(h - REFERENCE) <= 0.0005
                and 3 * se * abs(2 * math.log2((1 - 2 * p) / p)) <= 0.0005,
                delete_group_roots=jroots,
            )
        )
    # Preserve the previous exact 0--2 result as regression/reference data.
    low = []
    for lev in range(3):
        _, p, logical = exact_root(lev)
        h = -(1 - 2 * p) * math.log2(1 - 2 * p) - 2 * p * math.log2(p)
        low.append(
            dict(
                level=lev,
                p_root=p,
                logical_entropy_bits=logical,
                physical_entropy_bits=h,
                difference_from_0_993_bits=h - REFERENCE,
                method="exact enumeration (existing fern_five_two.py)",
            )
        )
    return dict(
        paper="Jesse Fern, arXiv:quant-ph/0703258v3, p.5 §IX",
        paper_reference_bits=REFERENCE,
        model="[[5,1,3]], iid Pauli (I,X,Y,Z)=(1-2p,p,0,p), adaptive syndrome retention",
        metric="H(logical|syndrome)=1 root; physical four-outcome entropy at root",
        comparison_tolerances_bits={"absolute_difference": 0.0005, "three_SE": 0.0005},
        fixed_p0=P0,
        high_levels=result,
        low_level_exact_regression=low,
        limitations="Finite levels only; high-level root is grouped importance-sampling estimate with linear interpolation on fixed grid. No infinite-depth extrapolation.",
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    ap.add_argument("--groups", type=int, default=32)
    ap.add_argument("--per-group", type=int)
    ap.add_argument("--level", type=int, choices=range(3, 8))
    ap.add_argument("--seed", type=int, default=20261218)
    ap.add_argument("--binary")
    ap.add_argument("--simulate", action="store_true")
    a = ap.parse_args()
    out = Path(a.output)
    fresh = (
        a.simulate
        or a.binary
        or a.groups != 32
        or a.per_group is not None
        or a.seed != 20261218
    )
    archive = None if fresh else json.loads(BATCH.read_text())
    data = calculate(a.groups, a.per_group, a.level, a.seed, a.binary, archive)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    with out.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=list(data["high_levels"][0]), lineterminator="\n"
        )
        w.writeheader()
        w.writerows(data["high_levels"])


if __name__ == "__main__":
    main()
