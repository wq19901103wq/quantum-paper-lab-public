"""Quasi-1D Green functions, scattering, EIT and cavity spectra (arXiv:1606.04977v2)."""
import argparse
import csv
import json
import subprocess
import tarfile
import tempfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.signal import find_peaks

import asenjo_quasi_1d_green as old

BASE = old.ROOT / "results/green-spectra-20261226"


def svg_lines(tree):
    """Apply Poppler's path transforms, retaining only polylines."""
    for p in tree.iter():
        if not p.get("stroke") or not p.get("d") or "C" in p.get("d"):
            continue
        a, b, c, d, e, f = map(float, p.get("transform", "matrix(1,0,0,1,0,0)")[7:-1].split(","))
        data = [float(t) for t in p.get("d").split() if t not in ("M", "L", "Z")]
        x, y = np.array(data).reshape(-1, 2).T
        yield p, x*a + y*c + e, x*b + y*d + f


def markers(tree, fig):
    # 'o' glyphs have a baseline offset. Anchor to the printed zero levels.
    for el in tree.iter():
        ref = el.get("{http://www.w3.org/1999/xlink}href")
        if ref not in ("#glyph-0-0", "#glyph-1-0"):
            continue
        x, y = float(el.get("x")), float(el.get("y"))
        if fig == "2":
            shift = ref == "#glyph-0-0"
            yield ("2J" if shift else "2G", round((x-75.5)/2.29)*.01,
                   ((74.31-y)/29.964 if shift else (284.695-y)/19.332))
        elif ref == "#glyph-0-0":
            yield "4J", round((x-79.6)/5.127)*.03, (251.154-y)/12.3196


def extract(source, dest):
    """Read the seven original panels with pdftocairo. Constants are PDF tick coordinates."""
    rows = []
    number = defaultdict(int)
    with tarfile.open(source) as archive, tempfile.TemporaryDirectory() as work:
        pdf = Path(work) / "panel.pdf"
        svg = pdf.with_suffix(".svg")
        for fig in ("1", "2", "3", "4", "EIT", "4b", "5"):
            pdf.write_bytes(archive.extractfile("Fig"+fig+".pdf").read())
            subprocess.run(["pdftocairo", "-svg", pdf, svg], check=True)
            tree = ET.parse(svg)
            if fig in ("2", "4"):
                rows.extend(markers(tree, fig))
                continue
            for p, x, y in svg_lines(tree):
                dashed = p.get("stroke-dasharray", "")
                w = float(p.get("stroke-width"))
                if len(x) < 50 and not (fig == "4b" and w == 2 and dashed):
                    continue
                blue = p.get("stroke").startswith("rgb(16.")
                if fig == "1":
                    tag = "1J" + ("-2" if blue else "0" if "100%" in p.get("stroke") else "-1")
                    x, y = (x-571.641)/15.5203, (207.336-y)/34.5742
                elif fig == "3":
                    trans = y.max() < 300
                    tag = "3T" if trans else "3R"
                    if blue:
                        tag += "regular"
                    elif w == 2:
                        tag += "independent"
                    else:
                        number[tag] += 1
                        tag += str(number[tag])
                    x = (x-(248.633 if trans else 248.535))/6.609375
                    y = ((237.594 if trans else 537.566)-y)/204.566
                elif fig == "EIT":
                    tag = "5EIT"
                    x, y = (x-574.752)/62.568, (990.238-y)/464.035
                elif fig == "4b" and w == 1:
                    tag = "6current" if dashed else "6projection"
                    keep = (x >= 80.438) & (x <= 404.188)
                    x, y = (x[keep]-172.938)/462.5, 10**(1+(128.406-y[keep])/20.168)
                elif fig == "4b":
                    tag = "6" + ("independent" if dashed.startswith("0.5") else "exchange")
                    tag += "1" if blue else "2"
                    x, y = (x-504.316)/52.1205, (222.402-y)/181.195
                else:
                    tag = ("7b" if blue else "7a") + ("narrow" if dashed else "wide")
                    x = (x-(105.801 if blue else 105.793))/(7.0207 if blue else 7.0215)
                    y = ((235.246 if blue else 101.5)-y)/(28.927 if blue else 28.931)
                rows.extend((tag, a, b) for a, b in zip(x, y))
    assert number == {"3T": 10, "3R": 10}
    with dest.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("series", "x", "paper"))
        writer.writerows((tag, "%.10g" % x, "%.10g" % y) for tag, x, y in sorted(rows))


def read_curves(path):
    values = defaultdict(list)
    with path.open() as f:
        for row in csv.DictReader(f):
            values[row["series"]].append((float(row["x"]), float(row["paper"])))
    return {k: np.array(v).T for k, v in values.items()}


