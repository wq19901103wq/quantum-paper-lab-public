"""Winklmann Figs. 5-11. Compare two loading probabilities with the plotting tables."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import fisher_joint
import numpy as np
from detection_counts import EXPOSURES, METHODS, load_reference, point_stats
from detection_fig11 import HALF_WIDTH_PT, VARIANT_GROUP
from detection_protocol import choose_threshold
from detection_threshold import RANKS, compare, crossing, pack, records
from read_detection_half import COLUMNS, PLOTTED, TIMES

HERE = Path(__file__).resolve().parents[1] / "results/detection-half-20261216"
VARIANTS = ("roi", "wiener10", "rl2", "rl3", "rl4", "sr_npr", "gn_paper")


def archive(cache, dest):
    """Keep labels by score rank, adjacent threshold values, ties and frame counts."""
    manifest = json.loads((cache / "config.json").read_text())
    sampler = Path(__file__).with_name("sample_detection_half.py")
    if (
        manifest["fill"] != 0.5
        or tuple(manifest["methods"]) != VARIANTS
        or manifest["script"] != hashlib.sha256(sampler.read_bytes()).hexdigest()
    ):
        raise ValueError("inconsistent sampler")
    ranks, frames = {}, []
    for j, ms in enumerate(TIMES):
        scores = np.empty((120, 7, 1600))
        labels = np.empty((120, 1600), bool)
        for i in range(120):
            with np.load(cache / f"{ms}-{i}.npz", allow_pickle=False) as z:
                seed = 20261102 + 100000 * j + i
                if (
                    int(z["seed"]) != seed
                    or z["labels"].dtype != bool
                    or z["labels"].shape != (1600,)
                    or z["scores"].shape != (7, 1600)
                ):
                    raise ValueError((ms, i))
                scores[i], labels[i] = z["scores"], z["labels"]
                frames.append(
                    (
                        ms,
                        i,
                        seed,
                        str(z["sha256"]),
                        int(labels[i].sum()),
                        int(z["iterations"]),
                    )
                )
        for col, v in enumerate(VARIANTS):
            key = f"{v}_{ms}"
            s = scores[:, col]
            test = [s[20:][labels[20:] == label] for label in (False, True)]
            ranks[key + "_moments"] = np.array(
                [a.mean() for a in test] + [a.var() for a in test]
            )
            if ms not in EXPOSURES:
                continue
            t = choose_threshold(s[:20], labels[:20])
            y, ties, cuts = pack(s, labels, t)
            predicted = s[20:] > t
            ranks[key], ranks[key + "_ties"], ranks[key + "_cuts"] = y, ties, cuts
            ranks[key + "_threshold"] = t
            ranks[key + "_errors"] = np.column_stack(
                ((predicted & ~labels[20:]).sum(1), (~predicted & labels[20:]).sum(1))
            )
    np.savez_compressed(dest / "ranks.npz", **ranks)
    with (dest / "frames.csv").open("w", newline="") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(["ms", "frame", "seed", "sha256", "occupied", "gn_iterations"])
        w.writerows(frames)


def denominators(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    totals = {ms: [] for ms in TIMES}
    seen = set()
    for (j, ms, i), r in zip(
        ((j, ms, i) for j, ms in enumerate(TIMES) for i in range(120)),
        rows,
        strict=True,
    ):
        if (int(r["ms"]), int(r["frame"]), int(r["seed"])) != (
            ms,
            i,
            20261102 + 100000 * j + i,
        ):
            raise ValueError("frame ordering")
        h = r["sha256"]
        if (
            h in seen
            or len(bytes.fromhex(h)) != 32
            or not 1 <= int(r["gn_iterations"]) <= 8
        ):
            raise ValueError("invalid frame")
        seen.add(h)
        n = int(r["occupied"])
        if not 0 <= n <= 1600:
            raise ValueError("occupancy")
        if i >= 20:
            totals[ms].append(n)
    return {ms: np.column_stack((1600 - np.array(ns), ns)) for ms, ns in totals.items()}


def frame_counts(z, key, n):
    counts = z[key + "_errors"]
    if (
        counts.shape != n.shape
        or not np.issubdtype(counts.dtype, np.integer)
        or (counts < 0).any()
        or (counts > n).any()
    ):
        raise ValueError(key)
    fp, fn = counts.sum(axis=0)
    return dict(
        threshold=float(z[key + "_threshold"]),
        empty_sites=int(n[:, 0].sum()),
        occupied_sites=int(n[:, 1].sum()),
        fp=int(fp),
        fn=int(fn),
    )


def paired(z):
    # Equal exposure weights, with paired frames within each exposure.
    diffs = []
    for ms in EXPOSURES:
        a, b = (z[f"{v}_{ms}_errors"].sum(1) for v in ("gn_paper", "sr_npr"))
        diffs.append(a - b)
    d = np.stack(diffs)
    se = float(np.sqrt(100 * d.var(axis=1, ddof=1).sum()))
    return dict(
        gn_minus_sr_errors=int(d.sum()),
        by_ms=d.sum(axis=1).tolist(),
        se=se,
        normal95=[float(d.sum() - 1.96 * se), float(d.sum() + 1.96 * se)],
    )


def summarize(z, data, refs):
    paper = {
        (method, ms, kind): (p, h)
        for (ms, method, kind), (p, lo, hi, h) in refs.items()
    }
    geometry = {}
    rows = []
    for v in VARIANTS:
        for ms in EXPOSURES:
            info = data[v, ms]
            r = compare(z, paper, info, v, ms)
            for k, kind in enumerate(("fp", "fn")):
                n = info[("empty_sites", "occupied_sites")[k]]
                key = (ms, VARIANT_GROUP[v], kind.upper())
                possible = point_stats(refs[key], n)[0]
                if key in geometry and geometry[key] != possible:
                    raise ValueError("inconsistent denominators")
                geometry[key] = possible
                r[kind + "_count"] = info[kind]
                r[kind + "_integer_choices"] = possible
            if not np.isfinite(r["old_max_pt"]):
                r["old_max_pt"] = ""
            rows.append(
                {key.replace("old_", "empirical_"): value for key, value in r.items()}
            )
    if len(geometry) != len(METHODS) * 16:
        raise ValueError("missing figure data")
    out = dict(
        feasible_points=sum(x > 0 for x in geometry.values()),
        impossible=["/".join(map(str, k)) for k, x in geometry.items() if not x],
        occupied_by_ms=[
            int(data[VARIANTS[0], ms]["occupied_sites"]) for ms in EXPOSURES
        ],
        variants={},
    )
    for rule in ("empirical", "gaussian", "bound"):
        out[rule] = {
            k: int(sum(r[rule + "_" + k] for r in rows))
            for k in ("fp_hit", "fn_hit", "joint")
        }
    for v in VARIANTS:
        group = [r for r in rows if r["variant"] == v]
        errors = sum(int(r["fp_count"]) + int(r["fn_count"]) for r in group)
        out["variants"][v] = dict(
            fp_hits=sum(r["empirical_fp_hit"] for r in group),
            fn_hits=sum(r["empirical_fn_hit"] for r in group),
            joint=sum(r["empirical_joint"] for r in group),
            any_threshold=sum(r["bound_joint"] for r in group),
            errors=errors,
            error_rate=errors / 1280000,
        )
    return out, rows


SOURCE_SHA = "945e9286f2e4ec55699a6a122bf1446af409be6d91f645aeaf959aaa418e8b52"
SOURCE_COLUMN = dict(
    zip(VARIANTS, ("roi5", "wiener10", "rl2", "rl3", "rl4", "erNP", "gns"), strict=True)
)


def read_table(path=HERE / "source.csv"):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA:
        raise ValueError("wrong v1 rate table")
    return {
        (int(r["ms"]), r["column"]): r
        for r in csv.DictReader(data.decode().splitlines())
    }


def possible_count(rate, n):
    """At least one integer count in the closed half-last-place interval."""
    if rate == "0":
        return np.ones_like(n, dtype=bool)  # zero errors fit every positive denominator
    integer, digits = rate.split(".")
    a = int(integer + digits)
    scale = 2 * 10 ** len(digits)
    return ((2 * a - 1) * n + scale - 1) // scale <= ((2 * a + 1) * n) // scale


def candidates(table, ms, occupied, columns):
    for col in columns:
        row = table[ms, col]
        occupied = occupied[
            possible_count(row["fp"], 160000 - occupied)
            & possible_count(row["fn"], occupied)
        ]
    return occupied


def check_totals(table, half, prior):
    rows = []
    for ms, a, b in zip(EXPOSURES, half, prior, strict=True):
        pool = candidates(
            table,
            ms,
            np.arange(1, 160000, dtype=np.int64),
            [c for c in COLUMNS if c not in PLOTTED],
        )
        joint = candidates(table, ms, pool, PLOTTED)
        groups = np.split(joint, np.flatnonzero(np.diff(joint) > 1) + 1)
        rows.append(
            dict(
                ms=ms,
                unplotted_candidates=len(pool),
                joint_candidates=len(joint),
                interval_count=len(groups) if len(joint) else 0,
                occupied_ranges=[[int(g[0]), int(g[-1])] for g in groups if len(g)]
                if len(groups) <= 10
                else None,
                exactly_half=80000 in joint,
                exactly_55pct=88000 in joint,
                simulated_50=a in joint,
                simulated_55=b in joint,
            )
        )
    return rows


def source_summary(rows, table, refs):
    deviations = []
    for r in rows:
        ms = r["exposure_ms"]
        col = SOURCE_COLUMN[r["variant"]]
        r["column"] = col
        r["plotted"] = int(col in PLOTTED)
        source = table[ms, col]
        r["photoelectrons"] = source["photons"]
        for k in ("fp", "fn"):
            r["source_" + k] = source[k]
            target = float(source[k])
            scale = refs[ms, r["method"], k.upper()][-1]
            if r["plotted"]:
                deviations.append(abs(math.log10(r["paper_" + k] / target)) * scale)
            for rule in ("empirical", "gaussian"):
                value = r[rule + "_" + k]
                r[rule + "_" + k + "_minus_source"] = value - target
                r[rule + "_" + k + "_source_hit"] = int(
                    value > 0
                    and abs(math.log10(value / target)) * scale <= HALF_WIDTH_PT
                )
    selected = [r for r in rows if r["plotted"]]
    assert len(selected) == 40
    result = dict(
        pdf_points=len(deviations),
        pdf_within_width=sum(d <= HALF_WIDTH_PT for d in deviations),
        max_pdf_error_pt=max(deviations),
        pairs=len(selected),
    )
    for rule in ("empirical", "gaussian"):
        scores = [
            (r[rule + "_fp_source_hit"], r[rule + "_fn_source_hit"]) for r in selected
        ]
        result[rule] = dict(
            fp=sum(x for x, y in scores),
            fn=sum(y for x, y in scores),
            joint=sum(x * y for x, y in scores),
        )
    result["bound_pdf_pairs"] = sum(int(r["bound_joint"]) for r in selected)
    return result


def variance_comparison(z, table):
    """Figs. 6-10. Apply the same per-method conversion to all 12 exposure bins."""
    mapping = dict(
        SOURCE_COLUMN,
        gn81="gns",
        gn_camera="gns",
        roi2="roi2",
        unsupervised="wiener",
        wiener3="wiener3",
        wiener35="wiener35",
        sr_phase="er",
    )
    rows = []

    def add(fill, v, k, ms, value, ref):
        col = mapping[v]
        target = float(table[ms, col][k + "_var"])
        tolerance = float(ref["tolerance"])
        diff = value - target
        rows.append(
            dict(
                fill=fill,
                figure=ref["figure"],
                variant=v,
                column=col,
                kind=k,
                exposure_ms=ms,
                pdf=ref.get("paper_var", ref.get("paper")),
                source=target,
                simulated=value,
                delta=diff,
                tolerance=tolerance,
                within=int(abs(diff) <= tolerance),
            )
        )

    for name in ("variance", "replay"):
        with (HERE.parent / f"detection-{name}-20261215/comparison.csv").open() as f:
            for r in csv.DictReader(f):
                v = r.get("variant", r["method"])
                if name == "replay" and v in VARIANTS:
                    continue  # repeated baseline
                add(
                    0.55,
                    v,
                    r["kind"],
                    int(float(r["exposure_ms"])),
                    float(r.get("main_var", r.get("local"))),
                    r,
                )
    refs = {(r["variant"], r["kind"], r["exposure_ms"]): r for r in rows}
    if len(rows) != len(refs) or len(refs) != 14 * 24:
        raise ValueError("incomplete baseline")
    seconds = np.array(TIMES) / 1000
    gains = {}
    for v in VARIANTS:
        moments = np.array([z[f"{v}_{ms}_moments"] for ms in TIMES])
        if (
            moments.shape != (12, 4)
            or not np.isfinite(moments).all()
            or (moments[:, 2:] <= 0).any()
        ):
            raise ValueError(v)
        slope = seconds @ (moments[:, 1] - moments[:, 0]) / (seconds @ seconds)
        if slope <= 0:
            raise ValueError("nonpositive calibration")
        gains[v] = float(2881 / slope)
        for ms, record in zip(TIMES, moments, strict=True):
            for k, raw in zip(("empty", "occupied"), record[2:], strict=True):
                ref = refs[v, k, ms]
                add(
                    0.5,
                    v,
                    k,
                    ms,
                    float(raw * gains[v] ** 2),
                    dict(ref, paper=ref["pdf"]),
                )
    counts = {}
    for r in rows:
        group = str(r["fill"]) + "/" + r["variant"] + "/" + r["kind"]
        counts[group] = counts.get(group, 0) + r["within"]
    return dict(
        gain_50=gains,
        gn_through_origin_pe_s_50=0.11 * 2881 / gains["gn_paper"],
        hits_by_curve=counts,
        complete_curves=[k for k, n in counts.items() if n == 12],
        max_pdf_fraction_of_tolerance=max(
            abs(float(x["pdf"]) - x["source"]) / x["tolerance"] for x in rows
        ),
    ), rows


def conditional_rates(k, v0, v1):
    t = crossing(0.0, math.sqrt(v0), k, math.sqrt(v1))
    optimum = fisher_joint.optimal_single_threshold(k, v0, v1)
    if abs(t - optimum["threshold"]) > 1e-9:
        raise ArithmeticError("threshold mismatch")
    return t, dict(
        fp=fisher_joint.tail_probability(t, v0),
        fn=fisher_joint.tail_probability(k - t, v1),
    )


def theoretical_curves():
    source = HERE / "bounds.csv"
    if (
        hashlib.sha256(source.read_bytes()).hexdigest()
        != "19f50dd6bac81f85a1e745a0a9b76e42d05f43950a486b5641ae151f825cc7df"
    ):
        raise ValueError("wrong v1 variance bounds")
    grid = {
        (r["neighborhood"], r["occupied"], r["dose_e"]): r["crb_variance_e2"]
        for r in json.loads(fisher_joint.DEFAULT_METRICS.read_text())["records"]
    }
    rows = []
    scale = fisher_joint.DECADE_PT
    with source.open() as f:
        for rec in csv.DictReader(f):
            if not rec["fp"]:
                continue
            ms, g, k = int(rec["ms"]), rec["group"], float(rec["photons"])
            v0, v1 = float(rec["empty_var"]), float(rec["occupied_var"])
            lo = math.floor(k)
            local = [
                grid[g, j, lo] + (k - lo) * (grid[g, j, lo + 1] - grid[g, j, lo])
                for j in (0, 1)
            ]
            t, rates = conditional_rates(k, v0, v1)
            tc, camera = conditional_rates(k, *local)
            for kind, p in rates.items():
                index = TIMES.index(ms)
                depths = fisher_joint.DEPTH_PT[g][kind]
                pdf = (
                    10 ** (-1 - (depths[index] - 28.25) / scale)
                    if index < len(depths)
                    else None
                )
                y = float(rec[kind])
                dy = scale * math.log10(p / y)
                dc = scale * math.log10(camera[kind] / y)
                rows.append(
                    dict(
                        ms=ms,
                        group=g,
                        kind=kind,
                        photons=k,
                        v0=v0,
                        v1=v1,
                        threshold=t,
                        source=y,
                        calculated=p,
                        delta=p - y,
                        offset_pt=dy,
                        source_hit=int(abs(dy) <= HALF_WIDTH_PT),
                        pdf=pdf,
                        pdf_hit=int(abs(scale * math.log10(p / pdf)) <= HALF_WIDTH_PT)
                        if pdf
                        else None,
                        camera_v0=local[0],
                        camera_v1=local[1],
                        camera_threshold=tc,
                        camera=camera[kind],
                        camera_delta=camera[kind] - y,
                        camera_hit=int(abs(dc) <= HALF_WIDTH_PT),
                    )
                )
    inside = [r for r in rows if r["ms"] in EXPOSURES]
    outside = [r for r in rows if r["ms"] == 50]
    summary = dict(
        source_points=len(inside),
        hits=sum(r["source_hit"] for r in inside),
        visible_points=sum(r["pdf"] is not None for r in inside),
        visible_hits=sum(r["pdf_hit"] or 0 for r in inside),
        max_abs_pt=max(abs(r["offset_pt"]) for r in inside),
        camera_hits=sum(r["camera_hit"] for r in inside),
        extra_50ms_hits=sum(r["source_hit"] for r in outside),
    )
    return summary, rows


def run(inputs):
    table = read_table()
    refs = load_reference()
    frames = denominators(inputs / "frames.csv")
    with np.load(inputs / "ranks.npz", allow_pickle=False) as z:
        data = {
            (v, ms): frame_counts(z, f"{v}_{ms}", frames[ms])
            for ms in EXPOSURES
            for v in VARIANTS
        }
        half, rows = summarize(z, data, refs)
        half["paired"] = paired(z)
        variance, vrows = variance_comparison(z, table)
    with np.load(RANKS, allow_pickle=False) as z:
        prior, base = summarize(z, records(), refs)
    half["source_comparison"] = source_summary(rows, table, refs)
    prior["source_comparison"] = source_summary(base, table, refs)
    fig5, theory = theoretical_curves()
    result = dict(
        figure5=fig5,
        source_sha256=SOURCE_SHA,
        denominator_check=check_totals(
            table, half["occupied_by_ms"], prior["occupied_by_ms"]
        ),
        paper_reproduced=False,
        rate_figure=11,
        variance_figures=[6, 7, 8, 9, 10],
        variance=variance,
        variance_exposures_ms=list(TIMES),
        exposures_ms=list(EXPOSURES),
        half_width_pt=HALF_WIDTH_PT,
        frames=1440,
        reserved_frames=240,
        calibration_frames_used=160,
        variance_sites_per_variant=1920000,
        test_sites_per_variant=1280000,
        fill_50=half,
        fill_55=prior,
    )
    return (
        result,
        vrows,
        theory,
        [
            dict(fill=fill, **r)
            for fill, items in ((0.5, rows), (0.55, base))
            for r in items
        ],
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    p.add_argument(
        "--cache", type=Path, help="rebuild the archive from freshly sampled scores"
    )
    args = p.parse_args()
    dest = args.output.parent
    dest.mkdir(parents=True, exist_ok=True)
    if args.cache:
        archive(args.cache, dest)
    result, vrows, theory, rows = run(dest if args.cache else HERE)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    for name, items in [("comparison", rows), ("variance", vrows), ("theory", theory)]:
        with (dest / (name + ".csv")).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=items[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(items)


if __name__ == "__main__":
    main()
