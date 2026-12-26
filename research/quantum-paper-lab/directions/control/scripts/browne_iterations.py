"""Browne et al., quant-ph/0211173. Keep the two versions of Figs. 2-4 separate."""
import argparse
import csv
import json
from math import comb, factorial
from pathlib import Path
import re

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import entr

import browne_gaussification as old

BASE = old.ROOT / "results/browne-iterations-20261226"


def paths(text, start, line):
    result = []
    for x, y, op in re.findall(r"^([\d.]+) ([\d.]+) (\w+)$", text, re.M):
        if op == start:
            result.append([])
        if op == start or op == line:
            result[-1].append([float(x), float(y)])
    return result


def extract(src):
    v = {}
    for version, root in [("v1", src), ("v5", src / "v5")]:
        for fig in (2, 3):
            body = (root / f"FIG{fig}.eps").read_text("latin1").split("\n0.5 w\n")[-1]
            strokes = []
            for segment in paths(body.split("grestore")[0], "m", "L"):
                if strokes and strokes[-1][-1] == segment[0]:
                    strokes[-1].extend(segment[1:])
                else:
                    strokes.append(segment)
            assert len(strokes) == 3
            for i, pts in enumerate(strokes, 1):
                v[f"{version}_{fig}_{i}"] = pts
    body = (src / "FIG4.eps").read_text("latin1").split("\n.5 Mabswid\n")[-1]
    v["v1_4_3"], = paths(body.split("Mfstroke")[0], "m", "L")
    body = (src / "v5/FIG4B.eps").read_text("latin1").split("\n.5 lw\n")[-1]
    first, tail, dashed = paths(body.split("\ns\n", 2)[0]+"\n"+body.split("\ns\n", 2)[1], "mo", "li")
    assert first[-1] == tail[0]
    v.update(v5_ratio=first+tail[1:], v5_success=dashed)
    return v


def amplitudes(lam, i):
    """z^n/n! coefficients of (1+lambda*z/N)^N for N copies."""
    n = 2**i
    return np.cumprod(np.r_[1., lam*(1-np.arange(n)/n)])


def pure(lam, steps=3):
    previous = 1+lam**2
    e0 = sum(entr(np.array([1., lam**2])/previous))/np.log(2)
    chain = tree = 1.
    out = []
    for i in range(1, steps+1):
        a = amplitudes(lam, i)
        norm = a @ a
        prob = norm/previous**2
        chain *= prob
        tree = tree**2*prob
        fidelity = (1-lam**2)*(a @ (lam**np.arange(len(a))))**2/norm
        de = sum(entr(a*a/norm))/np.log(2)-e0
        out.append(dict(lam=lam, i=i, conditional=prob, chain=chain, tree=tree, fidelity=fidelity,
                        delta_bits=de, tree_bits=tree*de, chain_bits=chain*de))
        previous = norm
    return out


def splitter(k, n, h, t):
    """Amplitude for h measured photons from |k,n>, real lossless splitter."""
    r = np.sqrt(1-t*t)
    a = 0.
    for j in range(max(0, h-n), min(k, h)+1):
        a += (comb(k, j)*comb(n, h-j)*t**j*(-r)**(k-j)
              * r**(h-j)*t**(n-h+j))
    return a*np.sqrt(factorial(h)*factorial(k+n-h)/(factorial(k)*factorial(n)))


def prepare(q, t, order=6):
    """Trace out both clicking modes. Block d indexes |n,n+d><m,m+d|."""
    rho = {}
    for k in range(1, order+1):
        for h in range(1, order+1):
            d = k-h
            # The unmixed arm measures k. The other click can have any h.
            a = np.zeros(order)
            for n in range(max(0, -d), order-k+1):
                a[n] = (1-q*q)*q**(k+n)*splitter(k, n, h, t)
            rho.setdefault(d, np.zeros((order, order)))
            rho[d] += np.outer(a, a)
    return normalize(rho)


def normalize(blocks):
    trace = sum(np.trace(b) for b in blocks.values())
    return {k: b/trace for k, b in blocks.items() if np.trace(b) > 1e-24*trace}, trace


