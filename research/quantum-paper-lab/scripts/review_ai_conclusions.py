"""Recompute five paper comparisons from existing samples, without selecting new models."""
import csv
import json
from pathlib import Path
from statistics import mean
import sys

DIR = Path(__file__).resolve().parents[1] / "directions"
Q = DIR / "qec"
C = DIR / "control/results"
sys.path.insert(0, str(Q / "scripts"))
import graphqec_bb_thresholds as bb


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def zen():
    out = {}
    for code, other in (("five", "Chao"), ("steane", "Goto")):
        data = json.loads((Q / f"results/zen-{code}-verification-20261211/metrics.json").read_text())
        pairs = list(zip(data["RL"]["points"], data[other]["points"], strict=True))
        if len(pairs) != 20 or any(a["p"] != b["p"] for a, b in pairs):
            raise ValueError("unmatched physical errors")
        for key in ("paper", "exact", "sample"):
            def value(row, name):
                if key != "sample":
                    return row[name][key]
                m = row["monte_carlo"]
                return m["accepted"]/m["shots"] if name == "acceptance" else m["failed"]/m["accepted"]
            high = [value(a, "acceptance") > value(b, "acceptance") for a, b in pairs]
            low = [value(a, "conditional_error") < value(b, "conditional_error") for a, b in pairs]
            out[f"{code}_{key}"] = dict(higher_acceptance=sum(high), lower_error=sum(low),
                                       both=sum(a and b for a, b in zip(high, low)))
    search = Q / "results/zen-steane-search-20261211"
    agents = json.loads((search / "ppo.json").read_text())["results"]
    hits = {}
    for file in ("training-traces-3-6.json", "training-traces-9.json"):
        for agent in json.loads((search / file).read_text())["results"]:
            hits[agent["agent"]] = sum(c["physics_pass"] and c["two_qubit_gates"] == 11
                                       and c["used_flags"] == 1 for c in agent["circuits"])
    out["steane_search"] = dict(traced_hits=hits, agents=len(agents),
                                selected=sum(a["selected"] for a in agents))
    return out


def hu():
    groups = bb.load(Q / bb.INPUT, Q / bb.LOW)
    grid = sorted({p for series in groups.values() for p, _ in series if p <= .0075})
    fits = []
    for skip in [None, *grid]:
        subset = {k: [(p, y) for p, y in s if p != skip] for k, s in groups.items()}
        fit = bb.record("published_exclusion", min(grid), max(grid), subset)
        b, g = fit["bposd_threshold"], fit["graphqec_threshold"]
        fits.append(dict(omitted_p=skip, bposd=b, graphqec=g, gap=g-b))
    # Each final batch already contains the pilot shots.
    results = Q / "results"
    b144 = rows(results / "graphqec-bb144-full-20261218/comparison.csv")
    network = next(r for r in rows(results / "graphqec-bb72-20261216/comparison.csv")
                   if r["method"] == "GraphQEC" and r["code"] == "72")
    baseline, = rows(results / "graphqec-bb72-bposd-400k-20261216/comparison.csv")
    rates = {r["method"]: float(r["local"]) for r in b144}
    return dict(bb144_ratio=rates["BPOSD"]/rates["GraphQEC"],
                bb72_ratio=float(baseline["local_per_round"])/float(network["local"]), fits=fits)


def yan():
    out = {}
    for model in ("large-d3", "mlp-large-d3", "mlp-large-d5"):
        records = json.loads((Q / f"results/yan-{model}-100k-20261217/records.json").read_text())
        for split in ("selection", "final"):
            pairs = [r["sets"][split] for r in records]
            extra = [r["paired_neural_only_wrong"] for r in pairs]
            fixed = [r["paired_mwpm_only_wrong"] for r in pairs]
            if any(r["shots"] != 50000 or r["errors"] - r["mwpm_errors"] != a - b
                   for r, a, b in zip(pairs, extra, fixed)):
                raise ValueError("inconsistent paired error counts")
            out[f"{model}_{split}"] = dict(extra=extra, fixed=fixed,
                gap_pp=(mean(extra)-mean(fixed))/500, ler_pct=mean(r["errors"] for r in pairs)/500)
    return out


