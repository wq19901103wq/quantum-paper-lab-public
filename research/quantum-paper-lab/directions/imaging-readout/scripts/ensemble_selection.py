"""Recompute Anteneh v4 comparisons from saved model statistics and figure measurements."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

RESULTS = Path(__file__).resolve().parents[1]/"results"
ROOT = RESULTS/"ensemble-selection-20261221"
SEEDS = (260121, 260122, 260123)
PLANS = {"clean":"one-parameter-20261210", "feature":"feature-retrain-20261211",
         "label":"label-retrain-20261211"}
MODELS = ("single", "ensemble")
DELTA = np.linspace(0, 2.1, 40)


def read(path):
    return json.loads(path.read_text())


def distance(panel, crb, values, calibration, key="hull"):
    # Upper bound over the whole colored disk, not just the visible centroid.
    x = np.polyval(np.polyfit(np.linspace(.15, .50, 8), panel["tick_x"], 1), crb)
    ticks = np.linspace(.4, 0., 9) if calibration else np.linspace(.99, .93, 7)
    y = np.polyval(np.polyfit(ticks, panel["tick_y"], 1), values)
    result = np.full(40, np.nan)
    for j, dot in enumerate(panel["dots"], 1):
        if dot[key]:
            hull = np.array(dot[key])
            result[j] = np.hypot(hull[:, 0]-x[j], hull[:, 1]-y[j]).max()
    return result


def agreement(a, limit):
    v = abs(a[np.isfinite(a)])
    return dict(readable=len(v), within=int((v <= limit).sum()), maximum=float(v.max()))


def posterior_metrics(data, markers, crb):
    counts = data["counts"]
    assert counts.shape == (40, 10) and np.all(np.diff(counts, axis=1) >= 0)
    assert counts.min() >= 0 and counts.max() <= 10000
    cal = np.sqrt(np.mean((counts/10000-np.linspace(.01, .99, 10))**2, axis=1))
    overlaps = data["overlap"]
    assert overlaps.shape == (40, 2, 100) and np.all((overlaps >= 0) & (overlaps <= 1))
    first, random = overlaps.mean(2).T
    points = np.array(markers["fig9"]["rings"])
    assert np.min(points[:, 2]) >= .9*markers["fig9"]["template"]
    slope, origin = np.polyfit(np.linspace(.99, .93, 7), markers["fig9"]["tick_y"], 1)
    fig9 = (points[:, 1]-origin)/slope
    detail = dict(fig9=fig9, calibration=cal, crb=np.r_[np.nan, crb[1:]])
    summary = {"fig8":float(overlaps[19, 0, 1]), "mean_calibration_39":float(cal[1:].mean()),
               "fig9_mean":float(fig9.mean())}
    for key, y in [("first", first), ("random", random)]:
        e = (y-fig9)*slope
        d = distance(markers["fidelity"], crb, y, False)
        detail.update({key:y, key+"_fig9_px":e, key+"_fig10_px":d})
        summary[key] = dict(mean=float(y.mean()), mean_abs_diff=float(abs(y-fig9).mean()),
                            fig9=agreement(e, 15), fig10=agreement(d, 17))
    detail["calibration_fig10_px"] = distance(markers["calibration"], crb, cal, True)
    summary["calibration"] = agreement(detail["calibration_fig10_px"], 17)
    for k, y in [("fidelity", first), ("calibration", cal)]:
        px = distance(markers[k], crb, y, k == "calibration", key="adjacent")
        detail[k+"_adjacent_px"] = px
        summary[k+"_adjacent"] = agreement(px, 17)
    return summary, detail


def budget(study):
    trials, members = study["trials"], study["members"]
    failed = study.get("failed_attempt")
    assert len(trials) == 20 and (len(members) == 10 or (len(members) == 9 and failed))
    if len(members) == 9:
        assert failed["index"] == 9 and failed["seed"] == study["seed"]*1000+109
        assert failed["validation"] == failed["native_validation"] == "nan"
    valid = [i for i, t in enumerate(trials) if t["stop"] != "pruned"]
    assert valid[:10] == list(range(10))
    chosen = min(valid, key=lambda i: trials[i]["validation_rmse"][-1])
    assert chosen == study["winner"]
    selected = trials[chosen]
    for i, t in enumerate(trials+members):
        p, n, history = t["params"], t["epochs"], t["validation_rmse"]
        assert n == len(history) and np.isfinite(history).all()
        assert t["updates"] == n*((32000+p["batch_size"]-1)//p["batch_size"])
        assert t["seed"] == study["seed"]*1000+(i if i < 20 else 100+i-20)
        assert (t["weights_sha256"] is None) == (t["stop"] == "pruned")
        if i >= 20:
            assert p == selected["params"] and n == selected["epochs"] and t["stop"] == "budget"
        else:
            best, stale = np.inf, 0
            for step, y in enumerate(history, 1):
                stale = stale+1 if y >= best else 0
                best = min(best, y)
                assert stale < p["patience"] or step == n
            assert (stale == p["patience"]) == (t["stop"] == "early")
            assert n <= p["num_epochs"] and (n == p["num_epochs"] or t["stop"] != "budget")
    return dict(failed_attempt=failed, completed_members=len(members), winner=chosen, val=selected["validation_rmse"][-1], epochs=selected["epochs"],
                pruned=20-len(valid), trial_epochs=sum(t["epochs"] for t in trials),
                trial_updates=sum(t["updates"] for t in trials), member_epochs=len(members)*selected["epochs"],
                member_updates=sum(t["updates"] for t in members),
                probe_max=np.max([t["probe"] for t in trials+members], axis=0).tolist())


def model_metrics(z, log, ref):
    summary, detail = {}, {}
    for m in MODELS:
        if m+"_rmse" not in z:
            assert m == "ensemble"
            for k in ("rmse","bias","variance"):
                key = m+"_"+k
                detail[key] = detail[key+"_diff"] = np.full(40, np.nan)
                detail[key+"_ref"] = ref[key]
            summary[m] = None
            return summary, detail
        rmse, bias, var = [z[m+"_"+k] for k in ("rmse", "bias", "variance")]
        assert rmse.shape == bias.shape == var.shape == (40,) and np.all(var >= 0)
        np.testing.assert_allclose(rmse**2, bias**2+var+1e-8, atol=1e-13, rtol=1e-13)
        d = float(rmse.mean()-log[m])
        summary[m] = dict(log=log[m], rmse=float(rmse.mean()), difference=d, within=abs(d) <= .005,
                          max_rmse=float(rmse.max()), below_052=int((rmse < .52).sum()),
                          variance=float(var.mean()), bias=float(bias.mean()))
        for k, arr in [("rmse", rmse), ("bias", bias), ("variance", var)]:
            key = m+"_"+k
            detail[key] = arr
            detail[key+"_ref"] = ref[key]
            detail[key+"_diff"] = arr-ref[key]
            summary[m][k+"_mae"] = float(abs(arr-ref[key]).mean())
    for k in ("rmse", "variance"):
        diff = z["ensemble_"+k]-z["single_"+k]
        summary[k+"_wins"] = int((diff < 0).sum())
        summary[k+"_gap"] = float(diff.mean())
    return summary, detail


def reference(c):
    log = read(RESULTS/f"ensemble-{PLANS[c]}/training-plan.json")["author_test_rmse"]
    folder = "author-test" if c == "clean" else c+"-noise"
    rows = read(RESULTS/f"ensemble-{folder}-20261102/metrics.json")["records"]
    np.testing.assert_allclose([r["delta"] for r in rows], DELTA, atol=1.e-14, rtol=0)
    ref = {m+"_"+k: np.array([r["methods"][m][k] for r in rows])
           for m in MODELS for k in ("rmse", "variance", "bias")}
    for m in MODELS:
        ref[m+"_rmse"] = np.sqrt(ref[m+"_rmse"]**2+1e-8)
        assert abs(ref[m+"_rmse"].mean()-log[m]) < 1e-6
    return log, ref


def panel_metrics(markers, root):
    panels = markers["panels"]
    rabi = np.load(root/"shift.npz")
    jitter = read(RESULTS/"ensemble-uncertainty-20261102/metrics.json")["records"]
    components = ("aleatoric", "epistemic", "total")
    means = np.array([[[p[k] for k in components] for p in g["points"]] for g in jitter])
    np.testing.assert_allclose([g["noise_sigma"] for g in jitter], np.arange(5)*.2)
    for arr in (rabi["means"], means):
        assert arr.shape == (5, 40, 3)
        np.testing.assert_allclose(arr[:, :, :2].sum(2), arr[:, :, 2], atol=1e-6)
    crb = np.load(RESULTS/"ensemble-author-crb-20261102/curves.npz")
    summary, rows = {}, []
    for n, fig, data, se in [(14, "6", rabi["means"], rabi["se"]), (20, "7", means, None)]:
        for j, key in enumerate(components):
            panel = panels[str(n+2*j)]
            paper = np.array([c["data"] for c in panel["curves"]], float)
            diff = data[:, :, j]-paper
            tol = 13*panel["per_pixel"]
            limits = np.full_like(diff, tol) if se is None else tol+3*se[:, :, j]
            paired = np.isfinite(paper)
            name = fig+"abc"[j]
            summary[name] = dict(component=key, means=data[:, :, j].mean(1).tolist(),
                                 readable=int(paired.sum()), within=int((abs(diff) <= tol).sum()),
                                 within_with_se=int((abs(diff) <= limits).sum()),
                                 paper=float(paper[paired].mean()), local=float(data[:, :, j][paired].mean()),
                                 mae=float(abs(diff[paired]).mean()), maximum=float(abs(diff[paired]).max()))
            settings = [.25,.5,1.,1.5,1.75] if fig == "6" else [0,.2,.4,.6,.8]
            for i, setting in enumerate(settings):
                for t, delta in enumerate(DELTA):
                    rows.append([name, setting, delta, paper[i,t], data[i,t,j], diff[i,t], tol, limits[i,t]])
    for j, key in enumerate(["bayes_rmse", "bayes_std_bound", "unbiased_std_bound"]):
        paper = np.array(panels["4"]["curves"][j]["data"], float)
        diff = crb[key]-paper
        tol = 13*panels["4"]["per_pixel"]
        summary[key] = agreement(diff, tol)
        for i, delta in enumerate(DELTA):
            local = crb[key][i] if i or j == 0 else np.nan
            rows.append(["3a", key, delta, paper[i], local, local-paper[i], tol, tol])
    return summary, rows


def write_table(path, fields, rows):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(fields)
        for row in rows:
            writer.writerow(["" if isinstance(x, float) and not np.isfinite(x) else x for x in row])


def table(path, details):
    fields = list(next(iter(details.values())))
    write_table(path, ["model", "delta", *fields],
                ([name, d, *(v[k][i] for k in fields)]
                 for name, v in details.items() for i, d in enumerate(DELTA)))


def evaluate(root, output):
    archive = read(root/"search.json")
    markers = read(root/"markers.json")
    studies = archive["studies"]
    assert set(studies) == {f"{c}-{s}" for c in PLANS for s in SEEDS}
    author = np.load(root/"author.npz")
    np.testing.assert_allclose(author["delta"], DELTA, atol=1.e-14, rtol=0)
    np.testing.assert_array_equal(author["indices"][:, :100], np.tile(np.arange(100), (40, 1)))
    assert all(len(set(ix)) == 100 for ix in author["indices"][:, 100:])
    primary, curves, budgets, post, detail = {}, {}, {}, {}, {}
    post["author"], detail["author"] = posterior_metrics(author, markers, author["crb"])
    for c in PLANS:
        log, ref = reference(c)
        primary[c] = {"reference":model_metrics(ref, log, ref)[0]}
        if c == "clean":
            for k in ref:
                np.testing.assert_allclose(author[k], ref[k], atol=2e-6, rtol=0)
        rows = []
        for s in SEEDS:
            name = f"{c}-{s}"
            study = studies[name]
            assert study["condition"] == c and study["seed"] == s
            budgets[name] = budget(study)
            with np.load(root/(name+".npz")) as z:
                complete = budgets[name]["completed_members"] == 10
                assert ("ensemble_rmse" in z) == complete
                assert z["forward_errors"].shape == ((11,) if complete else (1,))
                assert np.isfinite(z["forward_errors"]).all()
                budgets[name]["native_fallback"] = np.flatnonzero(z["forward_errors"] >= 2.e-5).tolist()
                budgets[name]["forward_max"] = float(max(z["forward_errors"]))
                row, curves[name] = model_metrics(z, log, ref)
                primary[c][str(s)] = row
                rows.append(row)
                if c == "clean":
                    post[name], detail[name] = posterior_metrics(z, markers, author["crb"])
        primary[c]["across_seeds"] = {}
        for m in MODELS:
            finite = [r[m] for r in rows if r[m] is not None]
            a = [v["rmse"] for v in finite]
            primary[c]["across_seeds"][m] = dict(
                completed=len(a), planned=len(SEEDS), mean=float(np.mean(a)),
                diff=float(np.mean(a)-log[m]), sd=float(np.std(a, ddof=1)),
                within=sum(v["within"] for v in finite))
        primary[c]["original_completed_seeds"] = [s for s in SEEDS if not budgets[f"{c}-{s}"]["failed_attempt"]]
    panels, records = panel_metrics(markers, root)
    output.parent.mkdir(parents=True, exist_ok=True)
    table(output.parent/"estimates.csv", curves)
    table(output.parent/"posteriors.csv", detail)
    write_table(output.parent/"panels.csv",
                ["panel","setting","delta","paper","local","difference","marker","marker_plus_3se"], records)
    metrics = dict(paper_reproduced=False, primary=primary, budgets=budgets,
                   across_seeds_scope="Completed results only. Failed ensemble is null. See budgets for both attempts.",
                   posterior=post, panels=panels)
    output.write_text(json.dumps(metrics, allow_nan=False, indent=2)+"\n")
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    results = evaluate(args.archive, args.output)
    for condition, group in results["primary"].items():
        print(condition, group["across_seeds"])
