"""Replay the published BP worker on the full TCd3 syndrome space."""

import argparse
import json
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

import numpy as np

from graphqec_color_exact import distribution
from sample_graphqec_color import COMMIT, digest, install
from graphqec_color import DATA


def evaluate(row, limit, override=None):
    from graphqec.qecc import get_code
    from graphqec.decoder.bposd import BPOSD, _create_decoder

    code = get_code("TriangleColorCode", profile_name="[[7,1,3]]", check_basis="Z")
    dem = code.get_dem(2, physical_error_rate=row["p"])
    if digest(str(dem).encode()) != row["dem_sha256"]:
        raise ValueError("unexpected detector model")
    if override is not None:
        dem = override
    bp = BPOSD(dem, max_iter=limit, osd_order=10, n_process=1)
    H, logical, prior = bp.detector_graphs[12], bp.obs_graphs[12], bp.priors[12]
    if H.shape != (12, 59) or logical.shape != (1, 59):
        raise ValueError("unexpected dimensions")
    masks = (1 << np.arange(13)) @ np.vstack((H, logical))
    table = distribution(13, zip(masks, prior)).reshape(2, -1)
    decoder = _create_decoder(H, prior, limit, 10, 1)
    ids = np.arange(4096)
    syndromes = ((ids[:, None] >> np.arange(12)) & 1).astype(bool)
    corrections = np.stack([decoder.decode(s) for s in syndromes]).astype(np.int32)
    if not np.array_equal(corrections @ H.T % 2, syndromes):
        raise ArithmeticError("correction did not reproduce its syndrome")
    bits = (corrections @ logical[0] % 2).astype(np.uint8)
    print(
        version("ldpc"), limit, row["p"], float(table[1 - bits, ids].sum()), flush=True
    )
    return dict(
        p=row["p"],
        lookup=np.packbits(bits).tobytes().hex(),
        masks=[int(x) for x in masks],
        priors=prior.tolist(),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit", choices=[1000, 3000], type=int, required=True)
    args = parser.parse_args()
    root = args.upstream.resolve()
    git = ["git", "-C", str(root)]
    if subprocess.check_output(
        git + ["rev-parse", "HEAD"], text=True
    ).strip() != COMMIT or subprocess.check_output(
        git + ["status", "--porcelain", "--", "graphqec"]
    ):
        raise ValueError("use the unmodified author checkout")
    sys.path.insert(0, str(root))
    install()
    rows = json.loads((DATA / "counts.json").read_text())["rows"]
    raw = dict(ldpc=version("ldpc"), limit=args.limit, stim=version("stim"), rows=[])
    for r in sorted(
        (x for x in rows if x["method"] == "BPOSD"), key=lambda x: x["p"] != 0.005
    ):
        raw["rows"].append(evaluate(r, args.limit))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(raw, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
