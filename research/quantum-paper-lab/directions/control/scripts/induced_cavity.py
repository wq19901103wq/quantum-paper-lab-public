"""Douglas et al. (arXiv:1312.2435v3): localized photons, interactions and published FDTD points."""
import argparse
import csv
import json
import math
from pathlib import Path
import subprocess
import tarfile
import tempfile
import xml.etree.ElementTree as ET
from collections import defaultdict

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import gamma

import douglas_photonic_crystal as old

BASE = old.ROOT/"results/induced-cavity-20261226"
DETUNINGS = (400, 800, 1300, 2800)
BETA = 4.75e-7
ALPHA = 10.6
EDGE = 333000.0  # GHz, all angular frequencies divided by 2 pi
CELL = 12.2
GAMMA = (5., 4.56)  # MHz, main-text estimate and Cs D1 reference


def paths(root):
    for p in root.iter():
        if not p.get("stroke"):
            continue
        a, b, c, d, e, f = map(float, p.get("transform", "matrix(1,0,0,1,0,0)")[7:-1].split(","))
        data = [float(t) for t in p.get("d").split() if t not in ("M", "L", "C", "Z")]
        x, y = np.array(data).reshape(-1, 2).T
        color = tuple(round(float(v.rstrip("%"))) for v in p.get("stroke")[4:-1].split(","))
        yield float(p.get("stroke-width")), color, x*a+y*c+e, x*b+y*d+f


def extract(source, dest):
    """Use tick spacings and translations of individual PDF form objects, excluding clipped vertices."""
    rows = []
    colors = dict(zip([(0, 0, 0), (100, 0, 0), (0, 0, 100), (100, 0, 100)], DETUNINGS))
    with tarfile.open(source) as archive, tempfile.TemporaryDirectory() as temp:
        pdf = Path(temp)/"panel.pdf"
        svg = pdf.with_suffix(".svg")
        for fig in ("Figure2", "Figure3", "Figure4", "Suppfig"):
            pdf.write_bytes(archive.extractfile(fig+".pdf").read())
            subprocess.run(["pdftocairo", "-svg", pdf, svg], check=True)
            for w, color, x, y in paths(ET.parse(svg)):
                if fig == "Figure2" and w == 1.5:
                    if color[0] or color[1]:
                        tag = "2d_Pp" if color[0] else "2d_Pe"
                        mask = x <= 95.001
                        u, v = (x[mask]-.293)/4.73535-10, (52.512-y[mask])/52.035
                    elif x.max() > 100:
                        mask = x <= 94.88
                        tag, u, v = "2b_delta", (x[mask]-.281)/4.7299-10, (52.633-y[mask])/4.7301
                    else:
                        tag, u, v = "2e_length", (x-8.898)/.8586, 10**(2+(50.559-y)/26.016)
                elif fig == "Figure3" and w == .779025:
                    mask = (x >= .547) & (x <= 188.825)
                    tag, u, v = "3a_band", .5+(x[mask]-94.684)/4706.925, 330+(126.75-y[mask])/12.6187
                elif fig == "Figure3" and w in (.787231, .17494, .26241, .699761):
                    # The inset uses a different origin and aspect ratio.
                    inset = w in (.17494, .699761) or (w == .787231 and x.max() < 90)
                    if w == .787231:
                        tag = ("3i_line_" if inset else "3b_line_")+str(colors[color])
                    else:
                        tag = ("3i_other" if w == .699761 else
                               ("3i_fdtd_" if inset else "3b_fdtd_")+str(colors[color]))
                        x = np.array([.5*(min(x)+max(x))])
                        y = np.array([.5*(min(y)+max(y))])
                    if inset:
                        u, v = (x-1.539)/1.52382, (62.871-y)/31.0705
                    else:
                        u, v = (x-3.625)/3.30726, (144.504-y)/72.094
                    if w != .787231:
                        assert max(abs(u-u.round())) < .07
                        u = u.round()
                elif fig == "Figure4" and w == 1.921645:
                    tag = "4b_law" if color[2] else "4b_error"
                    mask = (y >= .011) & (y <= 66.728)
                    u, v = (x[mask]-.941)/1.80782, (60.66-y[mask])/60.648
                elif fig == "Suppfig" and w == 3.119123:
                    mask = (y >= .765) & (y <= 108.661)
                    tag, u = "S5", 10**(-4+(x[mask]-.223)/55.3085)
                    v = (108.66-y[mask])/.15414
                else:
                    continue
                rows.extend(zip([tag]*len(u), u, v))
    with dest.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("series", "x", "paper"))
        writer.writerows((k, "%.10g" % x, "%.10g" % y) for k, x, y in sorted(rows))


