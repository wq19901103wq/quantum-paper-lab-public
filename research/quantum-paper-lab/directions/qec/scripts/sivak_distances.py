"""Cross-distance trends of fixed Sivak v4 figure 5c data (standard library only)."""

import argparse, csv, hashlib, json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import sivak_cutoff as cutoff
import sivak_transfer as transfer

ROOT = HERE.parent
FIG = ROOT / "results/rl-qec-scaling-20261213/fig5c.csv"
CUT = ROOT / "results/sivak-cutoff-20261216/metrics.json"
SPEED = ROOT / "results/rl-qec-speed-20261214"
MAIN, EXT = SPEED / "centres.csv", SPEED / "extended/centres.csv"
PS, DS, TOLS, TRAJS = (
    (1, 10, 30),
    (3, 5, 7, 9, 11, 13, 15),
    (0.1, 0.01),
    ("r0", "r1", "r2"),
)


def ranks(v):
    o = sorted(range(len(v)), key=lambda i: v[i])
    out = [0.0] * len(v)
    i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[o[j + 1]] == v[o[i]]:
            j += 1
        for k in range(i, j + 1):
            out[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return out


def corr(a, b):
    ma, mb = math.fsum(a) / len(a), math.fsum(b) / len(b)
    da, db = math.fsum((x - ma) ** 2 for x in a), math.fsum((y - mb) ** 2 for y in b)
    return (
        None
        if not da or not db
        else math.fsum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(da * db)
    )


def trend(v, ds=DS):
    md, mv = math.fsum(ds) / len(ds), math.fsum(v) / len(v)
    lin = math.fsum((d - md) * (x - mv) for d, x in zip(ds, v)) / math.fsum(
        (d - md) ** 2 for d in ds
    )
    return lin, corr(ranks(ds), ranks(v))


def sgn(x):
    return 0 if x is None or x == 0 else (1 if x > 0 else -1)


def cts(v):
    c = [0, 0, 0, 0]
    for x in v:
        c[3 if x is None else 0 if x > 0 else 1 if x < 0 else 2] += 1
    return c


def change(a, b):
    return b / a - 1 if a and b is not None else None


def pick(v, base):
    return min(v) if base > 0 else max(v) if base < 0 else min(v, key=abs)


def summarize(recs, bl, br, detail=True):
    L, R, C13, C3 = [], [], [], []
    loo = {d: [[], []] for d in DS}
    for rec in recs:
        v = rec["slopes"]
        a, b = trend(v)
        L.append(a)
        R.append(b)
        C13.append(change(v[5], v[6]))
        C3.append(change(v[0], v[6]))
        for i, d in enumerate(DS):
            keep = [j for j in range(7) if j != i]
            x, y = trend([v[j] for j in keep], [DS[j] for j in keep])
            loo[d][0].append((x, rec["id"]))
            loo[d][1].append((y, rec["id"]))
    rev = lambda vs, base: sum(1 for x in vs if x is not None and base and x * base < 0)

    def worst(k, base):
        it = [(x, d, sid) for d in DS for x, sid in loo[d][k] if x is not None]
        if not it:
            return None
        val = pick([x[0] for x in it], base)
        d, sid = next((dd, ss) for x, dd, ss in it if x == val)
        return dict(
            deleted_d=d, value=val, state=sid, reversed=bool(base and val * base < 0)
        )

    cl, cr = cts(L), cts(R)
    out = dict(
        linear_range=cutoff.span(L),
        rank_range=cutoff.span(R),
        d15_d13_range=cutoff.span(C13),
        d15_d3_range=cutoff.span(C3),
        sign_counts={"linear": cl, "rank": cr},
        stable={
            "linear": bool(L) and (cl[0] == len(L) or cl[1] == len(L)),
            "rank": bool(R) and (cr[0] == len(R) or cr[1] == len(R)),
        },
        worst={"linear": worst(0, bl), "rank": worst(1, br)},
    )
    if detail:
        out["loo_worst"] = {}
        for d in DS:
            v0 = [x for x, _ in loo[d][0] if x is not None]
            v1 = [x for x, _ in loo[d][1] if x is not None]
            out["loo_worst"][str(d)] = [
                pick(v0, bl) if v0 else None,
                pick(v1, br) if v1 else None,
                rev(v0, bl),
                rev(v1, br),
            ]
    return out


def full_summary(rows):
    red = {p: next(r["red_slope"] for r in rows if r["P"] == p) for p in PS}
    out = {}
    for p in PS:
        beam = [r for r in rows if r["P"] == p]
        overall = cutoff.fit(beam)
        sl = [cutoff.fit([r for r in beam if r["d"] == d]) for d in DS]
        lin, rho = trend(sl)
        out[str(p)] = dict(
            overall=overall,
            relative=overall / red[p] - 1,
            slopes={str(d): s for d, s in zip(DS, sl)},
            linear=lin,
            rank=rho,
            d15_d13=change(sl[5], sl[6]),
            d15_d3=change(sl[0], sl[6]),
        )
    return out, red


def paper_thresholds(rows, intervals, full, red):
    grid = list(cutoff.states(rows))
    out = {}
    for tol in TOLS:
        bounds = intervals[str(tol)]
        cells, seen = [], set()
        for lo, hi in grid:
            if hi is None or not any(a <= lo and hi <= b for a, b in bounds):
                continue
            key = tuple(i for i, r in enumerate(rows) if r["x"] <= lo)
            if key not in seen:
                seen.add(key)
                cells.append((lo, [rows[i] for i in key]))
        recs, overalls = {p: [] for p in PS}, {p: [] for p in PS}
        excluded = 0
        for lo, sel in cells:
            nums = {
                p: [sum(r["P"] == p and r["d"] == d for r in sel) for d in DS]
                for p in PS
            }
            sl = {
                p: [
                    cutoff.fit([r for r in sel if r["P"] == p and r["d"] == d])
                    for d in DS
                ]
                for p in PS
            }
            ov = {p: cutoff.fit([r for r in sel if r["P"] == p]) for p in PS}
            if (
                any(n < 5 for p in PS for n in nums[p])
                or any(x is None for p in PS for x in sl[p])
                or any(x is None for x in ov.values())
            ):
                excluded += 1
                continue
            for p in PS:
                recs[p].append(dict(id=lo, slopes=sl[p]))
                overalls[p].append(ov[p])
        block = dict(
            intervals=bounds,
            grid_states=len(cells),
            valid_states=len(recs[PS[0]]),
            excluded_states=excluded,
            P={},
        )
        for p in PS:
            f = full[str(p)]
            s = summarize(recs[p], sgn(f["linear"]), sgn(f["rank"]))
            s["overall_range"] = cutoff.span(overalls[p])
            s["overall_relative_range"] = cutoff.span(
                [x / red[p] - 1 for x in overalls[p]]
            )
            block["P"][str(p)] = s
        out[str(tol)] = block
    return out


def load_intervals():
    data = json.loads(CUT.read_text(encoding="utf-8"))
    return {str(tol): transfer.intervals(data, tol) for tol in TOLS}


def local_slopes(data, times):
    sl = {
        s: [transfer.slope(data, "reciprocal", s, d, times) for d in DS]
        for s in transfer.SOURCES
    }
    if any(x is None for vs in sl.values() for x in vs):
        raise ValueError("undefined local slope")
    return sl, [math.fsum(sl[s][i] for s in TRAJS) / 3 for i in range(7)]


def metrics(v):
    lin, rho = trend(v)
    return dict(
        linear=lin, rank=rho, d15_d13=change(v[5], v[6]), d15_d3=change(v[0], v[6])
    )


def local_main(data, intervals):
    xs = [x for (ax, s, d, t), (x, y, ok) in data.items() if ax == "reciprocal" and ok]
    bt = transfer.common(data, DS, None)
    bs = local_slopes(data, bt) if len(bt) >= 5 else None
    out = {}
    for tol in TOLS:
        bounds = intervals[str(tol)]
        cand = sorted(
            {tuple(transfer.common(data, DS, c)) for c in transfer.probes(bounds, xs)}
        )
        valid = [ts for ts in cand if len(ts) >= 5]
        recs = {e: [] for e in ("paper", "local_mean")}
        states = []
        traj = {s: [] for s in TRAJS}
        for ts in valid:
            sl, mean = local_slopes(data, ts)
            ents = dict(paper=sl["paper"], local_mean=mean)
            for e, v in ents.items():
                recs[e].append(dict(id=list(ts), slopes=v))
            for s in TRAJS:
                traj[s].append(metrics(sl[s]))
            states.append(
                dict(
                    epochs=list(ts),
                    n=len(ts),
                    paper=metrics(sl["paper"]),
                    local_mean=metrics(mean),
                )
            )
        block = dict(
            intervals=bounds,
            candidate_states=len(cand),
            valid_states=len(valid),
            states=states,
            trajectory_ranges={
                k: cutoff.span([m[k] for s in TRAJS for m in traj[s]])
                for k in ("linear", "rank", "d15_d13", "d15_d3")
            },
        )
        for e in ("paper", "local_mean"):
            if bs is not None:
                bl, br = trend(bs[0]["paper"] if e == "paper" else bs[1])
            elif recs[e]:
                bl, br = trend(recs[e][0]["slopes"])
            else:
                bl = br = None
            block[e] = summarize(recs[e], sgn(bl), sgn(br), False)
        out[str(tol)] = block
    return out


def ext_entity(v):
    return dict(slopes={str(d): x for d, x in zip(DS, v)}, **metrics(v))


def local_extended(data):
    times = list(range(220, 331, 10))
    sl, mean = local_slopes(data, times)
    return dict(
        epochs=times,
        n=len(times),
        paper=ext_entity(sl["paper"]),
        local_mean=ext_entity(mean),
        trajectories={s: metrics(sl[s]) for s in TRAJS},
    )


def compact(obj, nd=7):
    if isinstance(obj, float):
        return round(obj, nd)
    if isinstance(obj, dict):
        return {k: compact(v, nd) for k, v in obj.items()}
    if isinstance(obj, list):
        return [compact(v, nd) for v in obj]
    return obj


def analyze():
    paths = [FIG, CUT, MAIN, EXT]
    rows = cutoff.read(FIG)
    intervals = load_intervals()
    full, red = full_summary(rows)
    result = dict(
        kind="fixed_simulation_figure_recalculation",
        status_scope="execution",
        paper_reproduced=False,
        training_runs=0,
        new_eval_shots=0,
        method=dict(
            slope="equal-weight through-origin sum(xy)/sum(x^2); negatives retained",
            trend="OLS slope on d per unit d; Spearman rho, average ranks for ties",
            changes="s15/s13-1 and s15/s3-1",
            cutoff="CUTOFF (a,b]: a<c<=b, strict x<c",
            sign_order="sign_counts: positive,negative,zero,undefined",
            loo="loo_worst per deleted d: [linear,rank,linear_reversals,rank_reversals]; worst opposite to unfiltered sign",
            local="SPEED reciprocal centres paper/r0/r1/r2, shared epochs >=5, no new sampling",
        ),
        inputs={
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in paths
        },
        full=full,
        threshold_states=paper_thresholds(rows, intervals, full, red),
        local_p30=dict(
            trajectories=list(TRAJS),
            main=local_main(transfer.load(MAIN), intervals),
            extended_fixed=local_extended(transfer.load(EXT)),
        ),
    )
    raw = {str(t): intervals[str(t)] for t in TOLS}
    result = compact(result)
    for t in TOLS:
        result["threshold_states"][str(t)]["intervals"] = raw[str(t)]
        result["local_p30"]["main"][str(t)]["intervals"] = raw[str(t)]
    for p in PS:
        result["full"][str(p)]["red"] = red[p]
    return result


def comparison_rows(r):
    out = []
    add = lambda *x: out.append(x)
    for p in PS:
        f = r["full"][str(p)]
        add(
            "full",
            p,
            "all",
            "overall",
            f["overall"],
            "",
            "",
            f"red={f['red']};relative={f['relative']}",
        )
        for d in DS:
            add("full", p, d, "slope", f["slopes"][str(d)], "", "", "")
        add(
            "full",
            p,
            "all",
            "linear",
            f["linear"],
            "",
            "",
            f"rank={f['rank']};d15/d13={f['d15_d13']};d15/d3={f['d15_d3']}",
        )
    for t in TOLS:
        k = str(t)
        for p in PS:
            s = r["threshold_states"][k]["P"][str(p)]
            for m, key in (
                ("linear", "linear_range"),
                ("rank", "rank_range"),
                ("d15_d13", "d15_d13_range"),
                ("d15_d3", "d15_d3_range"),
            ):
                a, b = s[key]
                add(
                    "threshold_" + k,
                    p,
                    "all",
                    m,
                    "",
                    a,
                    b,
                    f"stable={s['stable']['linear' if m == 'linear' else 'rank']}"
                    if m in ("linear", "rank")
                    else "",
                )
            for m in ("linear", "rank"):
                w = s["worst"][m]
                add(
                    "threshold_" + k,
                    p,
                    w["deleted_d"],
                    "worst_" + m,
                    w["value"],
                    "",
                    "",
                    f"state={w['state']};reversed={w['reversed']}",
                )
    for t in TOLS:
        k = str(t)
        b = r["local_p30"]["main"][k]
        for e in ("paper", "local_mean"):
            s = b[e]
            for m, key in (
                ("linear", "linear_range"),
                ("rank", "rank_range"),
                ("d15_d13", "d15_d13_range"),
                ("d15_d3", "d15_d3_range"),
            ):
                a, c = s[key]
                add(
                    "local_main_" + k,
                    30,
                    "all",
                    e + "_" + m,
                    "",
                    a,
                    c,
                    f"n={b['valid_states']}",
                )
    ext = r["local_p30"]["extended_fixed"]
    for e in ("paper", "local_mean"):
        s = ext[e]
        for m in ("linear", "rank", "d15_d13", "d15_d3"):
            add(
                "local_extended", 30, "all", e + "_" + m, s[m], "", "", "epochs=220-330"
            )
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    result = analyze()
    rows = comparison_rows(result)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        + "\n",
        encoding="utf-8",
    )
    with (args.output.parent / "comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("section", "P", "d", "metric", "value", "min", "max", "note"))
        w.writerows(rows)


if __name__ == "__main__":
    main()
