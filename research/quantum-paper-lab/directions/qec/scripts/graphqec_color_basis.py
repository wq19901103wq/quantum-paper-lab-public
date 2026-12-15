"""Change only the checks seen by BP-OSD at Table 1's noise rate."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

from sample_graphqec_color import COMMIT, decoder, install, sample


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("upstream", "counts", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    root = args.upstream.resolve()
    if subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() != COMMIT:
        raise ValueError("wrong upstream version")
    sys.path.insert(0, str(root))
    install()
    from graphqec.qecc import get_code
    code = get_code("TriangleColorCode", profile_name="[[7,1,3]]", check_basis="ZX")
    dem = code.get_dem(2, physical_error_rate=.005)
    row = sample("BPOSD", dem, 80000, decoder("BPOSD", code, dem, None),
                 np.full(1 << 18, -1, dtype=np.int8))
    source = json.loads(args.counts.read_text())["rows"]
    ref = next(x for x in source if x["method"] == "ConcatMatching" and x["p"] == .005)
    if row["input_sha256"] != ref["input_sha256"] or row["dem_sha256"] != ref["dem_sha256"]:
        raise ValueError("expected identical ZX inputs")
    args.output.write_text(json.dumps(dict(p=.005, check_basis="ZX", **row), indent=2)+"\n")


if __name__ == "__main__":
    main()