def projected(blocks, cutoff):
    """Vacuum projection on two copies. Factorial scaling turns the sum into convolution."""
    from scipy.signal import convolve2d
    size = len(blocks[0])
    dim = min(cutoff, 2*size-1)

    def weight(d, count, output=False):
        # Only 0 <= i,i+d < count are retained. The measured minus signs
        # cancel between bra and ket in a fixed number-difference block.
        b = np.zeros(count)
        for i in range(max(0, -d), min(count, count-d)):
            f = np.sqrt(float(factorial(i)*factorial(i+d)))
            b[i] = f*2**(-i-d/2) if output else 1/f
        return np.outer(b, b)

    scaled = {d: a*weight(d, size) for d, a in blocks.items()}
    out = {}
    for d, a in scaled.items():
        for e, b in scaled.items():
            if d > e or abs(d+e) >= dim:
                continue
            product = convolve2d(a, b)[:dim, :dim]
            out.setdefault(d+e, np.zeros((dim, dim)))
            out[d+e] += product if d == e else 2*product
    return normalize({d: a*weight(d, dim, True) for d, a in out.items()})


def full(t, q=.01, order=6, cutoff=17):
    rho, prep = prepare(q, t, order)
    chain, tree = 1., 1.
    for _ in range(3):
        rho, p = projected(rho, cutoff)
        chain *= p
        tree = tree**2*p
    a = sum(np.diag(v) for v in rho.values())
    b = sum(np.roll(np.diag(v), d) for d, v in rho.items())
    input_entropy = -np.log1p(-q*q)-q*q*np.log(q*q)/(1-q*q)
    return dict(t=t, prep=prep, success=prep*chain, fixed=prep**8*tree,
                ratio=sum(entr(a))/input_entropy, other=sum(entr(b))/input_entropy,
                purity=sum(np.sum(v*v) for v in rho.values()))


def tail_check():
    from scipy.special import gammaln, logsumexp
    data = []
    for i in range(0, 15):
        n = 2**i
        j = np.arange(n+1)
        # (1+4*z^2/N^2)^N, in exponential generating function convention.
        logs = (gammaln(2*j+1)+gammaln(n+1)-gammaln(j+1)-gammaln(n-j+1)
                + j*np.log(4./n**2))
        data.append(dict(i=i, copies=n, alpha_2=8/n, highest_n=2*n, highest_log=logs[-1],
                         log10_vacuum=-logsumexp(2*logs)/np.log(10),
                         log10_bound=-2*n*np.log10(16/np.e**2),
                         vacuum_cut40=np.exp(-logsumexp(2*logs[:21]))))
    return data


def peak_rows():
    rows = []
    for i in range(1, 6):
        for rule in ("chain", "tree", "product"):
            def gain(x):
                a = pure(x, i)
                p = np.prod([r["tree"] for r in a]) if rule == "product" else a[-1][rule]
                return p*a[-1]["delta_bits"]

            grid = np.linspace(0., 1., 1001)
            y = np.array([gain(x) for x in grid])
            candidates = np.where((y[1:-1] > y[2:]) & (y[1:-1] >= y[:-2]))[0]+1
            best = [(gain(x), x) for x in (0., 1.)]
            for j in candidates:
                sol = minimize_scalar(lambda x: -gain(x), method="bounded",
                                      bounds=(grid[j-1], grid[j+1]), options={"xatol": 1e-13})
                assert sol.success
                best.append((-sol.fun, sol.x))
            value, lam = max(best)
            rows.append(dict(i=i, rule=rule, lam=lam, bits=value, nats=value*np.log(2)))
    return rows


def pure_curves(v):
    data = []
    for name, pts in v.items():
        if name in ("v5_success", "v5_ratio"):
            continue
        ver, fig, i = name.split("_")
        for px, py in pts:
            if fig == "4":
                lam = (px-.0238095)/.952381
                target = (py-.0147151)/29.22
                tol = .5/300/29.22
            else:
                lam = (px-21.2074)/(265.48-21.2074)
                target = (py-62.7327)/(221.249-62.7327)
                tol = .5/(221.249-62.7327)
            steps = pure(lam, int(i))
            row = steps[-1]
            prob = np.prod([s["tree"] for s in steps])
            if fig == "4":
                values = dict(product_bits=prob*row["delta_bits"],
                              tree_bits=row["tree_bits"], chain_bits=row["chain_bits"])
                values.update({k.replace("bits", "nats"): a*np.log(2) for k, a in values.items()})
            elif fig == "3":
                values = dict(overlap_squared=row["fidelity"])
            else:
                values = dict(product=prob, tree=row["tree"], chain=row["chain"])
            for rule, value in values.items():
                data.append(dict(version=ver, fig=int(fig), i=int(i), rule=rule, lam=lam,
                                 paper=target, computed=value, diff=value-target, tolerance=tol,
                                 passed=bool(abs(value-target) <= tol)))
    return data


