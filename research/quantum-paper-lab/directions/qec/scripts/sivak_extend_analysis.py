"""Analyze the extended (2000-epoch) Fig. 5c pilot trainings.

For each (d, P) job, fit the learning-speed slope (100 gamma) on the archived
500-epoch prefix and on the full 2000-epoch trajectory, in the reciprocal
(x=1/q-1) and Eq. (8) (x=1-q) coordinates, and compare with the paper red
lines. An epoch-cutoff sweep of the pooled reciprocal-axis slope tests the
undertraining hypothesis behind the 500-epoch gamma gap. Reuses
sivak_static_analysis.speed_points so differencing and window conventions
match the earlier speed analyses (valid = >= 25 failures; reciprocal window
0 < x < 1; Eq. (8) window 0 < x <= 0.5).
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sivak_scaling import DATA, PARAMETERS, fit, read, write_csv
from sivak_static_analysis import MIN_COUNT, speed_points

DIST = (3, 5, 7)
WINDOWS = (("e500", 500), ("full", None))
CUTOFFS = (100, 200, 300, 400, 500, 750, 1000, 1250, 1500, 2000)


def points_for(ev, d, optimum, reciprocal):
    ok = ev.failures >= MIN_COUNT
    return speed_points(ev, d, optimum, reciprocal, ok)


def load(folder, p, d, sources=None):
    if sources is not None and (p, d) in sources:
        path = sources[p, d]
    else:
        path = folder/("pilot" if p == 30 else "")/f"P{p}_d{d}"
    ev = read(path, "evaluation")
    if (path/"reference.csv").exists():
        optimum = float(np.atleast_1d(read(path, "reference").ler)[0])
    else:
        optimum = float(ev[ev.epoch == -1].ler[0])  # P=30 floor row
    return ev[ev.epoch >= 0], optimum


def pooled(rows, key, value):
    return next(r[value] for r in rows if all(r[k] == v for k, v in key.items()))


def analyze(folder, sources=None):
    folder = Path(folder)
    refs = read(DATA, "slopes")
    red = {p: float(refs.red[(refs.P == p) & (refs.d == "all")].item()) for p in PARAMETERS}
    rows, checks, cutoff_rows = [], {}, []

    for p in PARAMETERS:
        evs = {d: load(folder, p, d, sources) for d in DIST}
        for reciprocal in (True, False):
            axis = "reciprocal" if reciprocal else "eq8"
            for wname, wmax in WINDOWS:
                merged_x, merged_y = [], []
                for d in DIST:
                    ev, optimum = evs[d]
                    sub = ev[ev.epoch <= wmax] if wmax is not None else ev
                    pts = points_for(sub, d, optimum, reciprocal)
                    xs = np.array([q[1] for q in pts])
                    ys = np.array([q[2] for q in pts])
                    if len(xs) >= 5:
                        f = fit(xs, ys, red[p])
                        rows.append(dict(P=p, axis=axis, window=wname, d=d, n=len(xs),
                                         slope=f["slope"], red=f["red"],
                                         relative=f["relative"]))
                        merged_x.append(xs)
                        merged_y.append(ys)
                    else:
                        rows.append(dict(P=p, axis=axis, window=wname, d=d, n=len(xs),
                                         slope=None, red=red[p], relative=None))
                    if wname == "full" and reciprocal:
                        checks[f"p{p}_d{d}_n"] = len(xs)
                if merged_x:
                    xs = np.concatenate(merged_x)
                    ys = np.concatenate(merged_y)
                    f = fit(xs, ys, red[p])
                    rows.append(dict(P=p, axis=axis, window=wname, d="all", n=len(xs),
                                     slope=f["slope"], red=f["red"], relative=f["relative"]))
        # epoch-cutoff sweep on the reciprocal axis (the paper Fig. 5c coordinate)
        for t_cut in CUTOFFS:
            xs_all, ys_all = [], []
            for d in DIST:
                ev, optimum = evs[d]
                pts = points_for(ev[ev.epoch <= t_cut], d, optimum, True)
                xs_all.append(np.array([q[1] for q in pts]))
                ys_all.append(np.array([q[2] for q in pts]))
            have = [x for x in xs_all if len(x)]
            if not have:
                continue
            xs = np.concatenate(have)
            ys = np.concatenate([y for y in ys_all if len(y)])
            if len(xs) >= 5:
                f = fit(xs, ys, red[p])
                cutoff_rows.append(dict(P=p, epoch_cutoff=t_cut, n=len(xs),
                                        slope=f["slope"], red=f["red"],
                                        relative=f["relative"]))

    full_rec = {(r["P"]): r["slope"] for r in rows
                if r["window"] == "full" and r["axis"] == "reciprocal" and r["d"] == "all"}
    checks["ordering_full_reciprocal"] = bool(full_rec[1] > full_rec[10] > full_rec[30])
    checks["p30_within_10pct"] = bool(abs(full_rec[30]/red[30] - 1) <= 0.10)
    p1 = [r["slope"] for r in cutoff_rows if r["P"] == 1]
    checks["gap_closed_p1"] = bool(p1[-1] >= 0.9 * red[1])
    checks["gamma_decreases_with_training_p1"] = bool(p1[-1] < p1[4])

    # Late-regression audit: mean reciprocal x of the <=500 prefix vs the
    # extension points, and x at epochs 500 and 2000 per (d, P). Some
    # trajectories move AWAY from the optimum late in training, so the pooled
    # slope decrease cannot be uniformly explained as a near-optimum plateau.
    regression = []
    for p in PARAMETERS:
        for d in DIST:
            ev, optimum = load(folder, p, d, sources)
            pts = points_for(ev, d, optimum, True)
            by_epoch = {t: x for t, x, _y in pts}
            prefix = [x for t, x, _y in pts if t <= 500]
            ext = [x for t, x, _y in pts if t > 500]
            epochs_present = sorted(by_epoch)
            regression.append(dict(P=p, d=d,
                                   x500=by_epoch.get(500),
                                   x_last=by_epoch[epochs_present[-1]] if epochs_present else None,
                                   last_epoch=epochs_present[-1] if epochs_present else None,
                                   mean_x_prefix=float(np.mean(prefix)) if prefix else None,
                                   mean_x_extension=float(np.mean(ext)) if ext else None))
    metrics = dict(
        paper_reproduced=False,
        checks=checks,
        slopes=rows,
        cutoff_sweep=cutoff_rows,
        late_regression=regression,
        note=("Extension analysis: 500-epoch prefix vs full 2000-epoch pilot trajectories "
              "plus an epoch-cutoff sweep of the pooled reciprocal-axis slope. "
              "gap_closed_p1 asks whether the P=1 slope at the longest cutoff reaches 90% "
              "of the paper red line (about 70% at 500 epochs under the speed-order "
              "window); gamma_decreases_with_training_p1 is the undertraining test."),
    )
    return metrics


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    metrics = analyze(args.folder)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    write_csv(args.output.with_name("comparison.csv"), metrics["slopes"])
    write_csv(args.output.with_name("cutoffs.csv"), metrics["cutoff_sweep"])
    write_csv(args.output.with_name("regression.csv"), metrics["late_regression"])
    print(json.dumps(metrics["checks"], indent=1))


if __name__ == "__main__":
    main()