def read_vertices(path):
    grouped = defaultdict(list)
    with path.open() as f:
        for row in csv.DictReader(f):
            grouped[row["series"]].append((float(row["x"]), float(row["paper"])))
    return {key: np.array(values).T for key, values in grouped.items()}

def bound(x):
    """Detuning, atomic population and length in lattice cells (Fig. 2 and SI)."""
    delta = np.array([old.bound_state_delta(v) for v in x])
    pe = 1/(1+delta**-1.5)
    length = np.sqrt(ALPHA/(BETA*delta))/np.pi
    return delta, pe, length


def coupling(r, detuning, linewidth=5.):
    """Eq. (4), absolute value at equivalent sites with the Bloch factor in g_cell."""
    length = np.sqrt(ALPHA*EDGE/detuning)/np.pi
    return CELL**2/(2*detuning*length*linewidth*1e-3)*np.exp(-r/length)


def spectral_envelope(length, n=65536, box=2048):
    """Resolve the quadratic-band propagator in discrete Fourier modes."""
    k = np.fft.fftfreq(n, d=box/n)*2*np.pi
    # (Delta-H_ph)^-1 in the Fourier basis, in units of Delta.
    return np.fft.ifft(1/(1+(length*k)**2)).real[::n//box]*2*length*n/box


def power(x):
    return .5480*np.exp(-.2916*x)+.5684*np.exp(-.0089*x)


def localized(eps, upper=False):
    ratio = 2.
    phi = np.arcsin(2*np.sqrt(ratio)/(1+ratio))
    if upper:
        phi = np.pi-phi
    variance = 4*phi**2*(2*(ratio**2+1)*(ratio-1)**2/(ratio*(ratio+1)**2)
                         +ratio*(ratio-1)**2/(ratio**2-ratio+1)**2)*eps**2
    return 2*gamma(1/6)/(6**(1/3)*np.sqrt(np.pi))*variance**(-1/3)


def losses():
    """Minimize the leading dispersive loss at fixed L, varying curvature with detuning."""
    kappa = EDGE/2e5
    radiative = .005
    out = []
    for length in (1, 10, 100, 200):
        g2 = 10**2/length
        def loss(dc):
            return np.pi*dc/(2*g2)*(radiative+kappa*g2/dc**2)
        optimum = minimize_scalar(loss, bounds=(1e-3, 1e4), method="bounded")
        c = g2/(kappa*radiative)
        out.append(dict(wavelengths=length, C_rounded=1e4/length, C_inputs=c,
                        loss_minimum=optimum.fun, prediction=np.pi/np.sqrt(c),
                        scale_error=abs(c-(100/(kappa*radiative))/length),
                        optimum_GHz=optimum.x, photon_fraction_estimate=g2/optimum.x**2))
    return out

def raman_check():
    """Compare S15 on a pair of atoms with the XY and XX interaction terms."""
    lower = np.array([[0., 1.], [0., 0.]])
    sx, sy = (lower+lower.T)/2, (lower-lower.T)/(2j)
    def pair(op):
        return np.kron(op.T, op)+np.kron(op, op.T)
    xy = 2*(np.kron(sx, sx)+np.kron(sy, sy))
    xx = 8*np.kron(sx, sx)
    # Test the dimensionless Raman prefactor at fixed effective band detuning.
    weights = np.array([.01, .05, .1])**2
    return dict(xy_error=np.max(abs(pair(lower)-xy)), xx_error=np.max(abs(pair(lower+lower.T)-xx)),
                weights=weights.tolist(), relative_cooperativity=(np.sqrt(weights)**2/weights).tolist())

def design_checks():
    """Post-hoc length estimates. Compare two wavelength conventions at fixed Q."""
    kappa, radiative, g_ref = EDGE/2e5, .005, 10.
    result = {}
    # delta_c = 2 Delta = g(L)*sqrt(kappa/gamma), L/a = sqrt(alpha*edge/Delta)/pi.
    for name, cells in (("free_space", 299792458/(EDGE*371.)), ("bloch", 2.)):
        rows = []
        for alpha in (10., 1.):
            length = (2*alpha*EDGE/((np.pi*cells)**2*g_ref*np.sqrt(kappa/radiative)))**(2/3)
            rows.append(dict(alpha=alpha, cells_per_wavelength=cells, wavelengths=length,
                             C=g_ref**2/(length*kappa*radiative)))
        result[name] = rows
    # Fourier transform of the bound photon c_k, measured in units of its pole width.
    from scipy.integrate import quad
    cloud = []
    for r in (.5, 1., 2., 4.):
        value = 2/np.pi*quad(lambda k: 1/(1+k*k), 0., np.inf, weight="cos", wvar=r,
                             epsabs=1e-12)[0]
        cloud.append(dict(z_over_L=r, transformed=value, difference=value-np.exp(-r)))
    result["envelope"] = cloud
    return result

def interaction_comparison(v, directory, compare):
    x, y = v["3a_band"]
    near = abs(x-.5) <= .005
    slope = np.polyfit((2*x[near]-1)**2, y[near], 1)[0]
    curvature = -slope/y.max()
    band = dict(top_THz=max(y), curvature=curvature, near_vertices=int(sum(near)),
                max_near_error_THz=max(abs(y[near]-EDGE*.001*(1-ALPHA*(2*x[near]-1)**2))))
    other_x, other = v["3i_other"]
    fdtd, modes, scale = {}, {}, []
    with (directory/"fdtd.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["detuning_GHz", "r_over_a", "paper_raw", "paper_corrected", "paper_other",
                         "raw_minus_other", "paper_line", "model_5MHz", "model_4.56MHz"])
        for det in DETUNINGS:
            label = str(det)
            for prefix, tol in (("3b", .012), ("3i", .026)):
                key = prefix+"_line_"+label
                x, y = v[key]
                for lw in GAMMA:
                    z = coupling(x, det, lw)
                    compare(key+f"_{lw}", x, y, z, tol)
                compare(key+"_shape", x, y/y[0], z/z[0], tol)
                if prefix == "3b":
                    scale.extend(zip(z, y))
            length = np.sqrt(ALPHA*EDGE/det)/np.pi
            dist = np.arange(1, 56)
            shape = spectral_envelope(length)
            modes[label] = dict(length=length, zero_error=abs(shape[0]-1),
                                max_shape_error=max(abs(shape[dist]-np.exp(-dist/length))),
                                grid_shift=max(abs(shape[dist]-spectral_envelope(length, 131072)[dist])))
            r, raw = v["3b_fdtd_"+label]
            ri, corrected = v["3i_fdtd_"+label]
            assert np.array_equal(r, ri) and np.array_equal(r, other_x) and len(r) == 15
            line = np.interp(r, *v["3b_line_"+label])
            models = [coupling(r, det, lw) for lw in GAMMA]
            writer.writerows((det, *row) for row in zip(r, raw, corrected, other, raw-other, line, *models))
            compare("3i_reconstructed_"+label, r, corrected, raw-other, .06)
            fdtd[label] = {}
            for tag, reference in zip(("paper_line", "5MHz", "4.56MHz"), (line, *models)):
                def rms(mask, data):
                    return np.sqrt(np.mean((data[mask]-reference[mask])**2))
                fdtd[label][tag] = {name: [rms(mask, a) for a in (raw, corrected)]
                                     for name, mask in (("short", r <= 15), ("long", r > 15), ("all", r >= 0))}
    model, paper = np.array(scale).T
    factor = np.dot(model, paper)/np.dot(model, model)
    diagnostic = dict(scale_for_4_56=factor, effective_cell_GHz=CELL*np.sqrt(factor),
                      effective_width_MHz=4.56/factor, max_after_scale=max(abs(model*factor-paper)),
                      within_after_scale=int(sum(abs(model*factor-paper) <= .012)))
    result = dict(band=band, modes=modes, rms_raw_then_corrected=fdtd, posthoc_only=diagnostic)
    result["cell_GHz_from_beta"] = EDGE*np.sqrt(4*np.sqrt(ALPHA)*BETA**1.5/np.pi)
    return result