def scattering(x, phase):
    """Forward and backward amplitudes at a common origin. Sites are in spatial order."""
    p = np.exp(1j*phase)
    gap = phase[:, None] - phase
    g = .5j * np.exp(1j*(np.tril(gap)+np.tril(gap).T))
    matrix = (x[:, None, None]+.5j)*np.eye(len(p)) + g
    s = np.linalg.solve(matrix, np.broadcast_to(p, matrix.shape[:2]))
    t = 1-.5j*(s @ p.conj())
    r = -.5j*(s @ p)
    product = np.prod((x[:, None]+.5j)/(x[:, None]+.5j+np.linalg.eigvals(g)), axis=1)
    return t, r, product


def cascade(x, phase):
    """Independent check by summing round trips, starting at the last atom."""
    single = -.5j/(x+1j)
    t, r = np.ones_like(single), np.zeros_like(single)
    for a in phase[::-1]:
        back = r*np.exp(-2j*a)
        factor = (1+single)/(1-single*back)
        t = t*factor
        r = single*np.exp(2j*a) + r*(1+single)*factor
    return t, r


def eit(x):
    """Eq. (32) and the coupled optical and spin coherences without division by delta."""
    g = old.waveguide_g(5, .25, .5)
    q = x*(x+.5j)-1
    product = np.prod(q[:, None]/(q[:, None]+x[:, None]*np.linalg.eigvals(g)), axis=1)
    a = np.block([[g+.5j*np.eye(5), np.eye(5)], [np.eye(5), np.zeros((5, 5))]])
    drive = np.r_[np.exp(.5j*np.pi*np.arange(5)), np.zeros(5)]
    s = np.linalg.solve(a+x[:, None, None]*np.eye(10), np.broadcast_to(drive, (len(x), 10)))
    return product, 1-.25j*(s @ drive.conj())


def dispersion(n, spacing, gamma=.5):
    """Coefficients of k_eff*d at Omega_c = Gamma' = 1. Compare (33) with (34)-(35)."""
    g = old.waveguide_g(n, spacing, gamma)
    a, b, c = (np.trace(np.linalg.matrix_power(g, k)) for k in (1, 2, 3))
    trace = -1j*np.array([a, (b+1j*a)/2, (9*a+6j*b+4*c)/12])/n
    if spacing == .5:
        quad, cubic = 2+n*gamma, 9-3*n*gamma-n*n*gamma**2
    elif n % 2:
        quad, cubic = 2+gamma/n, 9-gamma**2-3*gamma/n
    else:
        quad, cubic = 2, 9+2*gamma**2
    return trace, gamma*np.array([.5, 1j*quad/8, cubic/24])


def populations(time, coupled=True, shared=True):
    """Evolution in the symmetric/antisymmetric one-excitation basis."""
    cross = (-3 + (.075j if shared else 0))*np.exp(-2/80) if coupled else 0
    modes = np.exp(1j*time[:, None]*np.array([.325j+cross, .325j-cross]))
    return abs(modes @ np.array([[1, 1], [1, -1]])/2)**2


def cavity(x, kappa, offset, resonant=False):
    """Offset is in units of kappa. Evaluate the full cavity response at each frequency."""
    q2 = kappa*(.25 if resonant else .25+offset**2)
    g = -q2/(x+offset*kappa+.5j*kappa)
    return abs((x+.5j)/(x+.5j+10*g))**2

def sample_disorder(v, folder):
    x = np.linspace(-25, 25, 501)
    independent = abs(old.beer_lambert_t(x, 20, 1, 1))**2
    regular = abs((x+.5j)/(x+10.5j))**2
    samples = np.random.default_rng(7).uniform(0, 2*np.pi, (10, 20))
    geometries = {"regular": [np.pi*np.arange(20)], "one_period": np.sort(samples),
                  "phase": samples, "legacy": np.sort(samples)*3.5}
    data = {"paper": np.array([[np.interp(x, *v[f"3{k}{i}"]) for k in "TR"]
                                for i in range(1, 11)])}
    checks = {}
    for tag, phases in geometries.items():
        rows = []
        err = np.zeros(3)
        for phase in phases:
            t, r, product = scattering(x, phase)
            tc, rc = cascade(x, phase)
            err = np.maximum(err, [max(abs(t-tc)), max(abs(r-rc)), max(abs(t-product))])
            rows.append([abs(t)**2, abs(r)**2])
        checks[tag] = dict(zip(("t_cascade", "r_cascade", "t_product"), err))
        if tag != "regular":
            data[tag] = np.array(rows)
    stats = {}
    with (folder/"disorder.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["ensemble", "delta", "T_mean", "R_mean", "T_std", "R_std",
                         "T_independent", "T_regular"] + [f"{k}{i}" for k in "TR" for i in range(1, 11)])
        for tag, values in data.items():
            mean, std = values.mean(axis=0), values.std(axis=0)
            writer.writerows((tag, *row) for row in zip(x, *mean, *std, independent, regular,
                                                         *values[:, 0], *values[:, 1]))
            rms = lambda y: np.sqrt(np.mean(y**2, axis=-1))
            diff = np.stack([rms(mean-data["paper"].mean(axis=0)),
                             rms(std-data["paper"].std(axis=0))])
            stats[tag] = dict(mean_rmse_TR=diff[0].tolist(), std_rmse_TR=diff[1].tolist(),
                              T_vs_independent=rms(mean[0]-independent), T_vs_regular=rms(mean[0]-regular),
                              spread_TR=rms(std).tolist(), peak_mean_R=max(mean[1]),
                              consistent=bool((diff <= [.05, .10]).all() and rms(std)[1] > rms(std)[0]
                                              and rms(mean[0]-independent) < rms(mean[0]-regular)))
    return checks, stats, (x, data, independent, regular)


