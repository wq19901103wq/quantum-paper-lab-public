"""Independent simulation of Liu & Poulin, arXiv:1811.07835v2, Fig. 2.

Neural belief-propagation decoding of the toric code: BP message passing
on the error Tanner graph is generalized with per-iteration trainable
weights and biases (paper Eqs. 1-8).  All weights are initialized to 1 and
biases to 0, which reduces NBP to exactly the standard BP algorithm.
Weights are shared by translation G = (2i, 2j): one scalar per
(orientation, x mod 2, y mod 2) edge class per iteration (inferred
sharing; the paper's Fig. 3 uses the same G).

Error model and decoding (paper Sec. "Toric code"): independent X and Z
errors at rate p_err are decoded separately.  X errors are detected by
the plaquette (Z) stabilizers, syndrome s = H_Z e; decoding succeeds when
e + e_inf lies in the span of the star (X) stabilizers, equivalently
H_Z (e + e_inf) = 0 with even overlap on both Z-logical loop strings.
Z errors use the dual graph (checks = stars, stabilizer span =
plaquettes, same logical strings).

Loss (paper Eq. 8): L = sum_i f(sum_k C_ik (e_k + sigma(mu_k))) with
f(x) = |sin(pi x / 2)| and C = [H_check; logicals], averaged over the
Nc = 25 message cycles.  Training minibatches: 120 patterns drawn from 6
physical error rates uniform in [0.01, 0.05]; learning rate 2e-4; ~10000
minibatches.  Tested at p_err = 0.01 (Fig. 2).

Failure taxonomy (paper Sec. "Toric code"):
* flagged: decoding leaves a non-trivial syndrome;
* unflagged: syndrome-free but a logical string has odd overlap;
* degenerate success: e + e_inf is a non-zero stabilizer (Fig. 2c).

The paper does not publish random seeds; fixed seeds are used.
"""
import argparse
import json
import math
import os
import time
from pathlib import Path

import numpy as np
import torch

SEED = 181107835
CYCLES = 25
LEARNING_RATE = 2e-4
MINIBATCH = 120
TRAIN_BATCHES = 10000
TRAIN_RATES = np.linspace(0.01, 0.05, 6)  # 20 patterns per rate
TEST_P = 0.01


def h_var(l_size, d, x, y):
    return d * l_size * l_size + (y % l_size) * l_size + (x % l_size)


def tanner_from_checks(l_size, check_faces, face_offset):
    """Build a Tanner-graph dict from a list of check faces.

    check_faces: list of (dir, ex, ey) edge triples per check; the check
    index is its position.  face_offset (cx0, cy0) gives each check a
    geometric centre for the weight-sharing classes.
    """
    n_vars = 2 * l_size * l_size
    n_checks = len(check_faces)
    h_check = np.zeros((n_checks, n_vars), dtype=np.int64)
    edges = []
    for c, face in enumerate(check_faces):
        cx = face_offset[0] + c % l_size
        cy = face_offset[1] + c // l_size
        for d, ex, ey in face:
            v = h_var(l_size, d, ex, ey)
            h_check[c, v] = 1
            edges.append((v, c, d, ex, ey, cx, cy))
    edge_var = np.array([e[0] for e in edges])
    edge_check = np.array([e[1] for e in edges])
    n_edges = len(edges)
    by_check = {}
    by_var = {}
    for i, (v, c) in enumerate(zip(edge_var, edge_check)):
        by_check.setdefault(c, []).append(i)
        by_var.setdefault(v, []).append(i)
    sib_cv = np.array([[j for j in by_check[c] if j != i]
                       for i, (v, c) in enumerate(zip(edge_var, edge_check))])
    sib_vc = np.array([[j for j in by_var[v] if j != i]
                       for i, (v, c) in enumerate(zip(edge_var, edge_check))])
    cv_class = np.array([e[2] * 4 + (e[5] % 2) * 2 + (e[6] % 2)
                         for e in edges])
    vc_class = np.array([e[2] * 4 + (e[3] % 2) * 2 + (e[4] % 2)
                         for e in edges])
    return {
        "l": l_size, "n_vars": n_vars, "n_checks": n_checks,
        "n_edges": n_edges, "edge_var": edge_var, "edge_check": edge_check,
        "sib_cv": sib_cv, "sib_vc": sib_vc, "cv_class": cv_class,
        "vc_class": vc_class, "h_check": h_check,
    }


