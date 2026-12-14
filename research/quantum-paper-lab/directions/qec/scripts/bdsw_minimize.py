#!/usr/bin/env python3
"""Numerical minimization for BDSW (quant-ph/9604024v2) p. 16, W_{5/8}.

The paper reports: "through a numerical minimization technique we found four
pure states, each having only 0.117 ebits of entanglement, that when mixed
with equal probabilities create the W_{5/8} mixed state".

Here W_{5/8} is the Bell-diagonal state with singlet (Psi^-) weight 5/8 and
1/8 in each of the three other Bell states.  This module performs a genuine
numerical optimization of FOUR equal-weight normalized complex pure states:

    minimize   (1/4) sum_i S( tr_B |psi_i><psi_i| )
    subject to (1/4) sum_i |psi_i><psi_i| = W_{5/8},   <psi_i|psi_i> = 1,

with NO use of the known analytic four/eight-state constructions as starting
points and NO use of the paper's 0.117 as a target (it is only compared with
afterwards, against the exact reference E_F(W_{5/8}) = H((4+sqrt(15))/8)).

Coverage claim
--------------
Every equal-weight pure-state ensemble {|psi_i>} with (1/4) sum |psi_i><psi_i|
= W is a 4x4 matrix M = [|psi_1> ... |psi_4>] satisfying M M^+ = 4W and
diag(M^+ M) = 1 (unit columns).  With R = sqrt(4W) (positive definite), the
polar form gives M = R U for a unique unitary U.  The map U -> M parametrizes the set
of ensembles surjectively (up to the four per-column phases, which leave every
projector and hence the cost invariant), and every unitary is exp(K) for an
anti-Hermitian K, i.e. 16 real Lie-algebra coordinates.
Therefore the parametrization covers ALL solutions.

Legacy cross references: `werner_example` in bdsw_hashing.py and
`formation`/`simulate` in bbpssw.py.

Requires: Python 3.11, NumPy 1.26.4, SciPy 1.12.0.
"""

import math

import numpy as np
from scipy.linalg import expm
from scipy.optimize import minimize

from bbpssw import werner

PAPER_ID = "quant-ph/9604024"
F_SINGLET = 5.0 / 8.0
SEED = 20261214
N_STARTS = 16
MAX_ITER = 500

PAPER_CLAIM = 0.117          # quoted in the paper
CLAIM_TOL = 0.0005           # +/- 0.0005 judgement against 0.117
LOWER_BOUND_TOL = 1e-9       # agreement with the exact E_F(W_{5/8})
FEAS_TOL = 1e-12             # normalization / mixture maximum difference

W_TARGET = werner(F_SINGLET)


def _herm_sqrt(rho):
    """Hermitian positive-(semi)definite square root."""
    w, v = np.linalg.eigh(rho)
    return (v * np.sqrt(np.clip(w, 0.0, None))) @ v.conj().T


def analytic_reference():
    """Exact E_F(W_{5/8}) = H((4+sqrt(15))/8) obtained from the concurrence.

    Bell-diagonal 2-qubit state: rho~ = rho, R = sqrt(sqrt(rho) rho~ sqrt(rho))
    = rho (eigenvalues 5/8, 1/8, 1/8, 1/8), so C = 5/8-3/8 = 1/4, and
    E_F = H((1+sqrt(1-C^2))/2) = H((4+sqrt(15))/8).
    """
    c = 2 * F_SINGLET - 1
    z = 0.5 * (1 + math.sqrt(1 - c*c))
    return -z*math.log2(z) - (1-z)*math.log2(1-z), c


ANALYTIC_REF, _CONCURRENCE = analytic_reference()


def _anti_hermitian(x):
    """16 real parameters -> 4x4 anti-Hermitian K.

    Block layout: first four entries give the imaginary diagonal; then each
    strictly-upper-triangular pair (a, b) gives  K[r,c]=a+ib,  K[c,r]=-a+ib,
    so that K^+ = -K exactly.
    """
    k = np.zeros((4, 4), complex)
    k[np.diag_indices(4)] = 1j * x[:4]
    idx = 4
    for r in range(4):
        for c in range(r + 1, 4):
            a, b = x[idx], x[idx + 1]
            k[r, c] = a + 1j * b
            k[c, r] = -a + 1j * b
            idx += 2
    return k


_R = _herm_sqrt(4.0 * W_TARGET)


