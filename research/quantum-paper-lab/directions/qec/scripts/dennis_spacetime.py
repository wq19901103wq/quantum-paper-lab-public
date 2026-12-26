"""Dennis et al. v1, storage bounds and finite-size tests of Eqs. (35), (46)."""

import argparse
import csv
import json
from math import sqrt
from pathlib import Path

import numpy as np
import pymatching
from scipy.optimize import brentq
from scipy.sparse import csc_matrix

import dennis_topological_memory as old


PERFECT = (600, 800, 950, 1050, 1094, 1200, 1400)
NOISY = (60, 114, 200, 300, 400, 500)
SEED = 20261226


def lattice(size, noisy):
    """Periodic square or cubic lattice. First link direction runs along columns."""
    shape = (size,) * (3 if noisy else 2)
    sites = np.arange(size ** len(shape)).reshape(shape)
    links = []
    for axis in range(1, len(shape) + 1):
        target = np.roll(sites, -1, axis=-axis)
        wrap = target < sites
        for u, v, cut in zip(sites.flat, target.flat, wrap.flat):
            logical = axis - 1 if cut and axis <= 2 else -1
            links.append((u, v, logical))
    return np.array(links)


def matching_data(links, order):
    a, b, obs = links[order].T
    columns = np.arange(len(a))
    H = csc_matrix((np.ones(2 * len(a), np.uint8), (np.r_[a, b], np.tile(columns, 2))))
    graph = pymatching.Matching()
    for i, j, k in zip(a, b, obs):
        graph.add_edge(int(i), int(j), fault_ids=int(k) if k >= 0 else None, weight=1.0)
    return graph, H, obs


def interval(fails, n):
    z = 1.95996398454
    p = fails / n
    a = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / a
    r = z * sqrt((p * (1 - p) + z * z / (4 * n)) / n) / a
    return max(0.0, mid - r), min(1.0, mid + r)


