"""Recalculate Peters et al., arXiv:2606.30765v1 Fig. 6, at the plotted transverse slice."""
import argparse
import hashlib
import importlib.util
import json
import platform
import re
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
from importlib.metadata import version
from pathlib import Path
from unittest.mock import patch

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml
from scipy.interpolate import interp1d

CONFIG_VERSIONS = {
    "41a7500f38554d8daf4ebb5e070d52b95a9341b89b25117d3b5e1387f177d0b7":
        "3a8945ca5f5a372594f2c5f412664e9cde1b9b28",
    "7728067b6f4f21f907b64216231eefc3c799e9379da78346e2fbfb855e64efbc":
        "ad938ca8c7643891f7e21e0e93caba17471b89c9",
}
TRANSMISSION_TOL = 1e-5


def matching_source(inputs):
    # Both releases use identical generators and CSVs, with distinct params.yaml.
    commit = CONFIG_VERSIONS.get(inputs.get("scripts/params.yaml"))
    original = Path(__file__).resolve().parents[1]/"results/peters-calibration-20261211/run.json"
    expected = json.loads(original.read_text())["input_sha256"]
    if commit and inputs == {**expected, "scripts/params.yaml": inputs["scripts/params.yaml"]}:
        return "https://github.com/math2peters/deep_RL_cavity_feedback_cooling/tree/" + commit
    return None