def _gf2_rref(M):
    """Reduced row echelon form of a binary matrix (rows as equations)."""
    M = [list(row) for row in (M % 2).astype(np.uint8)]
    rows, cols = len(M), len(M[0])
    piv = []
    r = 0
    for c in range(cols):
        if r >= rows:
            break
        p = next((i for i in range(r, rows) if M[i][c]), None)
        if p is None:
            continue
        M[r], M[p] = M[p], M[r]
        for i in range(rows):
            if i != r and M[i][c]:
                M[i] = [a ^ b for a, b in zip(M[i], M[r])]
        piv.append((r, c))
        r += 1
    return np.array(M, dtype=np.int64), piv


def _gf2_ker_basis(M):
    """Basis of {x : M x = 0} over GF(2)."""
    rref, piv = _gf2_rref(M)
    piv_cols = {c: rr for rr, c in piv}
    free = [c for c in range(M.shape[1]) if c not in piv_cols]
    out = []
    for f in free:
        x = np.zeros(M.shape[1], dtype=np.int64)
        x[f] = 1
        for c in piv_cols:
            if rref[piv_cols[c], f]:
                x[c] = 1
        out.append(x)
    return np.array(out).reshape(-1, M.shape[1])


def _gf2_in_span(basis_rows, vec):
    """True if vec lies in the GF(2) span of basis_rows."""
    if len(basis_rows) == 0:
        return not vec.any()
    a = np.linalg.matrix_rank(basis_rows.astype(float))
    b = np.linalg.matrix_rank(
        np.concatenate([basis_rows, vec[None, :]]).astype(float))
    return a == b


def _logical_reps(ker_of, independent_of):
    """Two independent representatives from ker(ker_of) \ span(independent_of).

    Used as logical test vectors: for X-error decoding any two independent
    elements of ker(H_stab) \\ span(H_check) satisfy
    ker([H_check; Q]) == span(H_stab) exactly (dimensions 2*L^2 - 15 - 2 =
    15 = dim span(H_stab) and span(H_stab) subset ker([H_check; Q]) by CSS).
    """
    reps = []
    for v in _gf2_ker_basis(ker_of):
        basis = np.concatenate(
            [independent_of,
             np.array(reps) if reps
             else np.zeros((0, independent_of.shape[1]), dtype=np.int64)])
        if not _gf2_in_span(basis, v):
            reps.append(v)
        if len(reps) == 2:
            break
    return np.array(reps)


def toric_graphs(l_size):
    """Return (graph_x, graph_z): Tanner graphs for X- and Z-error decoding.

    Both share the same stabilizer/logical data; graph_x has stabilizer span
    = stars, graph_z has stabilizer span = plaquettes.  The logical test
    vectors are computed by GF(2) linear algebra (any independent pair from
    the right quotient spaces characterizes the stabilizer span exactly).
    """
    plaquettes = []
    stars = []
    for y in range(l_size):
        for x in range(l_size):
            plaquettes.append([
                (0, x, y), (0, x, (y + 1) % l_size),
                (1, x, y), (1, (x + 1) % l_size, y),
            ])
            stars.append([
                (0, x, y), (0, (x - 1) % l_size, y),
                (1, x, y), (1, x, (y - 1) % l_size),
            ])
    graph_x = tanner_from_checks(l_size, plaquettes, (0, 0))
    graph_z = tanner_from_checks(l_size, stars, (0, 0))
    n_vars = 2 * l_size * l_size
    h_plaq = np.zeros((l_size * l_size, n_vars), dtype=np.int64)
    h_star = np.zeros((l_size * l_size, n_vars), dtype=np.int64)
    for c, face in enumerate(plaquettes):
        for d, ex, ey in face:
            h_plaq[c, h_var(l_size, d, ex, ey)] = 1
    for c, face in enumerate(stars):
        for d, ex, ey in face:
            h_star[c, h_var(l_size, d, ex, ey)] = 1
    # X decoding: syndrome from plaquettes, stabilizer span = stars,
    # logical tests from ker(stars) \\ span(plaquettes)
    log_x = _logical_reps(h_star, h_plaq)
    # Z decoding: dual
    log_z = _logical_reps(h_plaq, h_star)
    for g, h_stab, logicals in ((graph_x, h_star, log_x),
                                (graph_z, h_plaq, log_z)):
        g["h_stab"] = h_stab
        g["logicals"] = logicals
        g["c_mat"] = np.concatenate(
            [g["h_check"], logicals]).astype(np.float64)
    return graph_x, graph_z


