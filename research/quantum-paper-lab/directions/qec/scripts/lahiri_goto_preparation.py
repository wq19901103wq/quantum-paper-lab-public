"""Score Goto's seven-qubit preparation (Fig. 1c) under Lahiri Table I's model."""
import argparse
import json
from pathlib import Path

import stim

from lahiri_state_preparation import score


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = "https://www.nature.com/articles/srep19578/figures/1"
    # Figure 1c, top wire = 0. Operations within a column have disjoint wires.
    circuit = stim.Circuit("""
        H 1 2 3
        CX 1 0 3 5
        CX 2 6
        CX 1 4
        CX 2 0 3 6
        CX 1 5
        CX 6 4
        CX 0 7 5 7 6 7
    """)
    # Goto, Methods: IIIZZZZ, ZZIIZZI, ZIZIZIZ and their X counterparts.
    supports = [(3, 4, 5, 6), (0, 1, 4, 5), (0, 2, 4, 6)]
    result = dict(source_figure=source, **score(circuit, 7, (supports, supports), source))
    args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
