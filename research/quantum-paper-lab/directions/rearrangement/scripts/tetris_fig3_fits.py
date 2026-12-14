"""Compare the printed fits, marker means and binomial shortage probabilities for Fig. 3."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import numpy as np
from scipy.optimize import curve_fit
from scipy.stats import binom

from tetris_fig3 import GROUPS, X0, X1000, Y0, Y200, references


def power_fit(n, y, sigma=None):
    scale = max(n)

    def model(x, amplitude, exponent, intercept):
        return intercept + amplitude * (x / scale) ** exponent

    params, _ = curve_fit(model, n, y, sigma=sigma, p0=(max(y), 1., 1.),
                          bounds=([0, .1, -np.inf], [np.inf, 4, np.inf]))
    return dict(scale=int(scale), amplitude=float(params[0]), exponent=float(params[1]),
                intercept=float(params[2]), max_abs_residual=float(max(abs(model(n, *params) - y))))


def dashed_path(svg, color, last_n):
    matches = [p for p in ET.parse(svg).findall(".//{*}path")
               if p.get("stroke") == color and p.get("stroke-dasharray") == "6 6"]
    path, = matches
    raw = re.findall(r"[ML] (\S+) (\S+)", path.attrib["d"])
    x, y = np.array(raw, dtype=float).T
    n = 1000 * (x-X0) / (X1000-X0)
    # The final segment is clipped at the frame; its endpoint is not a fit sample.
    grid = np.arange(0, last_n + 1, 50)
    np.testing.assert_allclose(n[:-1], grid, atol=.02, rtol=0)
    assert last_n < n[-1] < last_n + 50
    return grid, (Y0-y[:-1]) * 200 / (Y0-Y200)


def diagnose(svg, baseline, surplus):
    groups = {}
    for group, (color, _) in GROUPS.items():
        rows = [r for r in baseline["rows"] if r["group"] == group]
        n, paper, sd = np.array(references(svg, color)).T
        np.testing.assert_array_equal(np.array([(r["N"], r["paper_mean"], r["paper_sd"]) for r in rows]),
                                      np.column_stack((n, paper, sd)))
        grid, curve = dashed_path(svg, color, 300 if group == "sequential" else 1100)
        series = {"paper_markers": paper, "original_simulation": np.array([r["mean"] for r in rows])}
        if group == "compact":
            np.testing.assert_array_equal(n, [r["N"] for r in surplus["rows"]])
            series["surplus_simulation"] = np.array([r["variant_mean"] for r in surplus["rows"]])
        fits = {name: dict(unweighted=power_fit(n, values),
                           weighted_by_paper_sd=power_fit(n, values, sigma=sd))
                for name, values in series.items()}
        shortage = []
        for r in rows:
            prob = float(binom.cdf(r["N"] - 1, r["reservoir_side"] ** 2, .5))
            shortage.append(dict(N=r["N"], side=r["reservoir_side"], probability=prob,
                                 expected=prob*r["trials"], observed=r["insufficient"], draws=r["trials"]))
        groups[group] = dict(dashed_fit=power_fit(grid, curve),
                             doubling_exponent=float(np.log2((curve[2]-curve[0]) / (curve[1]-curve[0]))),
                             dashed_vertices=list(zip(grid.tolist(), curve.tolist())),
                             marker_fits=fits, shortage=shortage)
    return groups


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("surplus", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    raw = args.baseline.read_bytes()
    baseline = json.loads(raw)
    surplus = json.loads(args.surplus.read_bytes())
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == surplus["baseline_sha256"]
    assert hashlib.sha256(args.svg.read_bytes()).hexdigest() == baseline["svg_sha256"]
    result = dict(paper=baseline["paper"], svg_sha256=baseline["svg_sha256"], baseline_sha256=digest,
                  model="intercept + amplitude * (N / scale) ** exponent",
                  groups=diagnose(args.svg, baseline, surplus))
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