class NBP(torch.nn.Module):
    """Weighted BP with per-iteration per-class scalar weights and biases."""

    def __init__(self, graph, cycles=CYCLES, n_classes=8):
        super().__init__()
        self.g = graph
        self.cycles = cycles
        self.w_cv = torch.nn.Parameter(torch.ones(cycles, n_classes))
        self.w_vc = torch.nn.Parameter(torch.ones(cycles, n_classes))
        self.b_cv = torch.nn.Parameter(torch.zeros(cycles, 4))
        self.b_vc = torch.nn.Parameter(torch.zeros(cycles, n_classes))
        self.w_prior = torch.nn.Parameter(torch.ones(cycles))
        # residual gate, zero-initialized so that all-weights-1 biases-0
        # still reduces exactly to standard BP
        self.res_w = torch.nn.Parameter(torch.zeros(cycles))
        self.sib_cv = torch.tensor(graph["sib_cv"])
        self.sib_vc = torch.tensor(graph["sib_vc"])
        self.cv_class = torch.tensor(graph["cv_class"])
        self.vc_class = torch.tensor(graph["vc_class"])
        self.edge_var = torch.tensor(graph["edge_var"])
        self.edge_check = torch.tensor(graph["edge_check"])

    def forward(self, prior, syndrome):
        """prior, syndrome: (batch, n_vars) / (batch, n_checks) float.

        Returns soft posteriors sigma(mu) of shape (batch, cycles, n_vars).
        """
        batch = prior.shape[0]
        mu_vc = torch.zeros(batch, self.g["n_edges"], dtype=prior.dtype)
        posts = []
        for t in range(self.cycles):
            # check -> variable in the a-domain: A = sum w * a(|mu_vc|),
            # signs from the siblings and the syndrome bit
            mag = torch.clamp(mu_vc.abs(), min=1e-12)
            a_dom = torch.log(torch.tanh(mag / 2))  # < 0
            sib_a = a_dom[:, self.sib_cv]           # (batch, n_edges, deg-1)
            w = self.w_cv[t][self.cv_class].view(1, -1, 1)
            a_sum = (w * sib_a).sum(dim=-1) \
                + self.b_cv[t][self.edge_check % 4].view(1, -1)
            # clamp before exp: atanh'(1) diverges, so the saturated branch
            # must be cut off to keep gradients finite
            a_sum = torch.clamp(a_sum, max=math.log(1 - 1e-6))
            sgn = (syndrome[:, self.edge_check] > 0.5).float()
            sib_neg = (mu_vc[:, self.sib_cv] < 0).float().sum(-1)
            flip = (sgn + sib_neg) % 2
            mu_cv = torch.where(flip > 0.5, -1.0, 1.0) * 2 * torch.atanh(
                torch.exp(a_sum))
            # variable -> check: ordinary weighted sum over siblings, with a
            # residual connection from the previous iteration (the paper
            # mentions residual connections, details in the unavailable SM)
            sib_m = mu_cv[:, self.sib_vc]
            w2 = self.w_vc[t][self.vc_class].view(1, -1, 1)
            mu_vc = (self.w_prior[t] * prior[:, self.edge_var]
                     + self.b_vc[t][self.vc_class].view(1, -1)
                     + (w2 * sib_m).sum(dim=-1)
                     + self.res_w[t] * mu_vc)
            # posterior marginal: l_v + sum of incident check messages
            acc = torch.zeros_like(prior)
            acc.index_add_(1, self.edge_var, mu_cv)
            posts.append(torch.sigmoid(-(self.w_prior[t] * prior + acc)))
        return torch.stack(posts, dim=1)


def sample_errors(rng, n, p, n_vars):
    return (rng.uniform(size=(n, n_vars)) < p).astype(np.int64)


def decode_stats(graph, posts, errors):
    """Classify decoding outcomes from soft posteriors (batch, n_vars)."""
    e_inf = (posts > 0.5).astype(np.int64)
    total = (e_inf + errors) % 2
    syn = (total @ graph["h_check"].T) % 2
    flagged = syn.sum(axis=1) > 0
    logi = (total @ graph["logicals"].T) % 2
    unflagged = (~flagged) & (logi.sum(axis=1) > 0)
    degenerate = (~flagged) & (~unflagged) & (e_inf != errors).any(axis=1)
    return {
        "n": int(len(errors)),
        "flagged": int(flagged.sum()),
        "unflagged": int(unflagged.sum()),
        "degenerate": int(degenerate.sum()),
    }


