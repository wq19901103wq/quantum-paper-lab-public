"""Joint FP/FN test for Winklmann et al. Fig. 11, at fixed simulated scores."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from detection_fig11 import (DETECTION_SOURCE, PHASE_SOURCE, HALF_WIDTH_PT,
                             VARIANT_GROUP, REVIEW_VARIANTS)

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "results/detection-fig11-20261215/reference.csv"
RANKS = ROOT / "results/detection-threshold-20261215/ranks.npz"
VARIANTS = sorted(set(VARIANT_GROUP) - set(REVIEW_VARIANTS))
EXPOSURES = range(5, 41, 5)


def crossing(mu0, sd0, mu1, sd1):
    """Equal-prior log density ratio is strictly decreasing between means."""
    if not mu0 < mu1 or min(sd0, sd1) <= 0:
        raise ValueError("invalid calibration distributions")

    def ratio(x):
        return math.log(sd1 / sd0) + (((x-mu1)/sd1)**2 - ((x-mu0)/sd0)**2)/2

    if not ratio(mu0) > 0 > ratio(mu1):
        raise ValueError("no interior Gaussian intersection")
    lo, hi = mu0, mu1
    for _ in range(60):
        x = (lo + hi) / 2
        if ratio(x) > 0:
            lo = x
        else:
            hi = x
    return (lo + hi) / 2


def pack(scores, labels, old):
    """Retain class order, tie barriers and enough information to verify both cuts."""
    if (scores.shape != (120, 1600) or labels.shape != scores.shape
            or labels.dtype != bool or not np.isfinite(scores).all()):
        raise ValueError("invalid full-scale input")
    stats = []
    for occupied in (False, True):
        sample = scores[:20][labels[:20] == occupied]
        stats.extend([sample.mean(), sample.std()])
    vals = scores[20:].ravel()
    order = np.argsort(vals, kind="stable")
    x = vals[order]
    y = labels[20:].ravel()[order]
    bounds = []
    for t in (old, crossing(*stats)):
        k = int(np.searchsorted(x, t, side="right"))
        if not 0 < k < len(x):
            raise ValueError("expected internal cut")
        bounds.extend((k, x[k-1], x[k]))
    return np.packbits(y), np.flatnonzero(np.diff(x) == 0) + 1, stats + bounds


def records():
    rows = {}
    for path in (DETECTION_SOURCE, PHASE_SOURCE):
        for r in json.loads((ROOT / path).read_text())["records"]:
            if path == PHASE_SOURCE and r["algorithm"] != "sr_phase":
                continue
            rows[r["algorithm"], r["exposure_ms"]] = r
    return rows


def archive(directory, dest, old):
    """Optional rebuild from the two full runs, with no resampling."""
    data = {}
    for ms in EXPOSURES:
        first = None
        for src in (DETECTION_SOURCE, PHASE_SOURCE):
            with np.load(directory / Path(src).parent.name / f"{ms}ms-scores.npz") as raw:
                truth = raw["labels"]
                if first is not None and not np.array_equal(first, truth):
                    raise ValueError("phase run labels differ")
                first = truth
                for v in VARIANTS:
                    if (src == PHASE_SOURCE) != (v == "sr_phase"):
                        continue
                    y, ties, cuts = pack(raw[v], truth, old[v, ms]["threshold"])
                    key = f"{v}_{ms}"
                    data[key], data[key+"_ties"], data[key+"_cuts"] = y, ties, cuts
    np.savez_compressed(dest, **data)


def rates(y, ties):
    """As threshold increases, empty sites remove FPs and occupied sites add FNs."""
    if not y.any() or y.all():
        raise ValueError("both classes required")
    fn = np.r_[0, y.cumsum(dtype=np.int64)]
    n0 = len(y) - fn[-1]
    fp = n0 - np.arange(len(fn)) + fn
    valid = np.ones(len(fn), bool)
    valid[ties] = False
    return np.stack((fp, fn)), np.array([n0, fn[-1]]), valid


def distance(counts, totals, target, scale):
    with np.errstate(divide="ignore"):
        return np.abs(np.log10(counts / (totals * target)[:, None])) * scale[:, None]


def compare(data, ref, old, v, ms):
    key = f"{v}_{ms}"
    y = np.unpackbits(data[key])
    counts, totals, legal = rates(y, data[key+"_ties"])
    if list(totals) != [old["empty_sites"], old["occupied_sites"]] or len(y) != 160000:
        raise ValueError("incorrect denominators")
    pars = data[key+"_cuts"]
    threshold = crossing(*pars[:4])
    a, b = int(pars[4]), int(pars[7])
    for k, t, low, high in [(a, old["threshold"], *pars[5:7]), (b, threshold, *pars[8:])]:
        if not (legal[k] and low <= t < high):
            raise ValueError("cut does not match the stored adjacent scores")
    if list(counts[:, a]) != [old["fp"], old["fn"]]:
        raise ValueError("different held-out classification")
    method = VARIANT_GROUP[v]
    target, scale = np.array([ref[method, ms, kind] for kind in ("FP", "FN")]).T
    offsets = distance(counts, totals, target, scale)
    worst = offsets.max(axis=0)
    worst[~legal] = np.inf
    best = int(worst.argmin())
    row = dict(method=method, variant=v, exposure_ms=ms, empty=totals[0], occupied=totals[1],
               valid_cuts=int(legal.sum()), admissible=int((worst <= HALF_WIDTH_PT).sum()),
               old_threshold=old["threshold"], gaussian_threshold=threshold,
               paper_fp=target[0], paper_fn=target[1])
    for name, k in (("old", a), ("gaussian", b), ("bound", best)):
        row[name+"_cut"] = k
        for i, kind in enumerate(("fp", "fn")):
            val = counts[i, k] / totals[i]
            row[name+"_"+kind] = val
            row[name+"_"+kind+"_delta"] = val - target[i]
            row[name+"_"+kind+"_hit"] = int(offsets[i, k] <= HALF_WIDTH_PT)
        row[name+"_max_pt"] = worst[k]
        row[name+"_joint"] = int(worst[k] <= HALF_WIDTH_PT)
    return row


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--scores", type=Path, help="results directory containing both raw score runs")
    p.add_argument("--ranks", type=Path, default=RANKS)
    args = p.parse_args()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    old = records()
    path = args.ranks
    if args.scores:
        path = args.output.with_name("ranks.npz")
        archive(args.scores, path, old)
    with REF.open() as f:
        ref = {}
        for r in csv.DictReader(f):
            scale = float(r["pt_per_decade"])
            ref[r["method"], int(r["exposure_ms"]), r["kind"]] = (
                10**(-float(r["y_pt"])/scale), scale)
    with np.load(path, allow_pickle=False) as data:
        rows = [compare(data, ref, old[v, ms], v, ms) for v in VARIANTS for ms in EXPOSURES]
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    summary = dict(paper_reproduced=False, pairs=len(rows), half_width_pt=HALF_WIDTH_PT,
                   legal_cuts=sum(r["valid_cuts"] for r in rows),
                   bound_scope="minimum of max(FP,FN) absolute PDF offsets on test labels")
    for name in ("old", "gaussian", "bound"):
        summary[name] = {k: sum(r[name+"_"+k] for r in rows)
                         for k in ("fp_hit", "fn_hit", "joint")}
    args.output.write_text(json.dumps(summary, indent=2)+"\n")


if __name__ == "__main__":
    main()
