"""Cirac 等 (1997) 图 3 的级联腔传态。积分复振幅和三条独立损耗通道。"""
import argparse
import csv
import hashlib
import json
import re
import tarfile
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from cirac_transfer import ARCHIVE_SHA, SQ2, pulse

GAMMAS = (0., .01, .05)
HALF_WIDTH = 34.015762 / (2 * 8452)
ARCHIVED = Path(__file__).resolve().parents[1] / "results/cirac-loss-1997-20261214/paper.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_figure(source):
    """按线型对应图注，避免将点划线、虚线按源文件的先后顺序错配。"""
    if sha(source) != ARCHIVE_SHA:
        raise ValueError("expected arXiv quant-ph/9611017v1 source")
    with tarfile.open(source, "r:gz") as archive:
        ps = archive.extractfile("distfig3.ps").read().decode("latin1")
    paths = {}
    for match in re.finditer(r"(?m)^\d+ \d+ moveto\n(?:\d+ \d+ lineto\n){49}end", ps):
        styles = re.findall(r"\[([\d. ]+)\] 0 setdash", ps[:match.start()])
        count = len(styles[-1].split()) if styles else 0
        ratio = {0: "0", 1: "0.01", 4: "0.05"}[count]
        paths[ratio] = [list(map(int, row.split()[:2]))
                        for row in match.group().splitlines()[:-1]]
    if set(paths) != {"0", "0.01", "0.05"}:
        raise ValueError("unexpected Fig. 3 paths")
    return paths


def coordinates(paths):
    data = np.array([paths[f"{g:g}"] for g in GAMMAS])
    if data.shape != (3, 50, 2):
        raise ValueError("expected three 50-vertex paths")
    x = (data[:, :, 0]-898) / 10716
    if not (np.all(x == x[0]) and np.all(np.diff(x[0]) > 0)
            and x[0, 0] == 0 and x[0, -1] == .5):
        raise ValueError("unexpected horizontal coordinates")
    return x[0], 1 - (data[:, :, 1]-388) / 8452


def evolution(s, state, x, c, coupling="printed"):
    """x=κ′/κ，c=Δ/(Δ+iΓ/2)。激光相位和 Raman 失谐固定在无损设定。"""
    a1, a2, b1, b2 = state[:4]
    u1, u2 = pulse(s), pulse(-s)
    shift = 1j*(c-1)
    decay = 1+x+2*shift
    # Alternative couplings are diagnostic only. The loss balance is
    # derived for the printed model and is only evaluated for that model.
    forward, reverse = {"printed": (c, c), "diagonal": (1, 1),
                        "conjugate": (c, np.conjugate(c))}[coupling]
    return np.array([
        -u1*forward*b1 - shift*u1**2/2*a1,
        -u2*forward*b2 - shift*u2**2/2*a2,
        u1*reverse*a1 - decay*b1,
        u2*reverse*a2 - decay*b2 - 2*b1,
        2*abs(b1+b2)**2,
        2*x*(abs(b1)**2 + abs(b2)**2),
        -2*c.imag*(abs(u1*a1/SQ2-1j*SQ2*b1)**2 + abs(u2*a2/SQ2-1j*SQ2*b2)**2),
    ])


def propagate(x, gamma, window=40., coupling="printed"):
    """各损耗条件独立演化，共用一组自适应时间步。"""
    x, gamma = np.broadcast_arrays(x, gamma)
    c = 1/(1+.5j*gamma)
    y = np.zeros((7, *x.shape), complex)
    y[0] = 1

    def rhs(s, flat):
        return evolution(s, flat.reshape(y.shape), x, c, coupling).ravel()

    for start, stop in ((-window, 0.), (0., window)):
        sol = solve_ivp(rhs, (start, stop), y.ravel(), method="DOP853", rtol=1e-11,
                        atol=1e-13, max_step=.05, t_eval=[stop])
        if not sol.success:
            raise RuntimeError(sol.message)
        y = sol.y[:, -1].reshape(y.shape)
    return y


def observables(y):
    receiver = y[1]
    return dict(probability=abs(receiver)**2,
                magnitude=abs(receiver),
                equal_no_jump=(1+(abs(y[:4])**2).sum(axis=0))/2,
                equal_overlap=abs(1+receiver)**2/4)


def simulate(paths):
    x, paper = coordinates(paths)
    gamma = np.array(GAMMAS)[:, None]
    y = propagate(x, gamma)
    values = observables(y)
    balance = (abs(y[:4])**2).sum(axis=0) + y[4:].real.sum(axis=0)
    physical = dict(ideal_amplitude_error=float(abs(y[1, 0, 0]-1)),
                    max_norm_error=float(abs(balance-1).max()),
                    window_delta=float(abs(values["probability"] - abs(propagate(x, gamma, 60)[1])**2).max()))
    values["half_kappa"] = abs(propagate(x/2, gamma)[1])**2
    # Changed conventions are kept separate from the primary result.
    for mode in ("printed", "diagonal", "conjugate"):
        z = propagate(x, gamma*2, coupling=mode)
        values["double_gamma_overlap_" + mode] = observables(z)["equal_overlap"]
    metrics = dict(tolerance=HALF_WIDTH, physical=physical, models={})
    for key, array in values.items():
        stats = []
        for g, errors in zip(GAMMAS, abs(array-paper)):
            stats.append(dict(gamma=g, within=int((errors <= HALF_WIDTH).sum()),
                              max_abs=float(errors.max()), mean_abs=float(errors.mean())))
        metrics["models"][key] = stats
    rows = []
    for i, g in enumerate(GAMMAS):
        for j, loss in enumerate(x):
            row = dict(gamma=g, kappa_extra=loss, paper=paper[i,j])
            for key, array in values.items():
                row[key] = array[i,j]
                row[key+"_delta"] = array[i,j] - paper[i,j]
            row.update(output=y[4,i,j].real, cavity=y[5,i,j].real, spontaneous=y[6,i,j].real)
            rows.append(row)
    return metrics, rows


def plot(rows, dest):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), layout="constrained", sharey=True)
    for ax, g in zip(axes, GAMMAS):
        group = [r for r in rows if r["gamma"] == g]
        x = [r["kappa_extra"] for r in group]
        for key, style, desc in [("paper", "ko", "Fig. 3"), ("probability", "-", "Receiver probability"),
                                 ("equal_overlap", "--", "Equal input overlap"),
                                 ("double_gamma_overlap_conjugate", ":", "Changed decay and coupling")]:
            ax.plot(x, [r[key] for r in group], style, label=desc, ms=3.5, fillstyle="none")
        ax.set(title=f"Γ/Δ = {g:g}", xlabel="κ′/κ")
        ax.grid(alpha=.2)
    axes[0].set_ylabel("Transfer metric")
    axes[0].legend(fontsize=8)
    fig.savefig(dest, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    parent = args.output.parent
    parent.mkdir(exist_ok=True, parents=True)
    paths = read_figure(args.source) if args.source else json.loads(ARCHIVED.read_text())
    if args.source:
        (parent/"paper.json").write_text(json.dumps(paths, separators=(",", ":"))+"\n")
    metrics, rows = simulate(paths)
    with (parent/"comparison.csv").open("w", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    plot(rows, parent/"comparison.png")
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
