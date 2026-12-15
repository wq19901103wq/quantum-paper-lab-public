"""Run the authors' archived S15 fit on both sets of Concat-Matching counts."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from graphqec_d5 import DS, read

FILES = {
    "threshold.py": "cc53aaca0823724ae62acf730b0559ec28c31c7c61f8e1c964b5a11f507394aa",
    "paper_stats.py": "a234b2f6790124537e3271e2c4d9b25a0d15e4fb572b7f19974b88ffce44aa71",
}


def run(parent, data):
    for name, expected in FILES.items():
        path = parent / "graphqec/benchmark" / name
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("wrong threshold source")
    sys.path.insert(0, str(parent.resolve()))
    from graphqec.benchmark.threshold import legacy_fit, per_round_parity, FAMILIES

    rows = [r for d in DS for r in read(data / f"cm-{d}.json")] + read(
        data / "cm-more.json"
    )
    rows.sort(key=lambda r: (r["d"], r["p"]))
    for r in rows:
        if (r["d"], r["p"]) == (5, 0.005):
            r["errors"] = read(data / "d5-ConcatMatching.json")["errors"]
    out = {}
    for key, cap in (("all", 0.0075), ("legacy", FAMILIES["Color"]["fit_pmax"])):
        values = {}
        selected = [r for r in rows if r["p"] <= cap]
        for field, source in (("initial", "initial"), ("local", "errors")):
            p = [r["p"] for r in selected]
            n = [(3 * r["d"] ** 2 + 1) // 4 for r in selected]
            y = per_round_parity(
                [r[source] / r["shots"] for r in selected], [r["d"] for r in selected]
            )
            values[field] = legacy_fit(p, n, y)
            if not values[field]["ok"]:
                raise ArithmeticError("legacy solver failed")
        out[key] = values
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    a = parser.parse_args()
    (a.data / "author-fit.json").write_text(
        json.dumps(run(a.source, a.data), indent=2, allow_nan=False) + "\n"
    )