def load_generator(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_printed_curves(pdf):
    """Use the labelled major grid lines in v1 p.10, in the blue paths' coordinates."""
    with tempfile.TemporaryDirectory() as scratch:
        svg = Path(scratch) / "page.svg"
        subprocess.run(["pdftocairo", "-f", "10", "-l", "10", "-svg", str(pdf), str(svg)], check=True)
        paths = list(ET.parse(svg).iter("{http://www.w3.org/2000/svg}path"))

    def vertices(path):
        return np.array(re.findall(r"[ML]\s+([-\d.]+)\s+([-\d.]+)", path.get("d", "")), dtype=float)

    curves = [p for p in paths if p.get("stroke", "").startswith("rgb(0%, 44.7")
              and p.get("d", "").count("L") > 10]
    if len(curves) != 2:
        raise ValueError("Expected two vector transmission curves on v1 page 10")
    curves.sort(key=lambda p: vertices(p)[0, 0])
    result = []
    for path, nx, ny, dx, dy in zip(curves, (4, 5), (6, 4), (500, 50), (.2, .1)):
        points = vertices(path)
        left, right = points[[0, -1], 0]
        ticks_x, ticks_y = [], []
        for grid in paths:
            if not grid.get("stroke-dasharray") or grid.get("transform") != path.get("transform"):
                continue
            a, b = vertices(grid)
            if a[0] == b[0] and left - .01 <= a[0] <= right + .01:
                ticks_x.append(a[0])
            if a[1] == b[1] and a[0] < left and b[0] > right:
                ticks_y.append(a[1])
        if len(ticks_x) != nx or len(ticks_y) != ny:
            raise ValueError("Vector grid did not match the labelled axes")
        x = np.polyval(np.polyfit(sorted(ticks_x), dx * np.arange(nx), 1), points[:, 0])
        y = np.polyval(np.polyfit(sorted(ticks_y), dy * np.arange(ny), 1), points[:, 1])
        result.append((x, y))
    return result


def thermal_curve(module, temperatures):
    np.random.seed(0)
    return np.array([module.calculate_average_transmission(0.0, t * 1e-6) for t in temperatures])


def infer(x, y, observed, se, *, thermal=False):
    if not np.all(np.diff(y) > 0):
        raise ValueError("Expected a single monotone calibration branch")
    limits = np.clip([observed - se, observed, observed + se], 0, 1)
    if thermal:
        limits = np.maximum(limits, y[0])
    lo, center, hi = interp1d(y, x, bounds_error=False, fill_value="extrapolate")(limits)
    return dict(transmission=observed, transmission_se=se, value_uK=center, lower_error_uK=center-lo,
                upper_error_uK=hi-center, mean_error_uK=(hi-lo)/2)


def compare(x, simulated, reference, pdf_points, estimate, printed):
    grid, archived = reference
    px, py = pdf_points
    if not (len(px) == len(x) and len(x) == len(grid)
            and np.allclose(x, grid, rtol=0, atol=1e-9)
            and max(abs(x - px)) < .5 * min(np.diff(x))):
        raise ValueError("Simulation, archive and PDF vertices do not share the same grid")
    delta = simulated - archived
    rounded = [round(estimate["value_uK"]), round(estimate["mean_error_uK"])]
    return dict(points=len(x), inversion=estimate, paper_legend_uK=printed, rounded_uK=rounded,
                rounded_delta_uK=[a-b for a, b in zip(rounded, printed)],
                max_abs_archive_delta=float(max(abs(delta))),
                max_abs_pdf_vertex_delta=float(max(abs(simulated-py))),
                max_abs_pdf_x_delta_uK=float(max(abs(x-px))),
                passed=bool(np.all(abs(delta) <= TRANSMISSION_TOL) and rounded == printed),
                rows=[dict(x_uK=t, simulated=s, author=a, delta=d, pdf_x_uK=u,
                           pdf_transmission=v, delta_pdf_vertex=s-v)
                      for t, s, a, d, u, v in zip(x, simulated, archived, delta, px, py)])


def plot(panels, destination):
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.9), constrained_layout=True)
    for ax, (name, p), title, xlabel in zip(axes, panels.items(),
            ["(a) Before feedback", "(b) After cooling"],
            [r"Axial energy $E_z/k_B$ ($\mu$K)", r"Effective axial temperature $T_z$ ($\mu$K)"]):
        rows = pd.DataFrame(p["rows"])
        ax.plot(rows.x_uK, rows.simulated, color="#096186", linewidth=2, label="Recalculated curve")
        ax.plot(rows.pdf_x_uK, rows.pdf_transmission, "o", markeredgewidth=.8, ms=3,
                mfc="none", mec="#232933", label="Paper PDF vertices")
        e = p["inversion"]
        lo, hi = e["lower_error_uK"], e["upper_error_uK"]
        if name == "initial":
            lo = hi = e["mean_error_uK"]
        ax.errorbar(e["value_uK"], e["transmission"], xerr=[[lo], [hi]], yerr=e["transmission_se"],
                    fmt="o", color="#be4c20", capsize=3, label="Measured input + inversion")
        ax.set(xlabel=xlabel, ylabel="Normalized transmission", title=title,
               ylim=(0, 1.05 if name == "initial" else .35))
        ax.grid(alpha=.2)
        ax.legend(loc="lower right", fontsize=8)
    fig.savefig(destination, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "paper-pdf", "output"):
        parser.add_argument("--" + arg, type=Path, required=True)
    args = parser.parse_args()
    start = time.monotonic()
    src = args.source
    gen = src / "data/source_data_fig6"
    fixed = load_generator(gen / "generate_fixed_energy_transmission_calibration.py")
    thermal = load_generator(gen / "generate_thermal_transmission_calibration.py")
    cfg = yaml.safe_load((src / "scripts/params.yaml").read_text())["fig6"]
    if fixed.Delta_c != 0 or thermal.Delta_c != 0:
        raise ValueError("This run uses the on-resonance empty-cavity normalization of one")
    energies = np.linspace(0, .9 * fixed.U0, 51)
    ex = energies / fixed.kB * 1e6
    tx = np.linspace(0, 200, 50)
    ey = np.array([fixed.simulate_transmission_2d(0., e) for e in energies])
    ty = thermal_curve(thermal, tx)
    initial = cfg["initial_spcm_counts"] / cfg["initial_empty_cavity"]
    se = initial * np.hypot(cfg["initial_spcm_err"] / cfg["initial_spcm_counts"],
                            cfg["initial_empty_err"] / cfg["initial_empty_cavity"])
    before = infer(ex, ey, initial, se)
    after = infer(tx, ty, cfg["final_transmission"], cfg["final_transmission_err"], thermal=True)

    # Evaluate references only after both curves and their inversions have been calculated.
    energy_archive = pd.read_csv(src / cfg["energy_csv"]).query("E_y == 0").sort_values("E_z_uK")
    thermal_archive = pd.read_csv(src / cfg["temperature_csv"]).query("T_y_uK == 0").sort_values("T_z_uK")
    pdf_a, pdf_b = read_printed_curves(args.paper_pdf)
    panels = dict(initial=compare(ex, ey, (energy_archive.E_z_uK, energy_archive.Transmission),
                                  pdf_a, before, [429, 48]),
                  final=compare(tx, ty, (thermal_archive.T_z_uK, thermal_archive.Transmission),
                                pdf_b, after, [45, 10]))

    # Same random positions at every temperature; change only the readout photon number.
    with patch.object(thermal, "photon_number", fixed.photon_number):
        altered = thermal_curve(thermal, tx)
        single_change = infer(tx, altered, after["transmission"], after["transmission_se"], thermal=True)
    diagnostic = dict(official_origin_fixed=ey[0], official_origin_thermal=ty[0],
                      altered_origin_thermal=altered[0], initial_probe_photons=fixed.photon_number,
                      final_probe_photons=thermal.photon_number, altered_inversion=single_change,
                      delta_final_uK=single_change["value_uK"]-after["value_uK"])
    passed = all(p["passed"] for p in panels.values())
    out = args.output
    out.mkdir(parents=True, exist_ok=True)

    def write(name, data):
        (out / name).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")

    write("metrics.json", dict(passed=passed, max_allowed_abs_archive_delta=TRANSMISSION_TOL,
                               panels=panels, same_sample_probe_change=diagnostic))
    plot(panels, out / "comparison.png")
    inputs = [gen / f"generate_{kind}_transmission_calibration.py" for kind in ("fixed_energy", "thermal")]
    inputs.extend([src / cfg["energy_csv"], src / cfg["temperature_csv"], src / "scripts/params.yaml",
                   src / "scripts/reproduce_fig6.py"])
    hashes = {str(p.relative_to(src)): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    write("run.json", dict(status="passed" if passed else "failed", paper_reproduced=False,
          scope="arXiv v1 Fig. 6(a,b); revised repository Fig. 5. Calibration with published measured inputs.",
          criterion="All 101 transmission differences vs author data <= 1e-5 in absolute value; both centers and both 1-sigma errors round to the printed integers.",
          author_source=matching_source(hashes),
          paper_url="https://arxiv.org/pdf/2606.30765v1#page=10",
          paper_sha256=hashlib.sha256(args.paper_pdf.read_bytes()).hexdigest(),
          input_sha256=hashes,
          command='python peters_transmission_calibration.py --source "$AUTHOR_REPO" --paper-pdf "$V1_PDF" --output "$OUT"',
          budget=dict(transverse_slice=0, fixed_grid=51, fixed_periods=50, times_per_period=1000,
                      thermal_grid=50, samples_per_temperature=100000, numpy_seed=0),
          python=platform.python_version(), packages={n:version(n) for n in
                      ("numpy", "scipy", "pandas", "matplotlib", "pyyaml", "pyparsing")},
          elapsed_seconds=round(time.monotonic()-start, 3), artifacts=["metrics.json", "comparison.png"]))
    print({k: (p["rounded_uK"], p["max_abs_archive_delta"]) for k, p in panels.items()}, flush=True)
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