def mwpm(size, rate, noisy, n):
    # Equal log odds on all sampled edges (p=q or no time edges).
    rng = np.random.default_rng([SEED, size, rate, int(noisy)])
    links = lattice(size, noisy)
    fails = 0
    for _ in range(4):
        decoder, H, obs = matching_data(links, rng.permutation(len(links)))
        errors = (rng.random((n // 4, len(links))) < rate / 10000).astype(np.uint8)
        events = np.ascontiguousarray((H @ errors.T).T % 2)
        actual = np.stack([errors[:, obs == k].sum(axis=1) % 2 for k in (0, 1)], axis=1)
        guess = decoder.decode_batch(events)
        fails += int((actual != guess).any(axis=1).sum())
    lo, hi = interval(fails, n)
    return dict(
        L=size,
        p=rate / 10000,
        q=rate / 10000 if noisy else 0,
        T=size if noisy else 1,
        trials=n,
        failures=fails,
        rate=fails / n,
        low=lo,
        high=hi,
    )


def classes(edges, size, p):
    """Sum plaquette boundaries with the two possible twists on each seam.

    Spins on plaquettes toggle the four bordering errors. The factors in a
    row are horizontal errors between consecutive spin rows, then vertical
    errors within the new row. A global flip counts each boundary twice.
    """
    n = 1 << size
    states = np.arange(n)
    weight = np.array([p ** i.bit_count() * (1 - p) ** (size - i.bit_count()) for i in states])
    masks = edges.reshape(-1, 2, size, size) @ (1 << np.arange(size))
    # Identify complementary spin rows and track their two parity sectors.
    half = states[: n // 2]
    diff = half[:, None] ^ half
    around = half ^ (((half << 1) & (n - 1)) | (half >> (size - 1)))
    results = []
    for twist in (0, 1):
        sectors = []
        for sign in (1, -1):
            transfer = None
            for r in range(size):
                idx = masks[:, 0, r, None, None] ^ diff
                col = masks[:, 1, r, None] ^ around ^ twist
                step = (weight[idx] + sign * weight[idx ^ (n - 1)]) * weight[col][:, None, :]
                transfer = step if r == 0 else transfer @ step
            sectors.append(transfer.trace(axis1=1, axis2=2))
        results.extend([(sectors[0] + sectors[1]) / 2, (sectors[0] - sectors[1]) / 2])
    return np.stack(results, axis=1)


def optimal(size, rate):
    rng = np.random.default_rng([SEED, size, rate, 2])
    p = rate / 10000
    n = 2048
    edges = rng.random((n, 2 * size**2)) < p
    masses = np.concatenate([classes(batch, size, p) for batch in np.split(edges, 32)])
    assert masses.min() >= -1e-16
    risks = 1 - masses.max(axis=1) / masses.sum(axis=1)
    return dict(L=size, p=p, trials=n, risk=risks.mean(), stderr=risks.std(ddof=1) / sqrt(n))


def exhaustive():
    n, stars, _ = old.toric_code_data(3)
    masks = stars + [sum(1 << (3 * r) for r in range(3)), sum(1 << (9 + c) for c in range(3))]
    parity = np.array([i.bit_count() % 2 for i in range(1 << n)], np.int32)
    e = np.arange(1 << n)
    label = sum(parity[e & m] << b for b, m in enumerate(masks))
    w = np.array([i.bit_count() for i in range(1 << n)])
    keys = (label >> 9) + 4 * (label & 511)
    count = np.bincount(keys * (n + 1) + w, minlength=2048 * (n + 1)).reshape(512, 4, n + 1)
    active, first = np.unique(label & 511, return_index=True)
    count = count[active]
    minimum = np.argmax(count.sum(axis=1) > 0, axis=1)
    multiplicity = count[np.arange(256), :, minimum]
    sample = (first[:, None] >> np.arange(n)) & 1
    rows = []
    for p in (0.02, 0.05, 0.08, 0.11, 0.14, 0.17, 0.20):
        j = np.arange(n + 1)
        probs = count @ (p**j * (1 - p) ** (n - j))
        z = classes(sample, 3, p)
        # classes() labels are relative to the sampled chain.
        direct = probs[np.arange(256)[:, None], (label[first, None] >> 9) ^ np.arange(4)]
        err = max(
            abs(z / z.sum(axis=1, keepdims=True) - direct / direct.sum(axis=1, keepdims=True)).flat
        )
        random = (probs * multiplicity).sum(axis=1) / multiplicity.sum(axis=1)
        best = np.where(multiplicity > 0, probs, 0).max(axis=1)
        rows.append(
            dict(
                p=p,
                maximum=probs.max(axis=1).sum(),
                random=random.sum(),
                best_tie=best.sum(),
                post_error=err,
                mass_error=abs(probs.sum() - 1),
            )
        )
    return rows


def planar(size):
    b = np.eye(size, dtype=int)[:-1] + np.eye(size, dtype=int)[1:]
    i, j = np.eye(size, dtype=int), np.eye(size - 1, dtype=int)
    x = np.hstack((np.kron(i, b), np.kron(b.T, j)))
    z = np.hstack((np.kron(b, i), np.kron(j, b.T)))
    return tuple([sum(1 << int(k) for k in np.flatnonzero(row)) for row in m] for m in (x, z))


def parameters(size, torus):
    if torus:
        n, x, z = old.toric_code_data(size)
    else:
        x, z = planar(size)
        n = size**2 + (size - 1) ** 2
    assert all((a & b).bit_count() % 2 == 0 for a in x for b in z)
    k = n - len(old.gf2_basis(x)) - len(old.gf2_basis(z))
    # L disjoint representatives of each logical, with mutually dual
    # families. Every nontrivial chain intersects each of the L copies
    # of some dual logical. One straight chain saturates that lower bound.
    rows = [sum(1 << (r * size + c) for c in range(size)) for r in range(size)]
    cols = [sum(1 << (r * size + c) for r in range(size)) for c in range(size)]
    families = [(cols, rows)]
    if torus:
        families.append(([v << size**2 for v in rows], [v << size**2 for v in cols]))
    assert len(families) == k
    for a, (xs, zs) in enumerate(families):
        for reps, checks, opposite in ((xs, x, z), (zs, z, x)):
            rank = len(old.gf2_basis(checks))
            assert len(old.gf2_basis(checks + [u ^ reps[0] for u in reps])) == rank
            assert all(not (u & v).bit_count() % 2 for u in reps for v in opposite)
            assert all((u & v) == 0 for i, u in enumerate(reps) for v in reps[:i])
        for b, (_, dual) in enumerate(families):
            assert all((u & v).bit_count() % 2 == (a == b) for u in xs for v in dual)
    return dict(L=size, torus=torus, n=n, k=k, distance=rows[0].bit_count())


def bounds():
    h = brentq(lambda x: 1 - 2 * old.binary_entropy(x), 0, 0.5, xtol=1e-15)
    terms = []
    for mu, p in [(2.638, 0.0373), (4.684, 0.0114)]:
        t = 1 / (4 * mu * mu)
        terms.append(
            dict(
                mu=mu, limit=t, root=(1 - sqrt(1 - 4 * t)) / 2, paper=p, ratio=4 * mu * mu * p * (1 - p)
            )
        )
    # Maximise the two right sides of Eq. (88), first in sqrt(p), then sqrt(q).
    p = (3 / 40) ** 2
    q = (1 / 20) ** 2
    horizontal = 5 * p * p * (1 / sqrt(p) - 10)
    vertical = 2.5 * p * q * (1 / sqrt(q) - 10)
    # 3 c + 2 s <= 0.00035. Check the endpoints for all first-order terms.
    endpoints = []
    for c, s in [(0.00035 / 3, 0.0), (0.0, 0.00035 / 2)]:
        endpoints.append(
            dict(
                cnot=c,
                storage=s,
                p=5 * c + 7 * s,
                q_without_readout=4 * c + 6 * s,
                p_hook=2 * c + s,
                q_hook=3 * c + 2 * s,
            )
        )
    return dict(
        entropy_root=h,
        delta_from_cited=h - 0.1094,
        within_cited=abs(h - 0.1094) <= 0.0002,
        walks=terms,
        local_4d=6.77**-4,
        single=[p, q],
        hook=[horizontal, vertical],
        corners=endpoints,
    )


def write(path, rows):
    with path.open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(output):
    output.parent.mkdir(parents=True, exist_ok=True)
    data = dict(
        paper_id="doi:10.1063/1.1499754",
        bounds=bounds(),
        exact=exhaustive(),
        parameters=[parameters(n, b) for n in range(2, 8) for b in (False, True)],
    )
    output.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    ml = [optimal(s, p) for s in (3, 5, 7) for p in PERFECT]
    write(output.with_name("optimal.csv"), ml)
    matches = []
    for noisy, sizes, grid, n in (
        (False, (5, 9, 13, 17, 21), PERFECT, 10000),
        (True, (3, 5, 7, 9, 11), NOISY, 6000),
    ):
        for size in sizes:
            matches.extend(mwpm(size, p, noisy, n) for p in grid)
    write(output.with_name("matching.csv"), matches)
    plot(output.with_name("comparison.png"), ml, matches)
    return data


def plot(path, ml, matches):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    f, axes = plt.subplots(1, 3, figsize=(12, 3.55), layout="constrained")
    panel = [
        (ml, "Posterior classes  /  q = 0"),
        ([r for r in matches if r["q"] == 0], "Minimum weight  /  q = 0"),
        ([r for r in matches if r["q"] > 0], "Space and time  /  q = p"),
    ]
    for i, (ax, (values, title)) in enumerate(zip(axes, panel)):
        for size, color in zip(
            sorted({row["L"] for row in values}), ["#22425e", "#148782", "#d07629", "#70449c", "#b53f64"]
        ):
            keep = [row for row in values if row["L"] == size]
            y = np.array([r["risk" if i == 0 else "rate"] for r in keep])
            limits = np.array(
                [
                    (r["low"], r["high"])
                    if i
                    else (r["risk"] - 1.96 * r["stderr"], r["risk"] + 1.96 * r["stderr"])
                    for r in keep
                ]
            )
            ax.errorbar(
                [r["p"] * 100 for r in keep],
                100 * y,
                yerr=100 * abs(limits.T - y),
                color=color,
                label=f"L = {size}",
                marker="o",
                ms=3,
                lw=1.2,
                capsize=2,
            )
        ax.set(title=title, xlabel="Data error probability (%)")
        ax.spines[["right", "top"]].set_visible(False)
        ax.grid(axis="y", alpha=0.25)
        ax.legend(frameon=False, fontsize=8, loc="upper left")
    axes[0].set_ylabel("Logical failure (%)")
    f.savefig(path, dpi=140)
    plt.close(f)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    print(run(parser.parse_args().output)["bounds"])
