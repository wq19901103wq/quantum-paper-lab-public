"""Fit readout scales and compare equal-input aperture changes against arXiv:2409.16856."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from detection_counts import EXPOSURES, HALF_WIDTH_PT, load_reference
from detection_protocol import choose_threshold
from read_detection_half import TIMES

RESULTS = Path(__file__).resolve().parents[1] / "results"
RUN = RESULTS / "detection-aperture-20261216"
BASE = RESULTS / "detection-half-20261216"
NEW = ("gn81", "roi2", "wiener3", "wiener35")
OLD = ("gn_paper", "roi", "wiener10")


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def split_gn(scores, labels):
    t = choose_threshold(scores[:20], labels[:20])
    y = labels[20:]
    pred = scores[20:] > t
    return float(t), np.stack([(pred & ~y).sum(1), (~pred & y).sum(1)], axis=1)


def archive(cache, dest):
    sampler = Path(__file__).with_name("sample_detection_aperture.py")
    if (cache / "sampler.sha256").read_text() != hashlib.sha256(
        sampler.read_bytes()
    ).hexdigest():
        raise ValueError("sampler version")
    frames = read(BASE / "frames.csv")
    saved = {}
    for j, ms in enumerate(TIMES):
        scores = np.empty((4, 120, 1600))
        labels = np.empty((120, 1600), bool)
        iters = []
        for i in range(120):
            r = frames[120 * j + i]
            with np.load(cache / f"{ms}-{i}.npz") as z:
                if (int(r["ms"]), int(r["frame"]), r["sha256"], int(r["occupied"])) != (
                    ms,
                    i,
                    str(z["sha256"]),
                    z["labels"].sum(),
                ):
                    raise ValueError(f"frame identity {ms=} {i=}")
                if (
                    z["scores"].shape != (4, 1600)
                    or z["labels"].shape != (1600,)
                    or z["labels"].dtype != bool
                ):
                    raise ValueError("frame shape")
                scores[:, i] = z["scores"]
                labels[i] = z["labels"]
                iters.append(int(z["iterations"]))
        if not np.isfinite(scores).all():
            raise ValueError("non-finite scores")
        saved[f"iterations_{ms}"] = iters
        for name, s in zip(NEW, scores, strict=True):
            by_class = [s[20:][labels[20:] == k] for k in (False, True)]
            saved[f"{name}_{ms}_moments"] = [a.mean() for a in by_class] + [
                a.var() for a in by_class
            ]
        if ms in EXPOSURES:
            t, err = split_gn(scores[0], labels)
            saved[f"gn81_{ms}_threshold"] = t
            saved[f"gn81_{ms}_errors"] = err
    np.savez_compressed(dest, **saved)


def scales(moments):
    """Difference-of-means calibration. The free slope is not normalized to 2881."""
    if (
        moments.shape != (len(TIMES), 4)
        or not np.isfinite(moments).all()
        or np.any(moments[:, 2:] <= 0)
    ):
        raise ValueError("moments")
    x = np.array(TIMES) / 1000
    d = moments[:, 1] - moments[:, 0]
    slope = (x @ d) / (x @ x)
    if slope <= 0:
        raise ValueError("nonpositive gain")
    u = x - x.mean()
    independent = 0.11 * (u @ (d - d.mean())) / (u @ u)
    return float(2881 / slope), float(independent)


def paired(errors, reference):
    a = np.array(errors)
    b = np.array(reference)
    if a.shape != b.shape or a.shape != (8, 100, 2):
        raise ValueError("expected 8 strata of paired frame counts")
    diff = (a - b).sum(2)
    se = float(np.sqrt(100 * diff.var(axis=1, ddof=1).sum()))
    total = int(diff.sum())
    return dict(
        by_ms=diff.sum(1).tolist(),
        total=total,
        se=se,
        normal95=[total - 1.96 * se, total + 1.96 * se],
    )


def run(archive_path, output):
    table = {(int(r["ms"]), r["column"]): r for r in read(BASE / "source.csv")}
    refs = {
        (r["variant"], r["kind"], int(r["exposure_ms"])): r
        for r in read(BASE / "variance.csv")
        if float(r["fill"]) == 0.55
    }
    frames = read(BASE / "frames.csv")
    if len(frames) != 1440 or len({r["sha256"] for r in frames}) != 1440:
        raise ValueError("incomplete frame set")
    variance = []
    rates = []
    stats = {
        "frames": len(frames),
        "sites_test": 12 * 100 * 1600,
        "variance": {},
        "classification": {},
    }
    with np.load(archive_path) as current, np.load(BASE / "ranks.npz") as prior:
        it = np.stack([current[f"iterations_{ms}"] for ms in TIMES])
        if it.shape != (12, 120) or it.min() < 1 or it.max() > 8:
            raise ValueError("iterations")
        stats["iterations_1_to_8"] = np.bincount(it.ravel(), minlength=9)[1:].tolist()
        for name in NEW + OLD:
            data = current if name in NEW else prior
            moments = np.stack([data[f"{name}_{ms}_moments"] for ms in TIMES])
            scale, rate = scales(moments)
            result = {"scale": scale, "within": {}}
            if name.startswith("gn"):
                result.update(electrons_per_second=rate, rate_delta=rate - 2881)
            for idx, kind in enumerate(("empty", "occupied")):
                hits = 0
                for ms, m in zip(TIMES, moments, strict=True):
                    ref = refs[name, kind, ms]
                    target = float(table[ms, ref["column"]][kind + "_var"])
                    y = float(m[2 + idx] * scale**2)
                    tol = float(ref["tolerance"])
                    hit = int(abs(y - target) <= tol)
                    hits += hit
                    variance.append(
                        dict(
                            figure=ref["figure"],
                            method=name,
                            kind=kind,
                            ms=ms,
                            source=target,
                            simulated=y,
                            delta=y - target,
                            tolerance=tol,
                            within=hit,
                        )
                    )
                result["within"][kind] = hits
            stats["variance"][name] = result
        # Can one positive rescaling of the score meet both variances?
        checks = []
        for ms in TIMES:
            two = [r for r in variance if r["method"] == "gn81" and r["ms"] == ms]
            lower = max(
                math.sqrt((r["source"] - r["tolerance"]) / r["simulated"]) for r in two
            )
            upper = min(
                math.sqrt((r["source"] + r["tolerance"]) / r["simulated"]) for r in two
            )
            checks.append(
                dict(ms=ms, lower=lower, upper=upper, feasible=lower <= upper)
            )
        stats["common_gain_per_exposure"] = checks
        geometry = load_reference()
        errors = {}
        for name in ("gn81", "gn_paper", "sr_npr"):
            data = current if name == "gn81" else prior
            ea = []
            joint = 0
            for ms in EXPOSURES:
                occupied = np.array(
                    [
                        int(f["occupied"])
                        for f in frames
                        if int(f["ms"]) == ms and int(f["frame"]) >= 20
                    ]
                )
                n = np.stack((1600 - occupied, occupied), axis=1)
                counts = data[f"{name}_{ms}_errors"]
                if (
                    n.shape != (100, 2)
                    or counts.shape != n.shape
                    or not np.issubdtype(counts.dtype, np.integer)
                    or (counts < 0).any()
                    or (counts > n).any()
                ):
                    raise ValueError("invalid event counts")
                ea.append(counts)
                row = dict(
                    method=name, ms=ms, threshold=float(data[f"{name}_{ms}_threshold"])
                )
                for k, kind in enumerate(("fp", "fn")):
                    paper_method, col = (
                        ("SR", "erNP") if name == "sr_npr" else ("GNS", "gns")
                    )
                    target = float(table[ms, col][kind])
                    scale = geometry[ms, paper_method, kind.upper()][-1]
                    rate = float(counts[:, k].sum() / n[:, k].sum())
                    row[kind + "_count"] = int(counts[:, k].sum())
                    row[kind + "_n"] = int(n[:, k].sum())
                    row[kind + "_source"] = target
                    row[kind] = rate
                    row[kind + "_delta"] = rate - target
                    row[kind + "_hit"] = int(
                        rate > 0
                        and abs(math.log10(rate / target)) * scale <= HALF_WIDTH_PT
                    )
                row["joint"] = row["fp_hit"] * row["fn_hit"]
                rates.append(row)
                joint += row["joint"]
            errors[name] = ea
            group = [r for r in rates if r["method"] == name]

            def balanced(suffix):
                return math.fsum(r[k + suffix] for r in group for k in ("fp", "fn")) / (
                    2 * len(group)
                )

            source = balanced("_source")
            score = balanced("")
            stats["classification"][name] = dict(
                errors=int(np.sum(ea)),
                joint=joint,
                source_balanced=source,
                balanced=score,
                balanced_delta=score - source,
            )
        for name in ("gn_paper", "sr_npr"):
            stats["gn81_minus_" + name] = paired(errors["gn81"], errors[name])
    output.parent.mkdir(parents=True, exist_ok=True)
    write_csv(output.with_name("comparison.csv"), variance)
    write_csv(output.with_name("rates.csv"), rates)
    output.write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument(
        "--cache", type=Path, help="rebuild frame summaries from the sampler output"
    )
    args = p.parse_args()
    saved = RUN / "moments.npz"
    if args.cache:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        saved = args.output.with_name("moments.npz")
        archive(args.cache, saved)
    run(saved, args.output)
