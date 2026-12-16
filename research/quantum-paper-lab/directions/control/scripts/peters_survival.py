"""Rebuild Fig. 4c and bound fixed-policy test-seed sampling error."""

import argparse
import ast
import csv
import json
import math
import struct
from pathlib import Path
from statistics import NormalDist
from zipfile import ZipFile

from peters_affine import (
    FROZEN_DIR,
    HOT,
    N_TIMES,
    REF_METRICS,
    SEEDS,
    TRAINED_DIR,
    load_curve,
    pooled,
)

ROOT = Path(__file__).resolve().parents[1]
TEST_SEEDS = tuple(range(3000000, 3001000))
ENERGY_INDEX = 20
PRIOR = "results/peters-sac-20261212/diagnostics/affine-hot-paired.json"


def member(archive, name, dtype, shape, fmt):
    with archive.open(name + ".npy") as stream:
        if stream.read(6) != b"\x93NUMPY":
            raise ValueError("invalid NPY magic")
        version = stream.read(2)[0]
        length_fmt = {1: "<H", 2: "<I"}.get(version)
        if length_fmt is None:
            raise ValueError("unsupported NPY version")
        size = struct.unpack(length_fmt, stream.read(struct.calcsize(length_fmt)))[0]
        header = ast.literal_eval(stream.read(size).decode("latin-1"))
        if (header["descr"], header["shape"], header["fortran_order"]) != (
            dtype,
            shape,
            False,
        ):
            raise ValueError(f"unexpected NPY schema for {name}")
        return struct.unpack(f"<{math.prod(shape)}{fmt}", stream.read())


def load(path):
    n, mean = load_curve(path)
    shape = (len(TEST_SEEDS),)
    with ZipFile(path) as archive:
        seeds = member(archive, "seeds", "<i8", shape, "q")
        kept = member(archive, "retained", "|b1", shape, "?")
        energy = member(archive, "energy20", "<f8", shape, "d")
        m2 = member(archive, "curve_m2", "<f8", (N_TIMES,), "d")
    if tuple(sorted(seeds)) != TEST_SEEDS or sum(kept) != n:
        raise ValueError("unexpected test IDs or survivor count")
    aligned = dict(zip(seeds, zip(kept, energy)))
    mask, energy = zip(*(aligned[seed] for seed in TEST_SEEDS))
    retained = [e for e, keep in zip(energy, mask) if keep]
    require_close(math.fsum(retained) / n, mean[ENERGY_INDEX])
    require_close(
        math.fsum((e - mean[ENERGY_INDEX]) ** 2 for e in retained), m2[ENERGY_INDEX]
    )
    if any(not math.isfinite(v) or v < 0 for v in m2):
        raise ValueError("invalid curve_m2")
    return n, mean, m2, mask, energy


def require_close(actual, expected):
    if not math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-9):
        raise ValueError(f"inconsistent archived statistic: {actual} vs {expected}")


def cluster_se(scores):
    n = len(scores)
    center = math.fsum(scores) / n
    return math.sqrt(n / (n - 1) * math.fsum((s - center) ** 2 for s in scores))


def score_bound(sides, t):
    """Upper bound the norm of centered cluster scores from margins."""
    known = [0.0] * len(sides[0][0][0][3])
    residual = raw = 0.0
    for records, total, mean, sign in sides:
        for n, curve, m2, mask, _ in records:
            offset = curve[t] - mean
            shift = sign * offset / total
            for i, keep in enumerate(mask):
                if keep:
                    known[i] += shift
            residual += math.sqrt(m2[t]) / total
            raw += math.sqrt(m2[t] + n * offset**2) / total
    n = len(known)
    correction = math.sqrt(n / (n - 1))
    return min(correction * raw, cluster_se(known) + correction * residual)


def common_interval(records, common_masks, t):
    center = radius = count = 0
    for (n, mean, m2, _, _), mask in zip(records, common_masks):
        k = sum(mask)
        count += k
        center += k * mean[t]
        radius += math.sqrt(m2[t] * k * (n - k) / n)
    return (center - radius) / count, (center + radius) / count


def point_energy(records, total, mean, common_masks):
    scores = [0.0] * len(common_masks[0])
    common = []
    for (_, _, _, mask, energy), shared in zip(records, common_masks):
        for i, (keep, both, value) in enumerate(zip(mask, shared, energy)):
            if keep:
                scores[i] += (value - mean) / total
            if both:
                common.append(value)
    return scores, math.fsum(common) / len(common)


PAIRED = "results/peters-survival-20261216/paired.csv"


