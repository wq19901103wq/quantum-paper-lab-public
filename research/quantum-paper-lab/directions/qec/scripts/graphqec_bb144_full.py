"""Replay the 400,000 BB144 shot counts using the same estimator as the initial 4,000."""

import argparse
from pathlib import Path
import graphqec_bb144 as bb

HERE = Path(__file__).resolve().parents[1] / "results/graphqec-bb144-full-20261218"

if __name__ == "__main__":
    # Only accept the output path here. Raw block inputs belong to the sampler's
    # original aggregation command, which can also select the first 4,000 shots.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.parse_args()
    if sum(bb.aggregate(bb.read(HERE / "counts.json"))) != bb.TOTAL:
        raise ValueError("full sample required")
    bb.HERE = HERE
    bb.main()