def analyze(v, folder):
    comparison, statistics = [], {}

    def compare(tag, x, paper, observed, tol):
        diff = observed-paper
        statistics[tag] = dict(points=len(x), within=int(sum(abs(diff) <= tol)),
                               max_error=max(abs(diff)), tolerance=tol)
        comparison.extend((tag, *row, tol) for row in zip(x, paper, observed, diff))

    fano = []
    for j in (0, -1, -2):
        x, y = v[f"1J{j}"]
        z = abs(old.fano_t13(x, j, 1, 1))**2
        compare(f"1J{j}", x, y, z, .03)
        fano.append(max(abs(z-old.fano_t14(x, j, 1, 1))))
    tridiag, full, absent = [], [], {}
    for tag, scale in (("2J", 29.964), ("2G", 19.332), ("4J", 12.3196)):
        xs, ys = v[tag]
        matched = []
        for x in np.unique(xs):
            y = ys[xs == x]
            if tag == "4J":
                z = np.linalg.eigvalsh(old.pcw_toeplitz(10, x))
                off = np.diag(np.full(9, np.exp(-x)), 1)
                tri = np.sort(old.pcw_tridiag_eigs(10, x))
                tridiag.append(max(abs(np.linalg.eigvalsh(np.eye(10)+off+off.T)-tri)))
                full.append(max(abs(z-tri)))
            else:
                eig = np.linalg.eigvals(old.waveguide_g(5, x))
                z = eig.real if tag == "2J" else 2*eig.imag
            i, k = linear_sum_assignment(abs(y[:, None]-z))
            if len(k) < len(z):
                absent[str(x)] = len(z)-len(k)
            matched.extend((x, a, b) for a, b in zip(y[i], z[k]))
        compare(tag, *np.array(matched).T, 2.7/scale)
    for tag in ("3Tregular", "3Rregular", "3Tindependent"):
        x, y = v[tag]
        z = {"3Tregular": (x+.5j)/(x+10.5j), "3Rregular": -10j/(x+10.5j),
             "3Tindependent": old.beer_lambert_t(x, 20, 1, 1)}[tag]
        compare(tag, x, y, abs(z)**2, .01)
    checks, stats, samples = sample_disorder(v, folder)
    x, y = v["5EIT"]
    trans, direct = eit(x)
    compare("5EIT", x, y, abs(trans)**2, .01)
    dispersion_err = max(max(abs(a-b)) for a, b in (dispersion(n, d) for n in range(2, 11)
                                                    for d in (.25, .5)))
    for scenario in ("exchange", "independent"):
        for i in (1, 2):
            tag = "6"+scenario+str(i)
            x, y = v[tag]
            z = populations(x, scenario == "exchange")[:, i-1]
            compare(tag, x, y, z, .015)
            if tag == "6independent1":
                # Post-hoc diagnostic only: half the guided contribution in the population rate.
                compare(tag+"_half_guided", x, y, np.exp(-.575*x), .015)
            if scenario == "exchange":
                compare(tag+"_local_loss", x, y, populations(x, shared=False)[:, i-1], .015)
    time, pop = v["6exchange2"]
    simulated = populations(time)[:, 1]
    ratios = {}
    for series in ("6current", "6projection"):
        x, y = v[series]
        ratios[series] = {str(d): float(np.interp(d, x, y)) for d in (.02, .06, .5)}
    peaks = {}
    for label, offset in (("a", 0), ("b", 1)):
        for width, kappa in (("wide", 1000), ("narrow", .2)):
            tag = "7"+label+width
            x, y = v[tag]
            for fixed in (False, True):
                z = cavity(x, kappa, offset, fixed)
                curve = tag+("_resonant" if fixed else "")
                compare(curve, x, y, z, .04)
                if width == "narrow":
                    peaks[curve] = {key: [[x[i], a[i]] for i in find_peaks(a, prominence=.1)[0]]
                                    for key, a in (("paper", y), ("observed", z))}
    with (folder/"curves.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["series", "x", "paper", "observed", "difference", "tolerance"])
        writer.writerows(comparison)
    metrics = dict(curves=statistics, fano_error=max(fano),
                   half_wavelength=sorted(2*np.linalg.eigvals(old.waveguide_g(5, .5)).imag),
                   infinite_range=np.linalg.eigvalsh(old.pcw_toeplitz(10, 0)).tolist(),
                   missing_markers=absent, tridiagonal_error=max(tridiag),
                   nearest_vs_full_at_0_and_2_97=[full[0], full[-1]],
                   amplitude_errors=checks, random=stats, eit_error=max(abs(trans-direct)),
                   center_transmission=[abs(a[0])**2 for a in eit(np.array([0.]))],
                   dispersion_error=dispersion_err, exchange_peak=dict(
                       paper=[time[pop.argmax()], max(pop)], observed=[time[simulated.argmax()], max(simulated)]),
                   ratio_readings_only=ratios, cavity_peaks=peaks)
    return metrics, comparison, samples

def plot_results(dest, rows, samples):
    import matplotlib.pyplot as plt
    fig, panel = plt.subplots(2, 3, figsize=(13.8, 7.3), layout="constrained")
    navy, orange, green, ink = "#175786", "#cf501e", "#097d6a", "#202736"
    x, data, independent, regular = samples
    for i, ax in enumerate(panel[0, :2]):
        for tag, label, color in zip(("paper", "one_period", "phase"),
                                     ("Paper", "One wavelength", "Phases in site order"), (ink, orange, green)):
            a = data[tag][:, i]
            ax.plot(x, a.mean(0), label=label, c=color, lw=1.8)
            ax.fill_between(x, a.mean(0)-a.std(0), a.mean(0)+a.std(0), alpha=.10, color=color)
        if i == 0:
            ax.plot(x, independent, color=navy, ls="--", lw=1.3, label="Independent")
        ax.set(title=("3a   Transmission", "3b   Reflection")[i], xlabel="Detuning / Γ′",
               ylabel=("T", "R")[i], xlim=(-25, 25), ylim=(-.015, 1.05 if not i else .70))
    def show(ax, tag, color, name):
        x, y, z = np.array([r[1:4] for r in rows if r[0] == tag]).T
        ax.plot(x, z, c=color, label=name)
        s = slice(None, None, max(1, len(x)//55))
        ax.scatter(x[s], y[s], s=10, edgecolor=ink, facecolor="none", lw=.6, zorder=4)
    ax = panel[0, 2]
    show(ax, "5EIT", navy, "Three-level chain")
    ax.set(title="5b   Transparency", xlabel="Detuning / Γ′", ylabel="T", xlim=(-6, 6))
    ax = panel[1, 0]
    for tag, color, name in (("6exchange1", navy, "Atom 1"), ("6exchange2", orange, "Atom 2"),
                             ("6independent1", green, "Uncoupled 1")):
        show(ax, tag, color, name)
    ax.set(title="6b   Excitation exchange", xlabel="Time × Γ₀", ylabel="Population", xlim=(0, 6))
    for letter, ax in zip("ab", panel[1, 1:]):
        show(ax, "7"+letter+"wide_resonant", navy, "Broad cavity")
        show(ax, "7"+letter+"narrow_resonant", orange, "Narrow cavity")
        ax.set(title="7"+letter+"   "+("Resonant" if letter == "a" else "Detuned")+" cavity",
               xlabel="Detuning / Γ′", ylabel="T / T₀", xlim=(-10, 10))
    for ax in panel.flat:
        ax.legend(frameon=False, fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=.14)
    fig.suptitle("Quasi-1D light scattering    |    Bands: ±1 SD over 10 arrays    ·    Open circles: paper samples",
                 fontsize=14, color=ink)
    fig.savefig(dest, dpi=135)
    plt.close(fig)


def run(output, source=None, plot=False):
    output.parent.mkdir(exist_ok=True, parents=True)
    vertices = BASE/"vertices.csv"
    if source:
        vertices = output.parent/"vertices.csv"
        extract(source, vertices)
    v = read_curves(vertices)
    metrics, rows, samples = analyze(v, output.parent)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
    if plot:
        plot_results(output.with_name("comparison.png"), rows, samples)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Original arXiv v2 source archive")
    parser.add_argument("--output", type=Path, default=BASE/"metrics.json")
    parser.add_argument("--plot", action="store_true")
    options = parser.parse_args()
    run(options.output, options.source, options.plot)