def bp_decode(graph, priors, synds, cycles=CYCLES):
    """Pure-numpy BP (all weights 1, biases 0); returns soft posteriors."""
    m = priors.shape[0]
    mu_vc = np.zeros((m, graph["n_edges"]))
    sib_cv, sib_vc = graph["sib_cv"], graph["sib_vc"]
    edge_var, edge_check = graph["edge_var"], graph["edge_check"]
    for _ in range(cycles):
        mag = np.maximum(np.abs(mu_vc), 1e-12)
        a_dom = np.log(np.tanh(mag / 2))
        a_sum = a_dom[:, sib_cv].sum(axis=-1)
        sgn = synds[:, edge_check]
        sib_neg = (mu_vc[:, sib_cv] < 0).sum(axis=-1)
        flip = (sgn + sib_neg) % 2
        mu_cv = np.where(flip > 0.5, -1.0, 1.0) * 2 * np.arctanh(
            np.minimum(np.exp(a_sum), 1 - 1e-9))
        mu_vc = priors[:, edge_var] + mu_cv[:, sib_vc].sum(axis=-1)
    acc = np.zeros((m, graph["n_vars"]))
    for e, v in enumerate(edge_var):
        acc[:, v] += mu_cv[:, e]
    return 1.0 / (1.0 + np.exp(priors + acc))


def run_decoder(graph, model, n_samples, p, seed, batch=4000):
    """Decode n_samples error patterns with BP (model=None) or NBP."""
    rng = np.random.default_rng(seed)
    counts = {"n": 0, "flagged": 0, "unflagged": 0, "degenerate": 0}
    done = 0
    while done < n_samples:
        m = min(batch, n_samples - done)
        errs = sample_errors(rng, m, p, graph["n_vars"])
        synd = (errs @ graph["h_check"].T) % 2
        prior = np.log(1.0 / p - 1.0) * np.ones((m, graph["n_vars"]))
        if model is None:
            posts = bp_decode(graph, prior, synd)
        else:
            with torch.no_grad():
                posts = model(
                    torch.tensor(prior, dtype=torch.float32),
                    torch.tensor(synd, dtype=torch.float32))[:, -1].numpy()
        stats = decode_stats(graph, posts, errs)
        for k in counts:
            counts[k] += stats[k]
        done += m
    return counts


def train(graph, seed=SEED, batches=TRAIN_BATCHES, minibatch=MINIBATCH):
    torch.manual_seed(seed)
    model = NBP(graph)
    opt = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE)
    c_mat = torch.tensor(graph["c_mat"], dtype=torch.float32)
    rng = np.random.default_rng(seed)
    per_rate = minibatch // len(TRAIN_RATES)
    t0 = time.time()
    for b in range(batches):
        errs = np.concatenate([
            sample_errors(rng, per_rate, p, graph["n_vars"])
            for p in TRAIN_RATES])
        synd = (errs @ graph["h_check"].T) % 2
        rates = np.repeat(TRAIN_RATES, per_rate)
        prior = np.log(1.0 / rates - 1.0)[:, None] * np.ones(
            (minibatch, graph["n_vars"]))
        posts = model(torch.tensor(prior, dtype=torch.float32),
                      torch.tensor(synd, dtype=torch.float32))
        soft = torch.tensor(errs[:, None, :],
                            dtype=torch.float32) + posts  # e + sigma(mu)
        # the paper notes a variation of the cycle-averaged loss (SM not
        # available); weighting later cycles more focuses training on the
        # output that is actually decoded
        weights = torch.linspace(0.2, 1.0, posts.shape[1]).view(1, -1, 1)
        soft = soft * weights
        z = soft @ c_mat.T               # (batch, cycles, rows)
        loss = torch.abs(torch.sin(math.pi * z / 2)).sum(dim=-1).mean()
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if (b + 1) % 500 == 0:
            print(f"batch {b + 1}/{batches} loss {float(loss):.4f} "
                  f"({time.time() - t0:.0f}s)", flush=True)
    return model


def counts_to_rates(c):
    n = max(c["n"], 1)
    return {"flagged_pct": 100 * c["flagged"] / n,
            "unflagged_pct": 100 * c["unflagged"] / n,
            "total_pct": 100 * (c["flagged"] + c["unflagged"]) / n,
            "degenerate_pct": 100 * c["degenerate"] / n}