def anteneh():
    table = rows(DIR / "imaging-readout/results/ensemble-selection-20261221/estimates.csv")
    out = {}
    for model in sorted({r["model"] for r in table}):
        points = [r for r in table if r["model"] == model]
        if len(points) != 40 or len({float(r["delta"]) for r in points}) != 40:
            raise ValueError("expected 40 detunings")
        for suffix in ("_ref", ""):
            name = model.split("-")[0] + "_author" if suffix else model
            diff = [float(r["ensemble_rmse"+suffix])-float(r["single_rmse"+suffix])
                    for r in points if r["ensemble_rmse"+suffix]]
            if not diff and (suffix or model != "feature-260122"):
                raise ValueError("unexpected missing ensemble")
            if diff and len(diff) != 40:
                raise ValueError("incomplete ensemble results")
            if not diff:
                out[name] = None
                continue
            omitted = [mean(diff[:i]+diff[i+1:]) for i in range(40)]
            out[name] = dict(ensemble_minus_single=mean(diff), wins=sum(d < 0 for d in diff),
                             omit_one_range=[min(omitted), max(omitted)])
            if model.startswith("label-"):
                def difference(metric, power):
                    return [float(r["ensemble_"+metric+suffix])**power -
                            float(r["single_"+metric+suffix])**power for r in points]
                mse = difference("rmse", 2)
                bias2 = difference("bias", 2)
                var = difference("variance", 1)
                if any(abs(m-b-v) > 1e-12 for m, b, v in zip(mse, bias2, var)):
                    raise ValueError("inconsistent squared errors")
                for model_name in ("single", "ensemble"):
                    errors = [float(r[model_name+"_rmse"+suffix]) for r in points]
                    out[name][model_name+"_below_sigma"] = sum(e < .52 for e in errors)
                    out[name][model_name+"_max_rmse"] = max(errors)
                out[name].update(mse=mean(mse), bias_squared=mean(bias2), variance=mean(var),
                                 lower_variance=sum(v < 0 for v in var))
    return out


def fujii():
    # Fig. 7(c) example. Match the two capacity axes at the same setting.
    qr = rows(C / "fujii-size-20261215/comparison.csv")
    esn = rows(C / "fujii-esn-20261215/comparison.csv")
    out = {}
    for v in (10, 25, 50):
        selected = {r["task"]: r for r in qr
                    if int(r["n"]) == 7 and float(r["tau"]) == 2 and int(r["v"]) == v}
        for r in esn:
            if int(r["size"]) == 500 and float(r["assumed_radius"]) == 1:
                out[f'V{v}_{r["case"]}'] = {
                    key: [float(selected[t][key])-float(r[prefix+t.lower()]) for t in ("STM", "PC")]
                    for key, prefix in (("paper", "paper_"), ("local", ""))}
    tasks = rows(C / "fujii-narma-20261215/comparison.csv")
    for task in sorted({r["task"] for r in tasks}):
        series = sorted((r for r in tasks if r["task"] == task), key=lambda r: int(r["V"]))
        if [int(r["V"]) for r in series] != [0, 1, 2, 5, 10]:
            raise ValueError("incomplete NARMA comparison")
        out[task] = {k: [float(r[k]) for r in series] for k in ("paper_nmse", "local_nmse")}
    trajectories = rows(C / "fujii-mg-20261220/trajectories.csv")
    for col in trajectories[0]:
        if col.endswith("_target"):
            name = col.removesuffix("_target")
            y = [float(r[col]) for r in trajectories]
            err = [(float(r[name+"_output"])-t)**2 for t, r in zip(y, trajectories)]
            out[name] = {part: sum(err[sl])/sum(t*t for t in y[sl]) for part, sl in
                         (("first200", slice(200)), ("last200", slice(-200, None)), ("all", slice(None)))}
    return out


if __name__ == "__main__":
    print(json.dumps(dict(zen=zen(), hu=hu(), yan=yan(), anteneh=anteneh(), fujii=fujii()),
                     indent=2, allow_nan=False))