def initial():
    data = []
    for q in (.1, .03, .01, .003, .001):
        t1 = (1+np.sqrt(1+8*q*q))/(4*q)
        t5 = 2*q/(1+np.sqrt(1+8*q*q))
        rho, p = prepare(q, t5, order=9)
        a = rho[0]
        target = np.zeros_like(a)
        target[:2, :2] = [[.5, -.5], [-.5, .5]]
        distance = sum(abs(np.linalg.eigvalsh(a-target))) + 1-np.trace(a)
        data.append(dict(q=q, t_v1=t1, r_v1=(1-t1)**2, t_v5=t5, p11=p,
                         trace_norm=distance, bell_fidelity=np.sum(target*a)))
    return data


def distillation(v):
    rows = []
    width = 134.605-26.4976
    for field, scale in [("ratio", 1750), ("success", 1e-6)]:
        for px, py in v["v5_"+field]:
            t = (px-48.416)/1776.6
            target = (134.605-py)/width*scale
            first = full(t)
            final = full(t, order=7, cutoff=21)
            reversed_port = full(np.sqrt(1-t*t))
            diff = final[field]-target
            rows.append(dict(field=field, **final, paper=target, diff=diff,
                             error_pt=diff*width/scale, passed=bool(abs(diff*width/scale) <= .5),
                             cutoff_change_pt=(final[field]-first[field])*width/scale,
                             reversed_port=reversed_port[field]))
    return rows


def convergence():
    example = np.array([[1., -.2], [.3, .4]])
    a = np.pad(example, ((0, 5), (0, 5)))
    gamma = np.array([[-.09, .46], [.46, -.04]])
    expected = np.zeros_like(a)
    for m, n in np.ndindex(a.shape):
        for j in range(min(m, n)+1):
            if (m-j)%2 or (n-j)%2:
                continue
            k, l = (m-j)//2, (n-j)//2
            expected[m, n] += (np.sqrt(float(factorial(m)*factorial(n)))
                               * gamma[0, 1]**j/factorial(j)
                               * (gamma[0, 0]/2)**k/factorial(k)
                               * (gamma[1, 1]/2)**l/factorial(l))
    result = dict(gamma_norm=np.linalg.norm(gamma, 2))
    for i in range(1, 33):
        a = old.step_general(a)
        if i == 1:
            result["odd"] = np.max(abs(a[np.indices(a.shape).sum(0)%2 == 1]))
        if i in (15, 32):
            result[f"error_4x4_round_{i}"] = np.max(abs(a[:4, :4]-expected[:4, :4]))
    result["fixed_point_error"] = np.max(abs(old.step_general(expected)-expected))
    result["schmidt"] = {}
    for lam in (0., .2, .5, .8, 1.):
        start = np.zeros(41)
        start[:2] = [1., lam]
        for i in range(1, 17):
            start = old.step_schmidt(start)
            if i in (8, 16):
                result["schmidt"][f"{lam}_{i}"] = max(abs(start[:15]-lam**np.arange(15)))
    return result


