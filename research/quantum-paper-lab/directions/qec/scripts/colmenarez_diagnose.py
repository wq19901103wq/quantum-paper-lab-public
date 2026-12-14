"""Post hoc checks of the two Fig. 5 discrepancies. Never replace the original samples."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
from zipfile import ZipFile

import stim

from colmenarez_fig5 import ARCHIVE, SHA, SCHEMES, inputs, sample
from decoder_metrics import wilson


def audit_bridge(key, c):
    layout, _, d, _ = key
    first = d**2 + (d-1)**2 * (layout == "unrotated")
    bridges = {t.value for i in c if i.name == "CX" for t in i.targets_copy() if t.value >= first}
    counts = Counter(t.value for i in c if i.name == "X_ERROR" for t in i.targets_copy())
    multiplicity = 1 if layout == "rotated" else 2
    if not bridges or any(counts[b] != multiplicity for b in bridges):
        raise ValueError(key)
    return sorted(bridges)


def operations(c):
    return [i for i in c if i.name != "QUBIT_COORDS"]


def audit(data, archive):
    with ZipFile(archive) as z:
        clean = {}
        for name in z.namelist():
            if "/clean_circuits/" in name and "/Z/" in name and name.endswith(".stim"):
                _, _, code, scheme, _, file = name.split("/")
                d = int(Path(file).stem.split("_L")[1].split("_")[0])
                clean[code.removesuffix("_surface_code"), SCHEMES[scheme], d] = stim.Circuit(z.read(name).decode())
    for key, text in data.items():
        c = stim.Circuit(text)
        # Some noisy ME files omit the drawing coordinates.
        if operations(c.without_noise()) != operations(clean[key[:3]]):
            raise ValueError(key)
        for gate, noise in (("RX", "Z_ERROR"), ("R", "X_ERROR"), ("CX", "DEPOLARIZE2")):
            if ([i.targets_copy() for i in c if i.name == gate] !=
                    [i.targets_copy() for i in c if i.name == noise]):
                raise ValueError((key, gate))
        if key[1] == "UEA":
            audit_bridge(key, c)


def extra_x(key, text):
    c = stim.Circuit(text)
    bridges = audit_bridge(key, c)
    variant = stim.Circuit()
    for op in c:
        variant.append(op)
        if op.name == "X_ERROR":
            variant.append("X_ERROR", bridges, op.gate_args_copy())
    return str(variant)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    data = inputs(args.archive)
    audit(data, args.archive)
    keys = sorted(k for k in data if k[:2] == ("rotated", "UEA"))
    jobs = [(k, extra_x(k, data[k]), 20261214000+i) for i, k in enumerate(keys)]
    jobs.sort(key=lambda j: (j[0][2] in (3, 5) and j[0][-1] == 7, j[0][2]), reverse=True)
    k = ("unrotated", "UEA", 9, 3)
    with ProcessPoolExecutor(7) as pool:
        rows = list(pool.map(sample, jobs[:2]))
        print([(r["d"], r["pL"]) for r in rows], flush=True)
        rows.extend(pool.map(sample, jobs[2:]))
        repeat = list(pool.map(sample, [(k, data[k], 20261215000+i) for i in range(10)]))
    n = sum(r["shots"] for r in repeat)
    e = sum(r["errors"] for r in repeat)
    pooled = dict(repeat[0], seed=None, shots=n, errors=e, pL=e/n, wilson95=wilson(e, n))
    with args.output.open("x") as f:
        json.dump(dict(archive_sha256=SHA, extra_x=rows, unmodified_repeats=repeat, pooled=pooled), f, indent=2)
        f.write("\n")
    print(len(rows), e, n)


if __name__ == "__main__":
    main()