def analyze(root, paired=None):
    with (paired or root / PAIRED).open(newline="", encoding="utf-8") as stream:
        replay = list(csv.DictReader(stream))
    if [int(r["index"]) for r in replay] != list(range(N_TIMES)):
        raise ValueError("expected the full ordered replay")
    ref = json.loads((root / REF_METRICS).read_text())["hot_curves"]["affine"]
    prior = json.loads((root / PRIOR).read_text())
    previous = {p["curve_index"]: p for p in prior["points"]}
    names = [f"affine_{seed}_{HOT}.npz" for seed in SEEDS]
    author, trained = [
        [load(root / directory / name) for name in names]
        for directory in (FROZEN_DIR, TRAINED_DIR)
    ]
    na, a = pooled([r[:2] for r in author])
    nb, b = pooled([r[:2] for r in trained])
    masks = [
        tuple(x and y for x, y in zip(ar[3], br[3])) for ar, br in zip(author, trained)
    ]
    counts = []
    for name, ar, br, mask in zip(names, author, trained, masks):
        both = sum(mask)
        cohort = dict(
            both=both,
            author_only=ar[0] - both,
            retrained_only=br[0] - both,
            neither=len(TEST_SEEDS) - ar[0] - br[0] + both,
        )
        if cohort != prior["cohorts_by_policy"][name[:-4]]:
            raise ValueError("paired survival counts differ from earlier replay")
        counts.append({"policy": name[:-4], **cohort})
    sa, ca = point_energy(author, na, a[ENERGY_INDEX], masks)
    sb, cb = point_energy(trained, nb, b[ENERGY_INDEX], masks)
    exact = cluster_se([y - x for x, y in zip(sa, sb)])
    critical = NormalDist().inv_cdf(1 - 0.05 / (2 * N_TIMES))
    rows = []
    for t in range(N_TIMES):
        delta = b[t] - a[t]
        for field, value in (("author", a[t]), ("trained", b[t]), ("delta", delta)):
            require_close(value, ref[field][t])
        bound = score_bound(((author, na, a[t], -1), (trained, nb, b[t], 1)), t)
        alo, ahi = common_interval(author, masks, t)
        blo, bhi = common_interval(trained, masks, t)
        se, common_a, common_b = (
            float(replay[t][k])
            for k in ("cluster_se", "author_common", "trained_common")
        )
        if not 0 <= se <= bound + 1e-9:
            raise ValueError("replay SE outside moment bounds")
        if not (
            alo - 1e-9 <= common_a <= ahi + 1e-9
            and blo - 1e-9 <= common_b <= bhi + 1e-9
        ):
            raise ValueError("common mean outside moment bounds")
        if t == ENERGY_INDEX:
            require_close(se, exact)
            require_close(common_a, ca)
            require_close(common_b, cb)
        if t in previous:
            p = previous[t]
            require_close(p["delta"], delta)
            require_close(p["author_common"], common_a)
            require_close(p["retrained_common"], common_b)
        common_delta = common_b - common_a
        common_lo, common_hi = blo - ahi, bhi - alo
        if not common_lo - 1e-9 <= common_delta <= common_hi + 1e-9:
            raise ValueError("common difference exceeds moment bounds")
        width = critical * se
        tol = ref["tolerance"][t]
        rows.append(
            dict(
                index=t,
                time_ms=ref["time_ms"][t],
                author=a[t],
                trained=b[t],
                delta=delta,
                original_tolerance=tol,
                original_outside=abs(delta) > tol + math.ulp(max(a[t], b[t])),
                test_se_exact=se,
                test_se_upper=bound,
                test_half_width=width,
                test_low=delta - width,
                test_high=delta + width,
                test_excludes_zero=abs(delta) > width,
                test_interval_beyond_original_tolerance=abs(delta) - width > tol,
                decomposition_source="paired_simulation",
                author_common=common_a,
                trained_common=common_b,
                common_delta=common_delta,
                author_only_shift=a[t] - common_a,
                trained_only_shift=b[t] - common_b,
                composition=delta - common_delta,
                common_lower=common_lo,
                common_upper=common_hi,
                composition_lower=delta - common_hi,
                composition_upper=delta - common_lo,
            )
        )
    outside = [r["time_ms"] for r in rows if r["original_outside"]]
    if (
        outside != ref["outside_band_times_ms"]
        or N_TIMES - len(outside) != ref["points_passing"]
    ):
        raise ValueError("original curve verdict differs from archive")
    return dict(
        units="microkelvin",
        scenario=HOT,
        test_seed_range=[TEST_SEEDS[0], TEST_SEEDS[-1]],
        test_clusters=len(TEST_SEEDS),
        paired_episodes=len(TEST_SEEDS) * len(SEEDS),
        inputs=[
            str(Path(d) / name) for d in (FROZEN_DIR, TRAINED_DIR) for name in names
        ],
        reference_metrics=REF_METRICS,
        prior_decomposition=PRIOR,
        energy_archive_index=ENERGY_INDEX,
        author_survivors=na,
        trained_survivors=nb,
        cohorts_by_policy=counts,
        original_points_passing=ref["points_passing"],
        original_outside_times_ms=outside,
        test_critical=critical,
        test_resamples=0,
        points=rows,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--paired", type=Path)
    args = parser.parse_args()
    path = args.output
    result = analyze(ROOT, args.paired)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    with path.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(result["points"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(result["points"])


if __name__ == "__main__":
    main()