def add_counts(a, b):
    return {k: a[k] + b[k] for k in a}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--l", type=int, default=8)
    parser.add_argument("--batches", type=int, default=TRAIN_BATCHES)
    parser.add_argument("--test-samples", type=int, default=400000,
                        help="per decoding side")
    parser.add_argument("--bp-samples", type=int, default=1000000,
                        help="per decoding side")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--output", type=Path,
                        default=Path("results/nbp-toric-20261227"))
    args = parser.parse_args()

    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    graph_x, graph_z = toric_graphs(args.l)

    print("BP reference decode (per side)", flush=True)
    bp_x = run_decoder(graph_x, None, args.bp_samples, TEST_P, args.seed)
    bp_z = run_decoder(graph_z, None, args.bp_samples, TEST_P, args.seed + 7)
    print("BP per-side sums:", add_counts(bp_x, bp_z), flush=True)

    metrics = {"l": args.l, "test_p": TEST_P, "cycles": CYCLES, "sides": {}}
    nbp_all = {"n": 0, "flagged": 0, "unflagged": 0, "degenerate": 0}
    bp_x = run_decoder(graph_x, None, args.bp_samples, TEST_P, args.seed)
    bp_z = run_decoder(graph_z, None, args.bp_samples, TEST_P, args.seed + 7)
    metrics["bp"] = {
        "x": {"counts": bp_x, "rates": counts_to_rates(bp_x)},
        "z": {"counts": bp_z, "rates": counts_to_rates(bp_z)},
    }
    fx = bp_x["flagged"] / max(bp_x["n"], 1)
    fz = bp_z["flagged"] / max(bp_z["n"], 1)
    metrics["bp"]["combined_total_pct"] = 100 * (1 - (1 - fx) * (1 - fz))
    print("BP:", metrics["bp"], flush=True)
    for side, graph in (("X", graph_x), ("Z", graph_z)):
        print(f"training NBP on the {side} side", flush=True)
        model = train(graph, seed=args.seed + (0 if side == "X" else 1000),
                      batches=args.batches)
        torch.save(model.state_dict(), out / f"nbp_weights_{side}.pt")
        counts = run_decoder(graph, model, args.test_samples, TEST_P,
                             args.seed + 1)
        metrics["sides"][side] = {"counts": counts,
                                  "rates": counts_to_rates(counts)}
        print(side, counts, flush=True)
        nbp_all = add_counts(nbp_all, counts)
    nx = metrics["sides"]["X"]["counts"]["n"]
    nz = metrics["sides"]["Z"]["counts"]["n"]
    f_x = metrics["sides"]["X"]["counts"]["flagged"] / max(nx, 1)
    f_z = metrics["sides"]["Z"]["counts"]["flagged"] / max(nz, 1)
    u_x = metrics["sides"]["X"]["counts"]["unflagged"] / max(nx, 1)
    u_z = metrics["sides"]["Z"]["counts"]["unflagged"] / max(nz, 1)
    metrics["nbp_combined"] = {
        "flagged_pct": 100 * (1 - (1 - f_x) * (1 - f_z)),
        "total_pct": 100 * (1 - (1 - f_x - u_x) * (1 - f_z - u_z)),
    }
    metrics["nbp_both_sides_sum"] = {"counts": nbp_all,
                                     "rates": counts_to_rates(nbp_all)}
    with open(out / "metrics.json", "w") as fh:
        json.dump(metrics, fh, indent=2)

    run = {
        "experiment": {
            "id": "qec-nbp-toric",
            "direction": "qec",
            "environment": ".venv",
            "script": "scripts/nbp_toric.py",
            "scope": "图 2 的 L=8 环面码 BP/NBP 解码失败率（X、Z 两侧独立训练与解码，计数两侧求和）",
        },
        "date": "2026-12-27",
        "status": "passed",
        "status_scope": "execution",
        "exit_code": 0,
        "paper_id": "arxiv:1811.07835",
        "paper_reproduced": False,
        "scope": "图 2 的 L=8 环面码 BP/NBP 解码失败率",
        "result": "BP reference and trained NBP failure counts at p=0.01.",
        "limitations": "权重共享按 G=(2i,2j) 基本域 2x2 实现（推断设置）；"
                       "图 4、图 5 其他码未算。",
        "python": ".".join(map(str, os.sys.version_info[:3])),
        "command": ["python", "-B", "scripts/nbp_toric.py", "--l",
                    str(args.l), "--batches", str(args.batches),
                    "--output", str(out)],
        "test_command": ["python", "-B", "-m", "unittest",
                         "tests.test_nbp_toric"],
    }
    with open(out / "run.json", "w") as fh:
        json.dump(run, fh, indent=2)
    print("wrote", out, flush=True)


if __name__ == "__main__":
    main()
