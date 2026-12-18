"""Fig. 3 MWPM benchmark. Reuse the two archived selection sets, simulate d=7,9."""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "results"
SHOTS, SEED, P = 50000, 20261103, 0.005
# Published page 7, PDF y coordinates from the top. Each panel has its own scale.
# (panel, d, lower tick %, upper tick %, lower y, upper y, grey line y)
PANELS = [
    ("3a", 3, 1.4, 2, 166.108845, 71.366819, 120.860782),
    ("3a", 5, 1, 8, 166.108845, 71.366819, 151.765741),
    ("3a", 7, 0.5, 2.5, 275.062249, 180.320223, 238.530893),
    ("3a", 9, 0.5, 20, 269.658138, 180.320223, 263.679600),
    ("3b", 3, 1.3, 1.7, 166.108845, 71.366819, 79.775917),
    ("3b", 5, 1, 1.5, 166.108845, 71.366819, 92.549168),
    ("3b", 7, 0.5, 1, 275.062249, 180.320223, 190.239299),
    ("3b", 9, 0.4, 1, 275.062249, 180.320223, 226.465292),
    ("3a-inset", 9, 0.4, 1, 231.255308, 196.528440, 217.364635),
]


def read_axis(panel, y):
    name, _, lo, hi, bottom, top, _ = panel
    fraction = (bottom - y) / (bottom - top)
    if name == "3a-inset":
        return lo + (hi - lo) * fraction
    return lo * (hi / lo) ** fraction


def compare(panel, errors):
    name, d, *_, y = panel
    q = read_axis(panel, y)
    width = read_axis(panel, y - 0.5) - q
    tolerance = width + 3 * math.sqrt(2 * q * (100 - q) / SHOTS)
    current = 100 * errors / SHOTS
    return dict(
        panel=name,
        distance=d,
        shots=SHOTS,
        errors=errors,
        paper_pct=q,
        local_pct=current,
        delta_pp=current - q,
        tolerance_pp=tolerance,
        within=abs(current - q) <= tolerance,
    )


def archived(d):
    path = ROOT / f"yan-mlp-large-d{d}-100k-20261217"
    sig = json.loads((path / "signature.json").read_text())
    if (sig["distance"], sig["test_shots"], sig["data_seed"] + 1) != (d, SHOTS, SEED):
        raise ValueError("wrong selection data")
    rows = json.loads((path / "records.json").read_text())
    if [r["seed"] for r in rows] != [17, 29, 43]:
        raise ValueError("missing initialization")
    counts = [r["sets"]["selection"] for r in rows]
    ((shots, errors),) = {(c["shots"], c["mwpm_errors"]) for c in counts}
    if shots != SHOTS:
        raise ValueError("wrong sample count")
    return errors


def circuit(d):
    import stim

    return stim.Circuit.generated(
        "surface_code:rotated_memory_z",
        distance=d,
        rounds=d,
        after_clifford_depolarization=P,
        after_reset_flip_probability=P,
        before_round_data_depolarization=P,
        before_measure_flip_probability=P,
    )


def sample(d):
    import numpy as np
    import pymatching

    c = circuit(d)
    det, obs = c.compile_detector_sampler(seed=SEED).sample(
        SHOTS, separate_observables=True
    )
    matcher = pymatching.Matching.from_detector_error_model(
        c.detector_error_model(decompose_errors=True)
    )
    pred = matcher.decode_batch(det)
    if pred.shape != obs.shape or obs.shape != (SHOTS, 1):
        raise ValueError("one predicted logical bit per shot required")
    return int(np.count_nonzero(pred != obs))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    path = ap.parse_args().output
    counts = {d: archived(d) if d <= 5 else sample(d) for d in (3, 5, 7, 9)}
    rows = [compare(p, counts[p[1]]) for p in PANELS]
    result = dict(
        paper_reproduced=False,
        selection_seed=SEED,
        new_shots=2 * SHOTS,
        archived_shots=2 * SHOTS,
        main_hits=sum(r["within"] for r in rows if r["panel"] == "3a"),
        comparisons=rows,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2) + "\n")
    with path.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
