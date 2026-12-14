#!/usr/bin/env python3
"""Run the author's Moon AutoDot tuning loop on the mock (simulated) device.

Reproduction scope: the refactored AutoDot v1.0.1 Playground pipeline —
Brownian sampling, conditional GPR/GPC models, pruning and the staged
investigation on the author's mock 3D device. The demo returns plunger-gate
coordinates at each investigation stage. The archive supports stage counts,
while Table 1 success counts require labelled two-dimensional current maps.

Author code is not modified: dependency shims and config overrides live here.
"""
import argparse
import hashlib
import json
import multiprocessing
import os
import platform
import pickle
import subprocess
import sys
import time
from pathlib import Path

# The author pipeline forks a Brownian-sampling child process every iteration
# after GPR/GPC models are live. A multithreaded BLAS pool inherited across
# fork segfaults the child (parent then blocks forever on its result pipe),
# so pin every BLAS/OMP layer to one thread before numpy/scipy load.
for _var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
             "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_var, "1")

import numpy as np

CONTROL = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
STUBS = SCRIPTS / "autodot_stubs"
DEFAULT_UPSTREAM = CONTROL.parents[3] / "tmp" / "research-all" / "autodot"
DEMO_CONFIG = "mock_device_demo_config.json"


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def highres_metrics(extra_measurements):
    """Count final-stage entries and the two-dimensional maps saved there."""
    final_payloads = [
        entry["extra_measure"][-1][3] for entry in extra_measurements
        if isinstance(entry, dict) and entry["conditional_idx"] == 3
    ]
    return dict(highres_stage_entries=len(final_payloads),
                highres_stability_diagrams=sum(np.ndim(data) == 2 for data in final_payloads),
                paper_successes_by_labeller=None)  # The demo has no reader labels.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, default=DEFAULT_UPSTREAM)
    parser.add_argument("--iterations", type=int, default=50)
    parser.add_argument("--seed", type=int, default=424242)
    parser.add_argument("--keep-pauses", action="store_true",
                        help="keep the demo config's simulated measurement delays")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()

    sys.path.insert(0, str(STUBS))
    sys.path.insert(0, str(args.upstream.parent))
    os.environ.setdefault("MPLBACKEND", "Agg")
    try:
        multiprocessing.set_start_method("fork")
    except RuntimeError:
        pass

    # numpy>=1.24 removed the scalar aliases (np.float/np.bool/...) that author
    # code (numpy~1.18 era) still calls at runtime; restore the two in use.
    for _name, _alias in (("float", float), ("bool", bool)):
        if not hasattr(np, _name):
            setattr(np, _name, _alias)

    from autodot.tune import tune_with_playground_from_file
    import autodot.Sampler_factory as _sampler_factory

    # numpy>=1.24 rejects a 0-d probability vector in RandomState.choice;
    # author code squeezes single-candidate predictions to a scalar (numpy~1.18
    # tolerated it). Keep the probability vector at least 1-d.
    def _predict_probs_compat(points, gpc_list):
        total = gpc_list.predict_comb_prob(points)
        return np.atleast_1d(np.asarray(total).squeeze()), None, None

    _sampler_factory.predict_probs = _predict_probs_compat

    # author latent bug: choose_next returns None when every candidate point is
    # too close to an observed point; select_point then crashes on
    # v - origin. Fall back to the same random direction the author uses for
    # the no-boundary-point branch.
    _select_point = _sampler_factory.select_point
    fallbacks = {"candidate_exhaustion": 0}

    def _select_point_compat(hypersurface, selection_model, origin, boundary_points,
                             vols_pinchoff, directions, gpr_in_use=True, gpc_in_use=True):
        try:
            return _select_point(hypersurface, selection_model, origin, boundary_points,
                                 vols_pinchoff, directions, gpr_in_use, gpc_in_use)
        except TypeError as e:
            if "NoneType" not in str(e):
                raise
            fallbacks["candidate_exhaustion"] += 1
            return _sampler_factory.random_angle_directions(
                len(origin), 1, np.array(directions))[0], None

    _sampler_factory.select_point = _select_point_compat

    config = json.loads((args.upstream / DEMO_CONFIG).read_text())
    config["playground"]["plot"] = False
    config["general"]["num_samples"] = args.iterations
    config["save_dir"] = str(args.output) + os.sep
    if not args.keep_pauses:
        for stage in config["investigation"].values():
            if isinstance(stage, dict) and "pause" in stage:
                stage["pause"] = 0.0
    config_path = args.output / "config.json"
    config_path.write_text(json.dumps(config, indent=2))

    np.random.seed(args.seed)
    metadata = dict(command=sys.argv, upstream_tag="v1.0.1",
                    upstream_commit=subprocess.check_output(
                        ["git", "-C", str(args.upstream), "rev-parse", "HEAD"], text=True).strip(),
                    upstream_zenodo="10.5281/zenodo.3966318",
                    iterations=args.iterations, seed=args.seed,
                    pauses_kept=args.keep_pauses,
                    platform=platform.platform(), python=platform.python_version(),
                    numpy=np.__version__,
                    scope="author AutoDot v1.0.1 Playground pipeline on mock device; "
                          "no hardware timing claim",
                    paper_reproduced=False,
                    shims=["mkl no-op", "numpy scalar aliases",
                           "predict_probs 1-d p", "select_point None fallback"])
    run_start = time.perf_counter()
    tune_with_playground_from_file(str(config_path))
    run_seconds = time.perf_counter() - run_start

    pkl = args.output / "tuning.pkl"
    data = pickle.load(open(pkl, "rb"))
    n = int(data["num_samples"]) if "num_samples" in data else args.iterations
    ci = [int(x) for x in data["conditional_idx"]]
    det = [bool(x) for x in data["detected"]]
    metrics = dict(
        iterations=len(ci) if ci else n,
        stage_counts={"0_no_pinch": ci.count(0), "1_no_peak": ci.count(1),
                      "2_poor_region": ci.count(2), "3_nice_region": ci.count(3)},
        pinchoff_detected=sum(det),
        candidate_exhaustion_fallbacks=fallbacks["candidate_exhaustion"],
        **highres_metrics(data["extra_measure"]),
        tuning_pkl_sha256=hashlib.sha256(pkl.read_bytes()).hexdigest(),
        config_sha256=hashlib.sha256(config_path.read_bytes()).hexdigest(),
        run_wall_seconds=run_seconds)
    write_json(args.output / "metrics.json", metrics)
    metadata.update(status="passed",
                    wall_seconds=time.perf_counter() - start,
                    paper_validation_summary=(
                        "mock stage counts only, with no current maps for labelling; "
                        "paper Fig. 5 timings require hardware wall-clock and are not reproduced"))
    write_json(args.output / "run.json", metadata)
    print(json.dumps(metrics, indent=2), flush=True)


if __name__ == "__main__":
    main()
