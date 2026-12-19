"""Finite optical modes for the static branches of Duan, Wang & Kimble Fig. 3."""
import argparse
import csv
import json
from math import comb, pi, sqrt
from pathlib import Path

import numpy as np
from scipy.fft import irfft, next_fast_len, rfft
from scipy.linalg import expm
from scipy.signal import fftconvolve, lfilter

from neutral_figure import calibrate, reference, save_csv

OLD = Path(__file__).resolve().parents[1]/"results/neutral-gates-20261214"
BANDS = (8, 16, 32, 64)
MODELS = {"printed": 1., "half": .5}


class Field:
    """Uniform Fourier modes. Only their normalised sum interacts with the cavity."""
    def __init__(self, T, band, dt, period=64):
        m = round(T/dt)
        self.h = T/m
        self.dw = 2*pi/(period*T)
        self.count = 2*int(band/self.dw)+1
        self.rate = sqrt(self.count*self.dw/(2*pi))
        # Overlap between the bright vectors at time steps separated by l.
        l = np.arange(m)
        phase = self.dw*self.h*l/(2*pi)
        kernel = np.sinc(self.count*phase)/np.sinc(phase)
        f = np.exp(-((self.h*(l+.5)-T/2)/(T/5))**2)
        pulse = fftconvolve(f, np.r_[kernel[:0:-1], kernel], mode="valid")
        self.incident = pulse/sqrt(np.sum(f*pulse))
        # Extract causal coefficients by FFT on a circle inside the unit disk.
        # The first wrapped copy is damped by at least exp(-36).
        size = next_fast_len(6*m, real=True)
        self.weight = np.exp(-6*l/m)
        self.z = np.exp(-6/m - 2j*pi*np.arange(size//2+1)/size)
        kernel[0] = 0.
        self.memory = rfft(kernel*self.weight, size)
        self.drive = rfft(self.incident*self.weight, size)
        self.size = size

    def branch(self, coupling, decay):
        """Strang step in the basis (cavity, collective excitation, bright mode)."""
        u = expm(self.h*np.array([[0., -coupling, -self.rate],
                                  [coupling, -decay, 0.], [self.rate, 0., 0.]]))
        a, b, c = u[:2, :2], u[:2, 2], u[2, :2]
        # X = z (I-zA)^(-1) b B before each interaction.
        # Delta B = c X + (u33-1) B. Feed past increments back via the mode sum.
        tr, det = np.trace(a), np.linalg.det(a)
        d = a@b-tr*b
        z = self.z
        den = 1-z*(tr-z*det)
        num = (u[2, 2]-1)*den + z*(c@b+z*(c@d))
        spectrum = self.drive*den/(den-self.memory*num)
        bright = irfft(spectrum, self.size)[:len(self.weight)]/self.weight
        state = np.array([lfilter([0., x, y], [1., -tr, det], bright)
                          for x, y in zip(b, d)])
        change = c[0]*state[0]+c[1]*state[1]+(u[2, 2]-1)*bright
        field_norm = 1+np.sum(change*(2*bright+change))
        projection = (1+np.sum(change*self.incident))/sqrt(field_norm)
        residual = np.sum((a@state[:, -1]+b*bright[-1])**2)
        loss = 1-field_norm-residual
        v = np.vstack([state, bright])
        absorbed = np.einsum("ij,ik,jk", np.eye(3)-u.T@u, v, v)
        return np.array([projection, loss, residual, abs(absorbed-loss)])


def grid(T, band, dt, period=64):
    field = Field(T, band, dt, period)
    empty = field.branch(0., 1.)
    scan = {2+i/4 for i in range(17)}
    gs = scan.copy()
    if T == 210:
        gs.update(x for (p, k), pts in reference().items() if p == "C" and k != "empirical"
                  for x, _, _ in calibrate(p, pts))
    data = {}
    for model, a in MODELS.items():
        for g in sorted(gs):
            nmax = 5 if g in scan else 4
            branches = [empty]+[field.branch(sqrt(n)*g, a) for n in range(1, nmax+1)]
            for N in range(2, nmax+1):
                w = np.array([comb(N, n)/2**N for n in range(N+1)])
                overlaps, losses, residuals, errs = np.transpose(branches[:N+1])
                amplitude = w@overlaps-2*w[0]*empty[0]
                bound = (1-w[0]*(1-abs(empty[0])))**2
                data[model, T, N, round(g, 10)] = np.array(
                    [amplitude**2, w@losses, bound, w@residuals, max(errs)])
    return field.count, data


def solve(band, dt, period=64):
    counts, data = {}, {}
    for T in (100, 210):
        counts[T], rows = grid(T, band, dt, period)
        data.update(rows)
    return counts, data


def extrapolate(coarse, fine):
    return {k: (4*fine[k][:4]-coarse[k][:4])/3 for k in fine}


def difference(x, y):
    return float(max(np.max(abs(x[k]-y[k])) for k in x))


def targets():
    old = {}
    with (OLD/"curves.csv").open() as stream:
        for row in csv.DictReader(stream):
            if row["panel"] != "A":
                old[row["model"], row["panel"], row["curve"], round(float(row["x"]), 10)] = row
    for (panel, curve), pts in reference().items():
        if panel == "A" or curve in ("empirical", "moving"):
            continue
        for x, paper, tol in calibrate(panel, pts):
            T = int(curve) if panel == "B" else 210
            N = int(curve) if panel == "C" else int(x)
            g = x if panel == "C" else 3.
            for model in MODELS:
                r = old[model, panel, curve, round(x, 10)]
                if paper != float(r["paper"]) or tol != float(r["tolerance"]):
                    raise ValueError("Original calibration changed")
                yield (model, T, N, round(g, 10)), panel, paper, tol, float(r["value"])


def compare(band, data):
    rows = []
    for key, panel, paper, tol, continuous in targets():
        model, T, N, g = key
        F, loss, bound, rest = data[key]
        y = F if panel == "B" else loss
        rows.append(dict(band=band, model=model, panel=panel, T=T, N=N, g=g,
                         paper=paper, finite=y, delta=y-paper, tolerance=tol,
                         passed=bool(abs(y-paper) <= tol), continuous=continuous,
                         finite_minus_continuous=y-continuous, residual=rest,
                         F_upper=bound if panel == "B" else "",
                         above_bound=bool(paper-tol > bound) if panel == "B" else ""))
    return rows


def waveforms():
    """Test a discrete unit-norm convention inferred from the input trace alone."""
    from neutral_static import branch
    from neutral_figure import AXES
    pts = reference()
    left, right, _, _, xmin, xmax, *_ = AXES["A"]
    radius = .5*(xmax-xmin)/(right-left)
    results, rows = {}, []
    branches = [branch(n, 3., 210, 1., .0125) for n in range(3)]
    for count in (512, 1024, 2048):
        samples = np.linspace(0, 210, count)
        results[count] = {}
        for name, n in zip(("c8", "c9", "c10", "c11", "c12"), (0, 1, 1, 2, None)):
            r = branches[n or 0]
            amp = np.interp(samples, r["t"], r["incident" if n is None else "reflected"])
            amp /= np.linalg.norm(amp)
            x, original, tol = np.array(list(calibrate("A", pts["A", name]))).T
            y = abs(np.interp(x, samples, amp))
            pad = np.maximum.reduce([abs(abs(np.interp(x+s, samples, amp))-y)
                                     for s in (-radius, radius)])
            error = y-original
            hit = abs(error) <= tol+pad
            results[count][name] = dict(n=len(hit), passed=int(sum(hit)),
                peak=float(max(abs(amp))), paper_peak=float(max(original)),
                max_abs_delta=float(max(abs(error))), max_fraction=float(max(abs(error)/(tol+pad))))
            if count == 1024:
                for vals in zip(x, original, y, error, tol+pad, hit):
                    rows.append(dict(zip(("t", "paper", "value", "delta", "tolerance", "passed"),
                                         vals), curve=name))
    return results, rows


def sampled_fidelities():
    """Apply the same 1024-point hypothesis to all eight gate fidelities."""
    from neutral_static import branch
    rows = []
    for T in (100, 210):
        t = np.linspace(0, T, 1024)
        overlaps = []
        for n in range(6):
            b = branch(n, 3., T, 1., .0125)
            v = np.array([np.interp(t, b["t"], b[k]) for k in ("incident", "reflected")])
            v /= np.linalg.norm(v, axis=1)[:, None]
            overlaps.append(float(v[0]@v[1])*(-1 if n == 0 else 1))
        for x, paper, tol in calibrate("B", reference()["B", str(T)]):
            N = int(x)
            F = (sum(comb(N, i)*overlaps[i] for i in range(N+1))/2**N)**2
            rows.append(dict(T=T, N=N, paper=paper, fidelity=F, delta=F-paper,
                             tolerance=tol, passed=abs(F-paper) <= tol))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    out = args.output.parent
    out.mkdir(parents=True, exist_ok=True)
    rows, spans, metrics = [], [], {}
    for band in BANDS:
        print("half bandwidth", band, flush=True)
        counts, coarse = solve(band, .0125)
        _, fine = solve(band, .00625)
        data = extrapolate(coarse, fine)
        info = dict(modes=counts)
        grids = [coarse, fine]
        if band == BANDS[-1]:
            dt = .00625
            while True:
                _, smaller = solve(band, dt/2)
                grids.append(smaller)
                refined = extrapolate(fine, smaller)
                step_delta = difference(data, refined)
                data, fine, dt = refined, smaller, dt/2
                if step_delta < 1e-6:
                    break
                if dt < .001:
                    raise RuntimeError("Step convergence failed")
            denser, low = solve(band, dt*2, 128)
            _, high = solve(band, dt, 128)
            grids.extend([low, high])
            info.update(dt=dt, step_delta=step_delta, dense_modes=denser,
                        spacing_delta=difference(data, extrapolate(low, high)))
        info["max_balance"] = float(max(x[-1] for group in grids for x in group.values()))
        if info["max_balance"] >= 1e-8:
            raise RuntimeError(info)
        block = compare(band, data)
        rows.extend(block)
        for model in MODELS:
            info[model] = {}
            for p in "BCD":
                group = [r for r in block if r["model"] == model and r["panel"] == p]
                info[model][p] = dict(n=len(group), passed=sum(r["passed"] for r in group),
                    max_delta=max(abs(r["delta"]) for r in group),
                    max_change=max(abs(r["finite_minus_continuous"]) for r in group))
            for T in (100, 210):
                for N in range(2, 6):
                    values = [data[model, T, N, 2+i/4][0] for i in range(17)]
                    span = max(values)-min(values)
                    spans.append(dict(band=band, model=model, T=T, N=N, minimum=min(values),
                                      maximum=max(values), span=span, passed=bool(span < .0001)))
        metrics[band] = info
    save_csv(out/"comparison.csv", rows)
    save_csv(out/"sensitivity.csv", spans)
    metrics["sampled_fidelities"] = sampled_fidelities()
    metrics["waves"], waves = waveforms()
    save_csv(out/"waveforms.csv", waves)
    args.output.write_text(json.dumps(metrics, indent=2)+"\n")


if __name__ == "__main__":
    main()