def render(out, rows, mixed, tails):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 3, figsize=(13.6, 7.7), layout="constrained")
    x = np.linspace(0., 1., 401)
    grid = [pure(u) for u in x]
    for ax, ver, rule in zip(axes[0], ("v1", "v5"), ("product", "chain")):
        for i in range(1, 4):
            y = [np.prod([s["tree"] for s in a[:i]]) if ver == "v1" else a[i-1][rule] for a in grid]
            line, = ax.plot(x, y, label=f"Round {i}")
            p = [s for s in rows if s["version"] == ver and s["i"] == i and s["rule"] == rule]
            ax.scatter([s["lam"] for s in p], [s["paper"] for s in p], s=9, facecolors="white",
                       edgecolors=line.get_color())
        ax.plot(x, [a[-1]["tree"] for a in grid], "k--", lw=1, label="8 fixed inputs")
        ax.set(title=f"{ver}   Fig. 2   Success", xlabel="Initial amplitude ratio")
    ax = axes[0, 2]
    y = np.array([a[-1]["delta_bits"]*np.prod([s["tree"] for s in a]) for a in grid])
    ax.plot(x, y, label="bits")
    ax.plot(x, y*np.log(2), label="nats")
    p = [s for s in rows if s["rule"] == "product_bits"]
    ax.scatter([s["lam"] for s in p], [s["paper"] for s in p], s=9, c="k", label="EPS")
    ax.set(title="v1   Fig. 4   Gain", xlabel="Initial amplitude ratio")
    for ax, key in zip(axes[1], ("ratio", "success")):
        p = [z for z in mixed if z["field"] == key]
        t = [z["t"] for z in p]
        ax.plot(t, [z[key] for z in p], label="Mixed state")
        ax.scatter(t, [z["paper"] for z in p], s=10, facecolors="white", edgecolors="k", label="EPS")
        ax.set(title="v5   Fig. 4   "+("Entropy ratio" if key == "ratio" else "Success"), xlabel="T")
    ax = axes[1, 2]
    idx = np.arange(10)
    ax.plot(idx, [z["log10_vacuum"] for z in tails[:10]], "o-", label="Full support")
    ax.plot(idx, np.log10([z["vacuum_cut40"] for z in tails[:10]]), "s--", label="Cut at 40")
    ax.set(title="Vacuum probability for |00> + 8|22>", xlabel="Round", ylabel="log10 probability")
    for ax in axes.flat:
        ax.grid(alpha=.2)
        ax.legend(frameon=False, fontsize=8)
    fig.savefig(out / "iterations.png", dpi=135)
    plt.close(fig)


def run(output, source=None, plot=False):
    out = output.parent
    out.mkdir(parents=True, exist_ok=True)
    if source:
        v = extract(source)
        (out / "vertices.json").write_text(json.dumps(v, separators=(",", ":"))+"\n")
    else:
        v = json.loads((BASE / "vertices.json").read_text())
    curves, mixed = pure_curves(v), distillation(v)
    tails, peaks, prep = tail_check(), peak_rows(), initial()
    sample = []
    for lam in (.2, .4, .5, .8):
        steps = pure(lam)
        for i, row in enumerate(steps):
            sample.append(dict(**row, product=np.prod([s["tree"] for s in steps[:i+1]])))
    for name, data in [("curves", curves), ("distillation", mixed), ("tail", tails),
                       ("peaks", peaks), ("preparation", prep), ("examples", sample)]:
        with (out / (name+".csv")).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=data[0].keys(), lineterminator="\n")
            w.writeheader()
            w.writerows(data)
    groups = {}
    for z in curves:
        key = f'{z["version"]}_fig{z["fig"]}_{z["rule"]}'
        groups.setdefault(key, []).append(z)
    results = {k: dict(n=len(a), passed=sum(z["passed"] for z in a),
                       max_error=max(abs(z["diff"]) for z in a)) for k, a in groups.items()}
    for field in ("ratio", "success"):
        a = [z for z in mixed if z["field"] == field]
        results["v5_fig4_"+field] = dict(n=len(a), passed=sum(z["passed"] for z in a),
                                          max_error_pt=max(abs(z["error_pt"]) for z in a),
                                          max_cutoff_change_pt=max(abs(z["cutoff_change_pt"]) for z in a),
                                          peak=max(a, key=lambda z: z["paper"]))
    result = dict(paper_reproduced=False, version="quant-ph/0211173v1", curves=results,
                  convergence=convergence(), round7=tails[7], three_rounds=[p for p in peaks if p["i"] == 3])
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    if plot:
        render(out, curves, mixed, tails)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=BASE / "metrics.json")
    parser.add_argument("--source", type=Path, help="v1 EPS directory with v5/ subdirectory")
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    run(args.output, args.source, args.plot)
