"""Compare two overfull-line policies from a pinned implementation on the Fig. 3 inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys

import numpy as np


REVISION = "317788744aeff817c63b76575445a6d86026787d"
REPOSITORY = "https://github.com/quentinmarolleau/tetris-sorting"


def compare(reference, row, seed):
    size, side = row["L"], row["reservoir_side"]
    window = reference.target_geometry(side, shape=(size, size))
    rng = np.random.default_rng([seed, 0, size])
    digest = hashlib.sha256()
    insufficient = unfilled = 0
    scores = {"leftmost": [], "default": []}
    policies = {"leftmost": ("LEFTMOST",), "default": reference.DEFAULT_RUN_SELECTION}
    for _ in range(row["trials"]):
        matrix = rng.random((side, side)) < .5
        digest.update(np.packbits(matrix).tobytes())
        if matrix.sum() < window.sites:
            insufficient += 1
            continue
        if not reference.configuration_kept(matrix, window):
            unfilled += 1
            continue
        for name, policy in policies.items():
            cost = reference.rearrangement_metrics(matrix, window, run_selection=policy)
            scores[name].append(cost.total_bottleneck)

    if insufficient != row["insufficient"]:
        raise ValueError(f"Different count of deficient inputs at L={size}")
    result = dict(L=size, N=window.sites, side=side, trials=row["trials"],
                  input_packbits_sha256=digest.hexdigest(), success=len(scores["leftmost"]),
                  insufficient=insufficient, unfilled=unfilled, paper_mean=row["paper_mean"],
                  paper_sd=row["paper_sd"])
    for name, values in scores.items():
        mean, sd = float(np.mean(values)), float(np.std(values, ddof=1))
        result[name] = dict(mean=mean, sd=sd, mean_minus_paper=mean-row["paper_mean"],
                            sd_minus_paper=sd-row["paper_sd"])
    change = np.subtract(scores["default"], scores["leftmost"])
    result["default_minus_leftmost"] = dict(mean=float(change.mean()),
                                            se=float(change.std(ddof=1) / np.sqrt(len(change))))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    checkout = args.checkout.resolve()
    revision = subprocess.check_output(["git", "-C", checkout, "rev-parse", "HEAD"], text=True).strip()
    if revision != REVISION:
        parser.error(f"Expected {REVISION}, found {revision}")
    subprocess.run(["git", "-C", checkout, "diff", "--quiet", "HEAD", "--", "tetris"], check=True)
    sys.path.insert(0, str(checkout))
    import tetris as reference

    raw = args.baseline.read_bytes()
    baseline = json.loads(raw)
    rows = []
    for row in baseline["rows"]:
        if row["group"] == "compact":
            rows.append(compare(reference, row, baseline["seed"]))
            print(f'Completed N={row["N"]}', flush=True)
    report = dict(repository=REPOSITORY, revision=revision, python=platform.python_version(),
                  numpy=np.__version__, seed=baseline["seed"], baseline_sha256=hashlib.sha256(raw).hexdigest(),
                  default_policy=reference.DEFAULT_RUN_SELECTION, units="lattice spacings", rows=rows)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
