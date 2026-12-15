"""Gaussian compatibility diagnostics, never an empirical ROC (stdlib only)."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import NormalDist

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results"
HALF_WIDTH = 0.19925
NORMAL = NormalDist()
GROUP = {"gn81": "GNS", "gn_paper": "GNS", "roi": "ROI", "roi2": "ROI",
         "wiener3": "Wiener", "wiener10": "Wiener", "wiener35": "Wiener",
         "unsupervised": "Wiener"}


def read_csv(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def intersect(intervals):
    """Preserve reversed endpoints for an empty intersection."""
    intervals = list(intervals)
    if not intervals:
        raise ValueError("no intervals")
    return max(x[0] for x in intervals), min(x[1] for x in intervals)


def interval_record(interval):
    lo, hi = interval
    return dict(low=lo, high=hi, feasible=lo <= hi, gap=max(0., lo-hi))


def probability_band(probability, scale):
    if not 0 < probability < 1 or scale <= 0:
        raise ValueError("invalid probability or log scale")
    band = probability*10**(-HALF_WIDTH/scale), probability*10**(HALF_WIDTH/scale)
    if not 0 < band[0] <= band[1] < 1:
        raise ValueError("band reaches probability boundary")
    return band


def threshold_band(mean, sd, band, kind):
    if not math.isfinite(mean) or not math.isfinite(sd) or sd <= 0:
        raise ValueError("invalid distribution")
    lo, hi = band
    if not 0 < lo <= hi < 1:
        raise ValueError("invalid probability band")
    if kind == "fp":
        # -inv_cdf(p) avoids cancellation in 1-p for small FP.
        return mean-sd*NORMAL.inv_cdf(hi), mean-sd*NORMAL.inv_cdf(lo)
    if kind == "fn":
        return mean+sd*NORMAL.inv_cdf(lo), mean+sd*NORMAL.inv_cdf(hi)
    raise ValueError("unknown error kind")


def tails(mu0, sd0, mu1, sd1, threshold):
    if min(sd0, sd1) <= 0:
        raise ValueError("invalid standard deviation")
    return (0.5*math.erfc((threshold-mu0)/(sd0*math.sqrt(2))),
            0.5*math.erfc((mu1-threshold)/(sd1*math.sqrt(2))))


def signal_band(fp_band, fn_band, variance0, variance1):
    """Exact extrema over rectangular probability and variance bands."""
    if min(*variance0, *variance1) <= 0:
        raise ValueError("nonpositive paper variance")
    values = [-math.sqrt(v0)*NORMAL.inv_cdf(fp)-math.sqrt(v1)*NORMAL.inv_cdf(fn)
              for fp in fp_band for fn in fn_band
              for v0 in variance0 for v1 in variance1]
    return min(values), max(values)


def load_inputs():
    replay = BASE / "detection-replay-20261215"
    scores = json.loads((replay / "scores.json").read_text())
    old = json.loads((BASE / "author-detection-full-20261102/metrics.json").read_text())["records"]
    scores += [r for r in old if r["algorithm"] in ("gn_paper", "roi", "wiener10")]
    data = {(r["algorithm"], r["exposure_ms"]): r for r in scores}
    if len(scores) != 96 or len(data) != 96:
        raise ValueError("expected eight configurations at twelve exposures")
    rates = read_csv(replay / "rates.csv")
    variances = {(r["method"], int(r["exposure_ms"]), r["kind"]): r
                 for r in read_csv(replay / "comparison.csv")}
    reference = {}
    for r in read_csv(BASE / "detection-fig11-20261215/reference.csv"):
        scale = float(r["pt_per_decade"])
        probability = 10**(-float(r["y_pt"])/scale)
        reference[r["method"], int(r["exposure_ms"]), r["kind"].lower()] = (
            probability, probability_band(probability, scale))
    return data, rates, variances, reference


def evaluate():
    data, rates, variances, refs = load_inputs()
    rows, summaries = [], {}
    for method in GROUP:
        own = []
        for ms in range(5, 41, 5):
            r = data[method, ms]
            mu0, mu1 = r["empty_mean"], r["occupied_mean"]
            sd0, sd1 = math.sqrt(r["empty_var"]), math.sqrt(r["occupied_var"])
            gap = mu1-mu0
            if gap <= 0:
                raise ValueError("signal must increase with occupancy")
            pfp, bfp = refs[GROUP[method], ms, "fp"]
            pfn, bfn = refs[GROUP[method], ms, "fn"]
            tfp = threshold_band(mu0, sd0, bfp, "fp")
            tfn = threshold_band(mu1, sd1, bfn, "fn")
            joint = intersect((tfp, tfn))
            alpha = tuple((t-mu0)/gap for t in joint)
            z = tuple((t-mu0)/sd0 for t in joint)
            v0 = variances[method, ms, "empty"]
            v1 = variances[method, ms, "occupied"]
            vb = lambda v: (float(v["paper"])-float(v["tolerance"]),
                            float(v["paper"])+float(v["tolerance"]))
            ds = signal_band(bfp, bfn, vb(v0), vb(v1))
            slope = tuple(d/(ms/1000) for d in ds)
            factor = float(v0["local"])/r["empty_var"]
            if not math.isclose(factor, float(v1["local"])/r["occupied_var"], rel_tol=1e-10):
                raise ValueError("inconsistent variance conversion")
            local_signal = gap*math.sqrt(factor)
            row = dict(method=method, exposure_ms=ms, figure=int(v0["figure"]),
                       paper_fp=pfp, paper_fn=pfn, fp_low=bfp[0], fp_high=bfp[1],
                       fn_low=bfn[0], fn_high=bfn[1],
                       fp_threshold_low=tfp[0], fp_threshold_high=tfp[1],
                       fn_threshold_low=tfn[0], fn_threshold_high=tfn[1],
                       joint_low=joint[0], joint_high=joint[1], joint=int(joint[0]<=joint[1]),
                       threshold_gap=max(0., joint[0]-joint[1]),
                       alpha_low=alpha[0], alpha_high=alpha[1], z_low=z[0], z_high=z[1],
                       paper_empty_var=float(v0["paper"]), local_empty_var=float(v0["local"]),
                       empty_var_delta=float(v0["delta"]),
                       paper_occupied_var=float(v1["paper"]), local_occupied_var=float(v1["local"]),
                       occupied_var_delta=float(v1["delta"]),
                       variance_visibility_empty=v0["visibility"], variance_visibility_occupied=v1["visibility"],
                       signal_low=ds[0], signal_high=ds[1], local_signal=local_signal,
                       signal_minus_low=local_signal-ds[0], signal_minus_high=local_signal-ds[1],
                       slope_low=slope[0], slope_high=slope[1],
                       physical_signal=2881*ms/1000,
                       physical_signal_hit=int(ds[0] <= 2881*ms/1000 <= ds[1]))
            checks = [a for a in rates if a["method"] == method and int(a["exposure_ms"]) == ms]
            if not checks:
                raise ValueError("missing empirical classification")
            for a in checks:
                rule = a["threshold_rule"]
                threshold = float(a["threshold"])
                predicted = tails(mu0, sd0, mu1, sd1, threshold)
                row[rule+"_threshold"] = threshold
                for k, kind, prediction, paper in zip(("fp", "fn"), ("empty", "occupied"), predicted, (pfp, pfn)):
                    n, count = int(a[k+"_n"]), int(a[k+"_count"])
                    if n != r[kind+"_sites"] or not 0 <= count <= n:
                        raise ValueError("invalid held-out denominator")
                    observed = count/n
                    if not math.isclose(observed, float(a[k+"_local"]), abs_tol=1e-14):
                        raise ValueError("stored rate disagrees with count")
                    if not math.isclose(paper, float(a[k+"_paper"]), rel_tol=1e-12):
                        raise ValueError("paper rate changed")
                    for field, value in dict(n=n, count=count, observed=observed,
                                             gaussian=prediction, gaussian_count=prediction*n,
                                             gaussian_minus_observed=prediction-observed,
                                             observed_minus_paper=observed-paper,
                                             gaussian_minus_paper=prediction-paper).items():
                        row[rule+"_"+k+"_"+field] = value
            own.append(row)
        summaries[method] = dict(pairs=len(own), joint=sum(r["joint"] for r in own),
            alpha=interval_record(intersect((r["alpha_low"],r["alpha_high"]) for r in own)),
            z=interval_record(intersect((r["z_low"],r["z_high"]) for r in own)),
            physical_slope=interval_record(intersect((r["slope_low"],r["slope_high"]) for r in own)))
        s = summaries[method]["physical_slope"]
        s["contains_2881"] = s["low"] <= 2881 <= s["high"]
        rows.extend(own)
    summary = dict(paper_reproduced=False, interpretation="Gaussian moment compatibility, not empirical ROC",
                   paper_url="https://arxiv.org/pdf/2409.16856v1", half_width_pt=HALF_WIDTH,
                   variance_exposures=12, joint_exposures=8, unavailable_fp_fn_ms=[50,60,70,80],
                   pairs=len(rows), joint=sum(r["joint"] for r in rows), methods=summaries)
    return summary, rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    summary, rows = evaluate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n")
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
