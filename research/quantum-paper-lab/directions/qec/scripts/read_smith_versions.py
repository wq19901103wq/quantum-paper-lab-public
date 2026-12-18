"""Extract only the figure coordinates from the authors' sources, without running EPS."""
import argparse
import hashlib
import json
import re
import subprocess
import tarfile
import tempfile
from pathlib import Path
from xml.etree import ElementTree

from read_smith_rates import vertices

CAT = "ConCatFigureFinal.eps"
RATES = "Indep10PercentBestRateFig.eps"
PRL = "d3537c67f2e49563f25872f8271ac65fabfab7de0362465d66a45dd7eab6b906"


def source(path, tex):
    with tarfile.open(path) as archive:
        return {name: archive.extractfile(name).read() for name in (tex, CAT, RATES)}


def paths(pdf, page):
    with tempfile.TemporaryDirectory() as d:
        dst = Path(d) / "page.svg"
        subprocess.run(["pdftocairo", "-svg", "-f", str(page), "-l", str(page),
                        str(pdf.resolve()), str(dst)], check=True)
        return [p for p in ElementTree.parse(dst).iter() if p.tag.endswith("path")
                and p.get("stroke-width")]


def segments(path):
    if path.get("transform") != "matrix(1, 0, 0, -1, 0, 792)":
        raise ValueError("unexpected page transform")
    return [[list(map(float, point.split())) for point in part.split("L")]
            for part in path.get("d").split("M")[1:]]


def extract(v1, v2, pdf):
    old = source(v1, "SP-arxiv.tex")
    new = source(v2, "RevisedSP4.tex")
    if old[CAT] != new[CAT] or hashlib.sha256(pdf.read_bytes()).hexdigest() != PRL:
        raise ValueError("expected the shared Fig. 2 and Caltech PRL")
    tex = old["SP-arxiv.tex"]
    labels = re.findall(rb"p\s*\\approx (0\.19\d{3}|0\.18929)", tex)
    if len(labels) != 5 or b"q_z=q_x/9" not in tex or b"q_z/q_x=" not in new["RevisedSP4.tex"]:
        raise ValueError("unexpected text or version")
    lines = old[RATES].decode("latin1").splitlines()
    blue, zero, red, zero2 = [vertices(lines[i:j]) for i, j in
                              ((257, 417), (418, 578), (580, 740), (741, 901))]
    if zero != zero2 or not all(y == 3439 for x, y in zero):
        raise ValueError("expected two overlaid zero lines")
    first, second = paths(pdf, 2), paths(pdf, 3)
    if len(first) != 21 or len(second) != 7 or not first[16].get("stroke-dasharray"):
        raise ValueError("unexpected Poppler paths")
    # Two zero-axis strokes precede the solid data path. Keep both sides of joins.
    solid = segments(first[15])
    if [len(part) for part in solid[:2]] != [2, 2]:
        raise ValueError("missing axis")
    xticks = [segments(p)[0][0][0] for p in first[1:8]]
    yticks = [segments(p)[0][0][1] for p in first[8:14]]
    frame = list(map(float, re.findall(r"\d+\.\d+", second[0].get("d"))[:6]))
    curves = {key: segments(second[i])[0] for i, key in enumerate(
        ["5", "single_5", "5_in_5_baseline", "hashing", "3"], start=2)}
    if [len(v) for v in curves.values()] != [16, 2, 2, 2, 28]:
        raise ValueError("unexpected number of PRL figure 2 vertices")
    return dict(pdf_sha256=PRL,
                hashes={version: {k: hashlib.sha256(v).hexdigest() for k, v in data.items()}
                        for version, data in (("v1", old), ("v2", new))},
                v1=dict(text=list(map(float, labels)), xticks=[1170,1842,2514,3185,3857,4529],
                        blue=blue, red=red),
                prl=dict(xticks=xticks, yticks=yticks, width=float(first[16].get("stroke-width")),
                         solid=sum(solid[2:], []), dashed=sum(segments(first[16]), []),
                         frame=frame, curves=curves))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("v1", "v2", "pdf", "output"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    data = extract(args.v1, args.v2, args.pdf)
    args.output.write_text(json.dumps(data, separators=(",", ":")) + "\n")
