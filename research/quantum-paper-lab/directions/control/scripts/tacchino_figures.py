"""Read the ideal panel and binary patterns directly from arXiv:1811.02266v1 artwork."""
import argparse
import hashlib
import json
from pathlib import Path
import re

import numpy as np
import pymupdf

DIGESTS = {
    "PatternsAndResults.pdf": "a0110387a071da13be62672adeb43b7f2e719451159aa053d3ba9d751ddd580b",
    "PatternsAndResultsN4.pdf": "1dc92dad7ae18f1d855887cb8c59f4643772ae8e8650679b3d87d06c9b636009",
}


def bars(page):
    """Fig. 3d. Pair projected top and bottom by common x and opposite winding."""
    bases, tops = [], []
    axes = []
    for path in page.get_drawings():
        r = path["rect"]
        if r.x1 > 170 or r.y0 < 120:
            continue
        if path["type"] == "s" and 33 < r.x0 < 33.1 and r.width == 0 and 20 < r.height < 23:
            axes.append(r.height)
        edges = path["items"]
        if path["type"] == "f" and len(edges) == 4 and 6.6 < r.width < 6.7 and 6.3 < r.height < 6.5:
            bucket = bases if edges[0][1].y < edges[0][2].y else tops
            bucket.append(tuple((r.tl+r.br)*0.5))
    assert len(bases) == len(tops) == 256 and len(axes) == 1
    b, t = np.array(sorted(bases)), np.array(sorted(tops))
    assert np.min(np.diff(b[:, 0])) > .005 and np.max(abs(b[:, 0]-t[:, 0])) < .003
    # The bottom corner labels are both zero. The input increases towards the left.
    origin = b[b[:, 1].argmax()]
    edges = np.array([b[0]-origin, b[-1]-origin])/15
    grid = (b-origin) @ np.linalg.inv(edges)
    indices = np.rint(grid).astype(int)
    assert np.max(abs(grid-indices)) < .002
    assert set(map(tuple, indices)) == set(np.ndindex(16, 16))
    table = np.empty((16, 16))
    table[tuple(indices.T)] = (b[:, 1]-t[:, 1])/axes[0]
    return dict(unit_pt=axes[0], activation=np.round(table, 8).tolist())


def patterns(page):
    """Fig. 4. Sort filled cells geometrically, independently of printed probabilities."""
    cells = []
    for path in page.get_drawings():
        r = path["rect"]
        if path["type"] == "fs" and 14 < r.width < 14.3 and 14 < r.height < 14.3:
            assert path["fill"] in [(1, 1, 1), (0, 0, 0)]
            cells.append((r.y0, r.x0, int(path["fill"] == (0, 0, 0))))
    assert len(cells) == 144
    grid = np.array([z for _, _, z in sorted(cells)]).reshape(12, 12)
    words = grid.reshape(3, 4, 3, 4).transpose(0, 2, 1, 3).reshape(9, 16)
    labels = ["".join(map(str, row)) for row in words]
    pairs = re.findall(r"exact\s*=\s*([0-9.]+)\s*q\. alg\.\s*=\s*([0-9.]+)", page.get_text())
    assert len(pairs) == 8
    return dict(weight=labels[0], inputs=[dict(bits=b, exact=float(p), qalg=float(q))
                                         for b, (p, q) in zip(labels[1:], pairs, strict=True)])


def extract(directory):
    output = {}
    for name, reader in zip(DIGESTS, (bars, patterns)):
        data = (directory/name).read_bytes()
        if hashlib.sha256(data).hexdigest() != DIGESTS[name]:
            raise ValueError(f"Wrong source file: {name}")
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            output.update(reader(doc[0]))
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(extract(args.directory), indent=2)+"\n")
