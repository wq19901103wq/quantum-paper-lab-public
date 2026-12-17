"""Generate the two predetermined resonance-region grids for Supplement Fig. 1."""
import argparse
import csv
from pathlib import Path
import birnbaum_zz as zz


def targets():
    return sorted({round(round(p["x"] / h) * h, 6)
                   for p in zz.data() if .97 <= abs(p["x"]) <= 1.03
                   for h in (.005, .001)})


def generate(path):
    pending = targets()
    print(len(pending), "detunings", flush=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        for i, x in enumerate(pending):
            row = zz.solve(x)
            zz.check(row)
            if i == 0:
                writer = csv.DictWriter(handle, fieldnames=list(row),lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
            handle.flush()
            print(i+1,x,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    generate(parser.parse_args().output)
