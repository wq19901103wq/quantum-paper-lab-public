"""Bound the ideal OPO minimum for every phase law with given RMS error."""

import argparse
import csv
import json
import math
from pathlib import Path

TOL_DB = 0.005
TARGETS = ((3.9, -8.66), (1.5, -12.81))


def bound(degrees, target_db):
    sigma = math.radians(degrees)
    if not 0 < sigma < math.pi / 4:
        raise ValueError("trial requires 0 < RMS phase < pi/4 rad")
    root = math.sqrt(sigma)
    x = (1 - root) / (1 + root)
    # Zero-frequency reflected field, with the escape port as the only bath.
    squeezed = (1 - 2 / (1 + x)) ** 2
    amplified = (1 - 2 / (1 - x)) ** 2
    if abs(squeezed - sigma) >= 1e-12:
        raise ArithmeticError("trial pump failed to reproduce trial variance")
    q_max = sigma**2
    upper = (1 - q_max) * squeezed + q_max * amplified
    db = 10 * math.log10(upper)
    # E sin²(phi) <= sin²(sigma) for sigma < pi/2 by the concave
    # majorant of sin²(sqrt(t)) that is flat after t = pi²/4.
    # Symmetric excursions at +/-sigma attain this worst case.
    sharp = 10 * math.log10(math.sin(2 * sigma))
    return dict(rms_deg=degrees, target_db=target_db, trial_x=x,
                squeezed=squeezed, amplified=amplified, leakage_upper=q_max,
                minimum_upper_db=db, upper_minus_target_db=db - target_db,
                excluded=db < target_db - TOL_DB,
                worst_minimum_db=sharp, worst_minus_target_db=sharp - target_db)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    path = parser.parse_args().output
    metrics = dict(tolerance_db=TOL_DB, bounds=[bound(*t) for t in TARGETS])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8")
    with path.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(metrics["bounds"][0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(metrics["bounds"])


if __name__ == "__main__":
    main()