def analyze(v, directory):
    curves, stats = [], {}

    def compare(tag, x, paper, result, tolerance, log=False):
        diff = result-paper
        err = abs(np.log10(result/paper)) if log else abs(diff)
        stats[tag] = dict(points=len(x), within=int(sum(err <= tolerance)),
                          max_error=max(err), tolerance=tolerance, log10=log)
        curves.extend((tag, *row) for row in zip(x, paper, result, diff, err))

    for key, points in (("2b_delta", 4.7301), ("2d_Pe", 52.035), ("2d_Pp", 52.035), ("2e_length", 26.016)):
        x, y = v[key]
        delta, pe, length = bound(x)
        z = {"2b_delta": delta, "2d_Pe": pe, "2d_Pp": 1-pe, "2e_length": length}[key]
        compare(key, x, y, z, .85/points, log=key == "2e_length")
    peaks = []
    for drive in (-5., -1., 0., 1., 5., 10.):
        delta, pe, length = bound(np.array([drive]))
        legacy = old.cavity_params(drive)
        peaks.append(dict(detuning=drive, pole=delta[0], pe=pe[0], length=length[0],
                          old_pe=legacy["P_e"], old_length=legacy["L_a"],
                          integral_relative=abs(old.momentum_space_bound_state(drive)/delta[0]-1)))
    interactions = interaction_comparison(v, directory, compare)
    for k in ("4b_law", "4b_error"):
        x, y = v[k]
        compare(k, x, y, power(x)-(x**(-.25) if k == "4b_error" else 0), .02)
    r = np.arange(1., 51)
    compare("4b_sites", r, r**(-.25), power(r), .03)
    laser = .2*(np.array([.2916, .0089])/np.pi)**2
    s, length = v["S5"]
    compare("S5_lower", s, length, localized(s), 11)
    compare("S5_upper_posthoc", s, length, localized(s, True), 11)
    with (directory/"curves.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["series", "x", "paper", "observed", "difference", "abs_error_for_test"])
        writer.writerows(curves)
    return dict(curves=stats, bound=peaks, interactions=interactions,
                posthoc_design=design_checks(), raman=raman_check(), laser_detuning=laser.tolist(), laser_rates_from_caption=(np.pi*np.sqrt(
                    np.array([1.723e-3, 1.612e-6])/.2)).tolist(), losses=losses(),
                localization_1e_3=dict(lower=localized(.001), upper=localized(.001, True)))

def plot_results(path, v):
    import matplotlib.pyplot as plt
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 9})
    fig, ax = plt.subplots(2, 3, figsize=(13, 7), layout="constrained")
    blue, red, dark = "#1369a5", "#c14c22", "#202938"
    def marks(a, tag, step, color=dark):
        x, y = v[tag]
        a.scatter(x[::step], y[::step], s=13, lw=.7, edgecolor=color, facecolor="none", zorder=3)
    a = ax[0, 0]
    x = np.linspace(-10, 10, 401)
    p = bound(x)[1]
    for name, values, color in (("Pe", p, blue), ("Pp", 1-p, red)):
        a.plot(x, values, color=color, label=name)
        marks(a, "2d_"+name, 60)
    a.set(title="2d   Bound-state populations", xlabel="Δ / β", ylabel="Population")
    a.legend(frameon=False)
    a = ax[1, 0]
    x = np.linspace(-10, 100, 601)
    a.semilogy(x, bound(x)[2], color=blue)
    marks(a, "2e_length", 175)
    a.set(title="2e   Cavity length", xlabel="Δ / β", ylabel="L / a")
    r = np.linspace(0, 55, 501)
    for a, det in zip(ax[:, 1:].flat, DETUNINGS):
        x, y = v[f"3b_line_{det}"]
        a.plot(x, y, color=dark, label="Paper line")
        a.plot(r, coupling(r, det), color=red, label="Model, 5 MHz")
        a.plot(r, coupling(r, det, 4.56), color=blue, linestyle="--", label="Model, 4.56 MHz")
        a.scatter(*v[f"3b_fdtd_{det}"], s=17, color=dark, label="Paper FDTD", zorder=3)
        a.scatter(*v[f"3i_fdtd_{det}"], s=19, facecolor="white", edgecolor=dark,
                  label="Paper, corrected", zorder=3)
        a.set(title=f"3b   Detuning {det} GHz", xlabel="Separation / a", ylabel="|U| / γ₀")
    ax[0, 2].legend(frameon=False, fontsize=8)
    for a in ax.flat:
        a.grid(alpha=.15)
    fig.suptitle("Atom-induced cavities    |    Left: circles from Fig. 2    ·    Right: absolute couplings, no rescaling",
                 fontsize=14, color=dark)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def run(output, source=None, plot=False):
    output.parent.mkdir(exist_ok=True, parents=True)
    points = BASE/"vertices.csv"
    if source:
        points = output.with_name("vertices.csv")
        extract(source, points)
    v = read_vertices(points)
    m = analyze(v, output.parent)
    output.write_text(json.dumps(m, indent=2, allow_nan=False)+"\n")
    if plot:
        plot_results(output.with_name("comparison.png"), v)
    return m


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=BASE/"metrics.json")
    parser.add_argument("--source", type=Path, help="arXiv v3 source archive")
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    run(args.output, args.source, args.plot)