def decompose(x):
    """Return (M, norms_sq, Phi).

    M   = sqrt(4W) exp(K(x)) : 4x4 complex, columns are the unnormalized
          states, exactly M M^+ = 4W for every x.
    norms_sq = |column|^2 (4 real).
    Phi = normalized columns (unit vectors whenever used for the cost).
    """
    u = expm(_anti_hermitian(x))
    m = _R @ u
    norms_sq = np.real(np.einsum("ij,ij->j", m.conj(), m))
    norms_sq = np.maximum(norms_sq, 1e-12)
    phi = m / np.sqrt(norms_sq)[None, :]
    return m, norms_sq, phi


def reduced_entropies(phi):
    """Per-column entanglement = S(tr_B |psi><psi|) in bits (Schmidt)."""
    ent = np.zeros(phi.shape[1])
    for i in range(phi.shape[1]):
        a = phi[:, i].reshape(2, 2)
        s = np.linalg.svd(a, compute_uv=False)
        p = np.clip(s * s, 0.0, None)
        p = p[p > 0.0]
        ent[i] = -np.dot(p, np.log2(p))
    return ent


def objective(x):
    _, _, phi = decompose(x)
    return float(reduced_entropies(phi).mean())


def constraints_residual(x):
    """Independent normalization defects.

    g_i = |column_i|^2 - 1 for i = 0,1,2.  The fourth is implied because
    sum_i |column_i|^2 = tr(4W) = 4, so g_3 = -(g_0 + g_1 + g_2).  This keeps
    the constraint Jacobian full row rank (the full 4-row version is linearly
    dependent and can make the SQP subproblem singular).
    """
    _, norms_sq, _ = decompose(x)
    return norms_sq[:3] - 1.0


def mixing_error(phi):
    mix = phi @ phi.conj().T / 4.0
    return float(np.max(np.abs(mix - W_TARGET)))


def normalization_error(phi):
    return float(np.max(np.abs(np.real(np.einsum("ij,ij->j", phi.conj(), phi)) - 1.0)))


def generate_starts(seed=SEED, n_starts=N_STARTS):
    rng = np.random.default_rng(seed)
    return [rng.normal(0.0, 0.5, size=16) for _ in range(n_starts)]


def run_start(x0, max_iter=MAX_ITER):
    res = minimize(objective, x0, method="SLSQP",
                   constraints={"type": "eq", "fun": constraints_residual},
                   options={"maxiter": int(max_iter), "ftol": 1e-13, "eps": 1e-8})
    _, norms_sq, phi = decompose(res.x)
    ent = reduced_entropies(phi)
    norm_err = normalization_error(phi)
    mix_err = mixing_error(phi)
    column_err = float(np.max(abs(norms_sq - 1)))
    return dict(x0=x0.tolist(), solver_success=bool(res.success), solver_nit=int(res.nit),
                solver_message=str(res.message), evaluations=int(res.nfev),
                final_cost=float(ent.mean()), per_state_entropy=ent.tolist(),
                column_defect=column_err, normalization_max_diff=norm_err, mixing_max_diff=mix_err,
                feasible=max(norm_err, mix_err, column_err) <= FEAS_TOL,
                state_real=phi.T.real.tolist(), state_imag=phi.T.imag.tolist())


def evaluate(seed=SEED, n_starts=N_STARTS, max_iter=MAX_ITER):
    runs = []
    for i, start in enumerate(generate_starts(seed, n_starts), 1):
        try:
            result = run_start(start, max_iter)
        except (ValueError, ArithmeticError, np.linalg.LinAlgError) as exc:
            result = dict(x0=start.tolist(), solver_success=False, feasible=False,
                          solver_message=str(exc))
        runs.append(dict(start=i, **result))
    successful = [r for r in runs if r["feasible"] and r["solver_success"]]
    best = None
    if successful:
        selected = min(successful, key=lambda r: r["final_cost"])
        diff = [s - PAPER_CLAIM for s in selected["per_state_entropy"]]
        delta = selected["final_cost"] - ANALYTIC_REF
        best = dict(**selected, average_entropy=selected["final_cost"],
                    differences_per_state=diff, claim_matches=all(abs(d) <= CLAIM_TOL for d in diff),
                    delta_vs_reference=delta, reference_passed=abs(delta) <= LOWER_BOUND_TOL)
    return dict(paper_id=PAPER_ID, seed=seed, n_starts=n_starts, max_iter_per_start=max_iter,
                tolerances=dict(claim=PAPER_CLAIM, claim_abs=CLAIM_TOL,
                                lower_bound=LOWER_BOUND_TOL, feasibility=FEAS_TOL),
                analytic_reference=ANALYTIC_REF, runs=runs, best=best,
                summary=dict(n_runs=len(runs), n_successful=len(successful),
                             n_feasible=sum(r["feasible"] for r in runs)))


if __name__ == "__main__":
    import json
    print(json.dumps(evaluate(), indent=2, allow_nan=False))
