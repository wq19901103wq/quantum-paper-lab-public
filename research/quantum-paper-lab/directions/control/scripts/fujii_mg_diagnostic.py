"""Post-run feedback control, excluded from Table II scoring."""
import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from fujii_mg import (CASES, SEED, TEST, TRAIN, V, Reservoir, boundary, closed_loop,
                      fit, hamiltonian, nmse, target)


def diagnostic(args):
    (delay, index, n, tau, sigma, _, _), nodes = args
    y, _ = target(delay)
    truth = y[TRAIN+1:]
    h, _ = hamiltonian(np.random.default_rng(SEED), n)
    res = Reservoir(h, tau, nodes)
    rho, last, w = fit(res, y[:TRAIN+1], sigma, SEED+10*delay+index)
    series = closed_loop(res, rho, last, w, TEST)
    corrected = []
    for s in np.r_[np.clip(series[0], 0, 1), truth[:-1]]:
        rho, row = res.step(rho, s)
        corrected.append(row @ w[:-1] + w[-1])
    if series[1] != corrected[0]:
        raise ValueError("switch step mismatch")
    return dict(delay=delay, case=index, nodes=nodes, closed=nmse(series[1:]-truth, truth),
                corrected=nmse(corrected-truth, truth), projections=boundary(series)["projections"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--workers", type=int, default=1)
    args = p.parse_args()
    ref = json.loads((args.output/"metrics.json").read_text())["cases"]
    cases = [(c, v) for v in (1, 2, 5, 10) for c in CASES]
    with ProcessPoolExecutor(args.workers) as pool:
        rows = list(pool.map(diagnostic, cases))
    for r, a in zip([r for r in rows if r["nodes"] == V], ref, strict=True):
        if ((r["delay"], r["case"]) != (a["delay"], a["case"])
                or not np.isclose(r["closed"], a["nmse"], rtol=1e-10, atol=0)):
            raise ValueError("primary run mismatch")
    with (args.output/"diagnostic.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
