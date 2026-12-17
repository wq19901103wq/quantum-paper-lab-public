"""Compare archived Boozer long/short window readouts and predictions."""

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LONG = ROOT / "results/boozer-long-20261217"
SHORT = ROOT / "results/boozer-delay-20261217"
TOL = 0.05
TIMES = range(-1000, 1001, 10)
PUMPS = {13: 0.17, 14: 0.83}


def read_refs(path):
    with path.open(newline="") as f:
        return {
            (int(r["figure"]), int(r["tau_ns"])): (float(r["low"]), float(r["high"]))
            for r in csv.DictReader(f)
            if r["low"] and r["high"]
        }


def intersect(intervals):
    low, high = max(x[0] for x in intervals), min(x[1] for x in intervals)
    return (low, high) if low <= high else (None, None)


def max_satisfied(intervals):
    """Maximum number of interval observations containing one shared value."""
    candidates = sorted({v for lo, hi in intervals for v in (lo, hi)})
    return max(sum(lo <= y <= hi for lo, hi in intervals) for y in candidates)


def required_tolerance(intervals):
    return max(
        0.0, (max(lo for lo, _ in intervals) - min(hi for _, hi in intervals)) / 2
    )


def calculate():
    long_ref = read_refs(LONG / "reference.csv")
    short_ref = read_refs(SHORT / "reference.csv")
    long_pred = {
        fig: json.loads((LONG / f"prediction-{fig}.json").read_text())["values"]
        for fig in PUMPS
    }
    short_pred = json.loads((SHORT / "predictions.json").read_text())
    rows, panels = [], []
    for fig, pump in PUMPS.items():
        groups = {}
        for tau in TIMES:
            if (fig, tau) not in long_ref or (fig, tau) not in short_ref:
                raise ValueError(f"missing overlap point {fig}, {tau}")
            li, si = long_ref[fig, tau], short_ref[fig, tau]
            common = intersect(((li[0] - TOL, li[1] + TOL), (si[0] - TOL, si[1] + TOL)))
            lv = long_pred[fig][(tau + 10000) // 10]
            sv = short_pred[str(fig)]["values"][(tau + 1000) // 10]
            if lv != sv:
                raise ValueError(f"archived predictions differ for {fig} at {tau} ns")
            model = lv
            hit_long = li[0] - TOL <= model <= li[1] + TOL
            hit_short = si[0] - TOL <= model <= si[1] + TOL
            joint_hit = hit_long and hit_short
            groups.setdefault(abs(tau), []).extend((li, si))
            rows.append(
                dict(
                    figure=fig,
                    pump=pump,
                    tau_ns=tau,
                    long_low=li[0],
                    long_high=li[1],
                    short_low=si[0],
                    short_high=si[1],
                    common_low=common[0],
                    common_high=common[1],
                    g2_long=lv,
                    g2_short=sv,
                    model_value=model,
                    model_delta=lv - sv,
                    joint_hit=joint_hit,
                )
            )

        symmetric_cap = 0
        symmetry_eps = 0.0
        for signed in groups.values():
            symmetric_cap += max_satisfied([(a - TOL, b + TOL) for a, b in signed])
            symmetry_eps = max(symmetry_eps, required_tolerance(signed))
        joint_rows = [r for r in rows if r["figure"] == fig]
        common_nonempty = sum(r["common_low"] is not None for r in joint_rows)
        common_hits = sum(
            r["common_low"] is not None
            and r["common_low"] <= r["model_value"] <= r["common_high"]
            for r in joint_rows
        )
        model_read_hits = sum(r["joint_hit"] for r in joint_rows)
        max_interval_delta = max(abs(r["model_delta"]) for r in joint_rows)
        panels.append(
            dict(
                figure=fig,
                pump=pump,
                signed_points=len(joint_rows),
                common_intersections=common_nonempty,
                model_hits_in_common_intersection=common_hits,
                model_hits_both_windows=model_read_hits,
                arbitrary_even_original_point_cap=symmetric_cap,
                minimum_tolerance_for_all_even_points=symmetry_eps,
                max_long_short_prediction_delta=max_interval_delta,
                model_zero_long=long_pred[fig][1000],
                model_zero_short=short_pred[str(fig)]["values"][100],
            )
        )
    return dict(
        source="archived figure digitizations and archived two-mode g2 predictions",
        tolerance=TOL,
        time_step_ns=10,
        overlap_ns=[-1000, 1000],
        paper_reproduced=False,
        panels=panels,
    ), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result, rows = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
