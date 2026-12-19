"""PRL 80, 869 (1998), Fig. 2. Separate wire sampling from Wigner normalization."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile

import bk_projection as proj
from bk_kernel import B, S, LOSS, U, fidelity

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/"results/bk-mesh-20261219"
PDF_SHA = "c66b79c153aa6a9531d32749cade4d145dd928b93a1924e0f107835aa31eb39a"
CASES = {"input": (0, 1), "quantum": (S, 1), "display_only": (S, B)}
STYLES = {"line": (0., 0.), "column": (0., .5), "stroke": (2., .5)}


def write_table(file, rows):
    with file.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def spectrum(pdf, archive):
    """Project onto the Figure 2 interior. No use of any simulated outlines."""
    import numpy as np
    from scipy import ndimage as ndi
    from PIL import Image
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != PDF_SHA:
        raise ValueError("different paper bitmap")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdfimages", "-f", "3", "-l", "3", "-png", pdf, Path(tmp)/"fig"], check=True)
        gray = np.array(Image.open(Path(tmp)/"fig-000.png").convert("L"), dtype=float)
    for column in (122, 1143):
        for row in (140, 190, 380, 480, 730, 1050, 1200, 1290):
            if (gray[row, column-5:column+6] < 128).sum() != 4:
                raise ValueError("axis width changed")
    n = 1536
    x = (np.arange(n)/n-.5)[None, :]*3
    p = (np.arange(n)/n-.5)[:, None]*5.6
    u = x*470/3-p*276/5.6
    index = np.clip(np.rint(u).astype(int)+360, 0, 720)
    smoothed = ndi.gaussian_filter(gray, 3)
    for case, (s, factor) in CASES.items():
        b = 1+2*s
        panel = "input" if case == "input" else "quantum"
        col = 495 if panel == "input" else 1517
        peaks = np.exp(-2*(x*x+(p-1.5)**2)/b)+np.exp(-2*(x*x+(p+1.5)**2)/b)
        fringe = 2*np.exp((-2*(x*x+p*p)-9*s)/b)*np.cos(6*x/b)
        w = (peaks-fringe)/(np.pi*b*(1-np.exp(-4.5)))
        v = 573.5-23*x-p*117/5.6-1174*w*factor
        coords = [v, u+col]
        top, bottom = [np.array([r[1] for r in archive[panel, k]])[index] for k in ("top", "bottom")]
        mask = (v > top+16) & (v < bottom-16) & (abs(u) < 360)
        contrast = ndi.map_coordinates(smoothed, coords, order=1)-ndi.map_coordinates(gray, coords, order=1)
        for axis, label in enumerate("xp"):
            signal = (contrast*mask).sum(axis=axis)
            coeff = np.fft.rfft(signal)/mask.sum()
            for j in range(20, 201):
                yield dict(case=case, axis=label, cycles=j, amplitude=round(abs(coeff[j]), 8),
                           in_phase=round(coeff[j].real, 8))


def mesh(s, factor, nx, n_p):
    def point(i, j):
        x, p = (i/nx-.5)*3, (j/n_p-.5)*5.6
        return 470*x/3-276*p/5.6, 573.5-23*x-117*p/5.6-1174*proj.wigner(x, p, s)*factor
    return [[point(i, j) for j in range(n_p+1)] for i in range(nx+1)]


def wire(net, radius, half):
    """Extrema of projected segments with circular ends inside each pixel strip."""
    ends = {i: [] for i in U}
    for strip in [*net, *zip(*net)]:
        for a, b in zip(strip, strip[1:]):
            (left, y), (right, z) = sorted((a, b))
            slope = (z-y)/(right-left)
            offset = radius*slope/math.hypot(1, slope)
            lo = max(min(U), math.ceil(left-half-radius-1e-10))
            hi = min(max(U), math.floor(right+half+radius+1e-10))
            for u in range(lo, hi+1):
                # Extremum of y(t) +/- the vertical extent of a disk at t.
                for sign in (1, -1):
                    free = u+sign*((half if slope >= 0 else -half)+offset)
                    t = max(left, min(right, free))
                    dx = max(0, abs(u-t)-half)
                    ends[u].append(y+slope*(t-left)+sign*math.sqrt(max(0, radius**2-dx**2)))
    return {e: [(u, f(v)) for u, v in ends.items()] for e, f in (("top", min), ("bottom", max))}


def photon_bound(s):
    """At the origin the displacement channel maps number state n to 2(-q)^n/(pi b)."""
    b, a2 = 1+2*s, 1.5**2
    q = (1-2*s)/b
    p1 = a2/math.sinh(a2)
    center = -2/(math.pi*b)*math.sinh(a2*q)/math.sinh(a2)
    # For q in (0,1), placing all higher odd mass at n=3 minimizes the center.
    if not 0 < q < 1:
        raise ValueError("requires 0 < s < 1/2")
    return dict(q=q, p1=p1, center=center, lower=-2/(math.pi*b)*(p1*q+(1-p1)*q**3),
                required_p1=(.260*math.pi*b/2-q**3)/(q-q**3))


def projected_bound(paper_row):
    """Drop both positive peaks, use |cos|<=1 and bound the tilt by Cauchy-Schwarz."""
    amplitude = 2*math.exp(-9*S/B)/(math.pi*B*(1-math.exp(-4.5)))
    # The whole frame is inside radius 3.2. Upper endpoint for tilt, lower for exp.
    upper = max(578.5+35*(i+1)/1000+1180*amplitude*math.exp(-2*(i/1000)**2/B)+2.5
                for i in range(3200))
    return dict(amplitude=amplitude, row_upper=upper, paper_row=paper_row, gap_after_12=paper_row-12-upper)


def run(output, pdf=None):
    data = proj.read_archive()
    output.parent.mkdir(parents=True, exist_ok=True)
    if pdf:
        freqs = list(spectrum(pdf, data))
        write_table(output.with_name("spectrum.csv"), freqs)
    else:
        if output.parent.resolve() != BASE.resolve():
            output.with_name("spectrum.csv").write_bytes((BASE/"spectrum.csv").read_bytes())
        with (BASE/"spectrum.csv").open() as stream:
            freqs = list(csv.DictReader(stream))
    peaks = {}
    for case in CASES:
        peaks[case] = {}
        for label in "xp":
            samples = {int(r["cycles"]): float(r["amplitude"]) for r in freqs
                       if r["case"] == case and r["axis"] == label}
            if set(samples) != set(range(20, 201)):
                raise ValueError("incomplete frequency range")
            k = max(samples, key=samples.get)
            peaks[case][label] = dict(cycles=k, amplitude=samples[k])
    nx, n_p = [peaks["input"][k]["cycles"] for k in "xp"]
    result = dict(paper_id="doi:10.1103/PhysRevLett.80.869", s=S, b=B, inferred_mesh=[nx, n_p],
                  peaks=peaks, photon=photon_bound(S), projection=projected_bound(data["quantum", "bottom"][360][1]),
                  fidelities={}, panels={})
    original = json.loads(proj.ARCHIVE.with_name("metrics.json").read_text())
    result["original_grid_checks"] = all(r["passed"] for k in ("fields", "fidelities")
                                         for r in original[k].values())
    checks = [result["original_grid_checks"]]
    for name, s, paper in (("quantum", S, .6285), ("classical", 1+LOSS, .2487)):
        f = fidelity(s, 160)
        result["fidelities"][name] = dict(paper=paper, computed=f, delta=f-paper)
        checks.append(abs(f-paper) <= .00005)
    result["display_only_overlap"] = result["fidelities"]["quantum"]["computed"]*B
    rows = []
    for case, (s, factor) in CASES.items():
        panel = "input" if case == "input" else "quantum"
        net = mesh(s, factor, nx, n_p)
        center = proj.wigner(0., 0., s)*factor
        target = -.636 if panel == "input" else -.270
        info = dict(center=center, center_delta=center-target, integral=factor)
        result["panels"][case] = info
        if case != "display_only":
            checks.append(abs(center-target) <= .01 and center < 0)
        for style, (radius, half) in STYLES.items():
            info[style] = {}
            for edge, calc in wire(net, radius, half).items():
                paper = [r[:2] for r in data[panel, edge]]
                ab, ba = proj.distances(paper, calc), proj.distances(calc, paper)
                stats = dict(paper_to_sim=proj.stats(ab, paper), sim_to_paper=proj.stats(ba, calc),
                             segments=proj.compare(paper, calc, True))
                info[style][edge] = stats
                if case != "display_only" and style == "column":
                    checks.extend([stats["paper_to_sim"]["passed"], stats["sim_to_paper"]["passed"]])
                for (u, y), (_, v), d, e in zip(paper, calc, ab, ba, strict=True):
                    rows.append(dict(case=case, style=style, edge=edge, u=int(u), paper_y=int(y),
                                     calc_y=v, delta=v-y, paper_to_sim=d, sim_to_paper=e))
    result["paper_reproduced"] = all(checks)
    write_table(output.with_name("comparison.csv"), rows)
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    return result


def plot(path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    with path.with_name("comparison.csv").open() as f:
        data = [r for r in csv.DictReader(f) if r["style"] == "column" and r["edge"] == "bottom"]
    with path.with_name("spectrum.csv").open() as f:
        fr = [r for r in csv.DictReader(f) if r["axis"] == "p"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.15), layout="constrained")
    ink, red, blue = "#202f42", "#b93d22", "#107e77"
    labels = [("input", "Input", ink), ("quantum", "Eq. (8)", red), ("display_only", "Display only  b × W", blue)]
    for ax in axes:
        ax.spines[["right", "top"]].set_visible(False)
        ax.grid(axis="y", color="#e4e9ed")
        ax.set_axisbelow(True)
    a, b = axes
    for case, label, color in labels:
        pts = [r for r in fr if r["case"] == case and 45 <= int(r["cycles"]) <= 75]
        a.plot([int(r["cycles"]) for r in pts], [float(r["amplitude"]) for r in pts],
               ".-", color=color, lw=1.5, label=label)
    a.set(title="Interior grid along p", xlabel="Cycles across the axis", ylabel="Contrast amplitude (gray levels)")
    a.legend(loc="upper right", frameon=False, fontsize=9)
    for case, label, color in labels[1:]:
        pts = [r for r in data if r["case"] == case and abs(int(r["u"])) <= 35]
        x = [int(r["u"]) for r in pts]
        if case == "quantum":
            b.plot(x, [float(r["paper_y"]) for r in pts], color=ink, lw=3, label="Published edge")
        b.plot(x, [float(r["calc_y"]) for r in pts], ls="--", color=color, lw=2, label=label)
    limit = json.loads(path.read_text())["projection"]["row_upper"]
    b.axhline(limit, ls=":", color=red)
    b.text(-34, limit+9, f"Bound   {limit:.1f}", color=red, va="top", fontsize=9)
    b.set(title="Lower edge of Fig. 2(b)", xlabel="Column relative to center (px)",
          ylabel="Image row (px)", ylim=(915, 635), xlim=(-35, 35))
    b.legend(loc="upper center", frameon=False, fontsize=9, ncol=2)
    fig.savefig(path.with_name("comparison.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pdf", type=Path, help="Remeasure the embedded mesh instead of reading archived spectra.")
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    run(args.output, args.pdf)
    if args.plot:
        plot(args.output)
