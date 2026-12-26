"""Fiurášek quant-ph/0204069v1, Figs. 1 and 2. Gamma = twice the covariance."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.linalg import block_diag, expm

import fiurasek_gaussian_cp_maps as old

BASE = old.ROOT / "results/fiurasek-optimum-20261226"
TOL = 1e-9
SEED = 20261226
Z = np.diag([1., -1.])


def omega(n):
    return np.kron(np.eye(n), old.J2)


def err(x):
    return float(np.max(np.abs(x)))


def least(x):
    return float(np.linalg.eigvalsh(x)[0])


def sympl(n, rng):
    h = rng.normal(size=(2*n, 2*n))
    return expm(.14*omega(n)@(h+h.T))


def pairs():
    pure = 2*old.tmsv_cm(.6)
    loss = np.diag(np.sqrt([.85, .85, .47, .47]))
    asym = loss@(pure-np.eye(4))@loss+np.eye(4)
    v = expm(.48*old.J2)@np.diag([1.4, 1/1.4])
    rot = block_diag(v, expm(-.19*old.J2))
    return dict(vacuum=np.eye(4), thermal=np.diag([1.2, 1.2, 2., 2.]), pure=pure,
                symmetric=.7*pure+.3*np.eye(4), asymmetric=asym, phased=rot@asym@rot.T)


def joint(a, b):
    """Local Choi matrices, input modes first and output modes last."""
    n = len(a)-2
    p = np.r_[0:n, n+2:2*n+2, n:n+2, 2*n+2:2*n+4]
    return block_diag(a, b)[np.ix_(p, p)]


def bell(chi, g):
    """Eqs. (9)-(10). Returns output, feed-forward gain, doubled outcome covariance."""
    r = np.kron(np.eye(len(g)//2), Z)
    m = chi[:-4, :-4]+r@g@r
    c = chi[:-4, -4:]
    k = np.linalg.solve(m, c).T
    return chi[-4:, -4:]-k@c, k, m


def precision(chi, g, d, reflected=True):
    """Integrate W_in(x) W_chi(d + R x, y) directly, without Schur output formula."""
    n = len(g)
    r = np.kron(np.eye(n//2), Z) if reflected else np.eye(n)
    lift = block_diag(r, np.eye(4))
    p = np.linalg.inv(chi)
    post = np.linalg.inv(lift.T@p@lift+block_diag(np.linalg.inv(g), np.zeros((4, 4))))
    mean = -post@lift.T@p@np.r_[d, np.zeros(4)]
    return post[-4:, -4:], mean[-4:]


def feedback(chi, g, k):
    """Evaluate the unconditional channel with displacement -K d."""
    n = len(g)//2
    x = k@np.kron(np.eye(n), Z)
    w = np.c_[-k, np.eye(4)]
    y = w@chi@w.T
    cp = least(y+1j*(omega(2)-x@omega(n)@x.T))
    return x@g@x.T+y, cp


def mix(pure, g, noise, d):
    """Eq. (12), posterior over the displacements given the Bell result d."""
    out, k, m = bell(pure, g)
    a, b = noise[:-4], noise[-4:]
    post = np.linalg.inv(np.eye(a.shape[1])+a.T@np.linalg.solve(m, a))
    mean = post@a.T@np.linalg.solve(m, d)
    gain = b-k@a
    return out+gain@post@gain.T, k@d+gain@mean


def sqrt_pos(v):
    x, u = np.linalg.eigh(v)
    return (u*np.sqrt(x))@u.T


def split(chi):
    """Recover S_i, S_o and Eq. (13) from a pure 2+1 mode Choi matrix."""
    a, b = chi[:4, :4], chi[4:, 4:]
    c = np.sqrt(np.linalg.det(b))
    so = sqrt_pos(b/c)
    if err(chi[:4, 4:]) < 1e-13:  # product across the input/output split
        return sqrt_pos(a), so, np.eye(6)
    coupling = np.linalg.solve(so, chi[4:, :4]).T
    # Purity gives coupling.T @ J @ coupling = (1-c*c) J_1.
    j = omega(2)
    scale = np.sqrt(-(coupling.T@j@coupling)[0, 1])
    pair = coupling@Z/scale
    rest = np.eye(4)+pair@old.J2@pair.T@j
    area = rest.T@j@rest
    u, v = np.unravel_index(np.argmax(abs(area)), area.shape)
    extra = rest[:, [u, v]]@np.diag([1., np.sign(area[u, v])])/np.sqrt(abs(area[u, v]))
    basis = np.c_[pair, extra]
    inv = np.linalg.inv(basis)
    vacuum = (inv@a@inv.T)[2:, 2:]
    si = basis@block_diag(np.eye(2), sqrt_pos(vacuum))
    canonical = np.eye(6)
    canonical[:2, :2] = canonical[4:, 4:] = c*np.eye(2)
    canonical[:2, 4:] = canonical[4:, :2] = scale*Z
    return si, so, canonical


def reduce_map(chi):
    si, so, canonical = split(chi)
    full = block_diag(si, so)
    residual = max(err(full@canonical@full.T-chi), err(full@omega(3)@full.T-omega(3)),
                   err(canonical@omega(3)@canonical-omega(3)))
    filt = canonical[np.ix_([0, 1, 4, 5], [0, 1, 4, 5])]
    out = block_diag(np.eye(2), so)
    # Transpose of the Gaussian operator, not of its real phase-space matrix.
    r = block_diag(Z, Z)
    return r@np.linalg.inv(si)@r, out@filt@out.T, residual, si.T


def project(g, sa, sb):
    """Figure 2. Eight-port outcomes have one extra vacuum unit of noise."""
    s = block_diag(sa, sb)
    h = s@g@s.T
    kept, measured = [0, 1, 4, 5], [2, 3, 6, 7]
    k = h[np.ix_(kept, measured)]@np.linalg.inv(h[np.ix_(measured, measured)]+np.eye(4))
    # Apply the displacement for every outcome and average, retaining vacuum noise.
    w = np.eye(8)[kept]-k@np.eye(8)[measured]
    out = w@h@w.T+k@k.T
    return out, err(out-2*old.vacuum_project(h/2))


def logneg(g):
    return max(0., -np.log2(old.pt_min_eig(g)))


def bound_slack(g, nu):
    # Mode order: all Alice modes, then all Bob modes.
    j = omega(len(g)//4)
    return least(g+1j*nu*block_diag(j, -j))


def trial(rng, label, pair, n, i):
    g = pair if n == 1 else old.independent_copies(pair)
    ops = [sympl(n+1, rng) for _ in range(2)]
    a, b = [s@s.T for s in ops]
    pure = joint(a, b)
    noise = rng.normal(size=(len(pure), 3))*.35
    chi = pure+noise@noise.T
    out, k, m = bell(chi, g)
    direct, _, _ = bell(pure, g)
    ds = rng.normal(size=(2, len(g)))@np.linalg.cholesky(m/2).T
    local = block_diag(k[:2, :2*n], k[2:, 2*n:])
    unconditional, cp = feedback(chi, g, k)
    nu = min(1., old.pt_min_eig(pair))
    row = dict(state=label, copies=n, draw=i, E_in=logneg(pair), E_pure=logneg(direct), E_mix=logneg(out),
               physical=least(out+1j*omega(2)), cp=cp, ppt_in=bound_slack(g, nu),
               ppt_pure=bound_slack(direct, nu), ppt_mix=bound_slack(out, nu),
               corr_noise=least(out-direct), feedback_err=err(unconditional-out),
               no_message_err=err(feedback(chi, g, local)[0]-out))
    for j, d in enumerate(ds):
        ref, mu = precision(chi, g, d)
        mixed, mean = mix(pure, g, noise, d)
        row[f"integral_err_{j}"] = max(err(ref-out), err(mu-k@d))
        row[f"mixture_err_{j}"] = max(err(mixed-out), err(mean-k@d))
    # Reuse the same draws at lower displacement variance, including all stays at zero.
    weak_chi = pure+.01*noise@noise.T
    weak, _, _ = bell(weak_chi, g)
    row["E_weak"] = logneg(weak)
    row["weak_mix_err"] = err(weak-mix(pure, g, .1*noise, ds[0])[0])
    row["wrong_momentum_err"] = err(precision(chi, g, ds[0], False)[0]-out)
    if n == 2:
        sa, fa, ra, wrong_a = reduce_map(a)
        sb, fb, rb, wrong_b = reduce_map(b)
        kept, projection = project(g, sa, sb)
        filt = joint(fa, fb)
        reconstructed = bell(filt, kept)[0]
        wrong = bell(filt, project(g, wrong_a, wrong_b)[0])[0]
        row.update(split_err=max(ra, rb), projection_err=projection, reduction_err=err(reconstructed-direct),
                   wrong_transpose_err=err(wrong-direct), E_fig2=logneg(kept), ppt_fig2=bound_slack(kept, nu),
                   physical_fig2=least(kept+1j*omega(2)))
    return row


def optimum(label, pair):
    g = old.independent_copies(pair)
    kept, _ = project(g, np.eye(4), np.eye(4))
    # Largest t <= 1 with pair + i t (J_A - J_B) >= 0. Whiten, then diagonalize.
    l = np.linalg.inv(np.linalg.cholesky(pair))
    nu = min(1., -1/least(1j*l@block_diag(old.J2, -old.J2)@l.T))
    # For a single copy the deterministic identity has X=I,Y=0.
    return dict(state=label, nu=nu, upper=-np.log2(nu), E_keep_one=logneg(pair),
                E_keep_two=logneg(kept), same_pair_err=err(kept-pair))


def run(path, draw=False):
    rng = np.random.default_rng(SEED)
    rows = [trial(rng, label, pair, n, i) for n in (1, 2)
            for label, pair in pairs().items() for i in range(16)]
    bounds = [optimum(label, pair) for label, pair in pairs().items()]
    double = [r for r in rows if r["copies"] == 2]
    def values(k):
        return [r[k] for r in rows if k in r]
    differences = {k: max(values(k)) for k in rows[-1] if "_err" in k and not k.startswith(("wrong", "no_message"))}
    margins = {k: min(values(k)) for k in ("cp", "physical", "ppt_in", "ppt_pure", "ppt_mix",
                                            "corr_noise", "ppt_fig2", "physical_fig2")}
    controls = {k: max(values(k)) for k in ("no_message_err", "wrong_momentum_err", "wrong_transpose_err")}
    gains = dict(weak_over_pure=max(r["E_weak"]-r["E_pure"] for r in rows),
                 mixed_over_pure=max(r["E_mix"]-r["E_pure"] for r in rows),
                 single=max(r["E_pure"]-r["E_in"] for r in rows if r["copies"] == 1),
                 final_filter=max(r["E_pure"]-r["E_fig2"] for r in double),
                 fig2=max(r["E_fig2"]-r["E_in"] for r in double))
    differences["attainment"] = max(max(abs(b["upper"]-b[k]), b["same_pair_err"])
                                    for b in bounds for k in ("E_keep_one", "E_keep_two"))
    s = sympl(2, rng)
    product = block_diag(s@s.T, np.diag([2., .5]))
    differences["product_split"] = reduce_map(product)[2]
    retained = {k: sum(int(r[k] > TOL) for r in rows) for k in ("E_pure", "E_weak", "E_mix")}
    passed = (max(differences.values()) <= TOL and min(margins.values()) >= -TOL
              and min(controls.values()) > TOL and max(gains.values()) <= TOL)
    result = dict(paper_reproduced=bool(passed), tolerance=TOL, seed=SEED, single=len(rows)-len(double),
                  double=len(double), bell_outcomes=2*len(rows), errors=differences, eigenvalue_min=margins,
                  negative_controls=controls, above_tolerance=retained, maximum_gain_bits=gains, optimum=bounds,
                  scope="Figures 1 and 2 on fixed inputs. See report for the general bound and attainability.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    for name, data in (("cases", rows), ("optimum", bounds)):
        with path.with_name(name+".csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, list(data[-1]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(data)
    if draw:
        plot(path, rows, bounds)
    return result


def plot(path, rows, bounds):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), layout="constrained", sharey=True)
    labels = [b["state"] for b in bounds]
    for n, ax in enumerate(axes, 1):
        sub = [r for r in rows if r["copies"] == n]
        x = np.array([labels.index(r["state"])+(r["draw"]-7.5)/36 for r in sub])
        ax.scatter(x, [r["E_mix"] for r in sub], label="Mixed resource", color="#bf5229", s=16, marker="x")
        ax.scatter(x, [r["E_weak"] for r in sub], label="1% noise variance", color="#b28a26", s=7)
        ax.scatter(x, [r["E_pure"] for r in sub], label="Pure resource", facecolors="none", edgecolors="#276894", s=18)
        if n == 2:
            ax.scatter(x, [r["E_fig2"] for r in sub], label="Fig. 2", color="#108474", s=14)
        ax.scatter(range(len(labels)), [b["upper"] for b in bounds], s=300, marker="_", lw=2,
                   color="#151c30", label="Attained bound")
        ax.set_xticks(range(len(labels)), labels, rotation=28, ha="right")
        ax.set_title("Single copy" if n == 1 else "Two independent copies")
        ax.legend(fontsize=8, loc="upper right")
        ax.grid(axis="y", alpha=.2)
    axes[0].set_ylabel("Output logarithmic negativity (bits)")
    fig.savefig(path.with_name("comparison.png"), dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, default=BASE/"metrics.json")
    p.add_argument("--plot", action="store_true")
    args = p.parse_args()
    print(json.dumps(run(args.output, args.plot), indent=2))
