"""Finite-step measurement/feedback model from Nie et al., CPL 43, 110602.

The default preserves supplementary S4/S5 (Gaussian innovation approximation).
The optional born_exact rule samples the finite-strength S3 Born distribution.
State is never an observation.
Unspecified boundary/initial mixture conventions are explicit configuration.
"""
from dataclasses import dataclass
from itertools import product

import jax
import jax.numpy as jnp
import numpy as np


@dataclass(frozen=True)
class Config:
    task: str = "ghz4"
    interaction: float = 3.0
    periodic: bool = False
    dt: float = 0.2
    strength: float = 0.3
    gamma_time: float = 1.2
    admixture: float = 0.1
    measurement_rule: str = "s4_s5"

    @property
    def steps(self):
        raw = self.gamma_time / (self.strength * self.dt)
        if abs(raw - round(raw)) > 1e-7:
            raise ValueError("gamma_time must be an integer number of intervals")
        return round(raw)


def kron_all(matrices):
    result = np.ones((1, 1))
    for matrix in matrices:
        result = np.kron(result, matrix)
    return result


def bhm_operators(particles=4, sites=4, interaction=3., periodic=False):
    """Number-conserving Bose–Hubbard matrices shared with the Wu baseline."""
    basis = np.array([n for n in product(range(particles + 1), repeat=sites)
                      if sum(n) == particles])
    indices = {tuple(n): i for i, n in enumerate(basis)}
    hop = np.zeros((len(basis), len(basis)), complex)
    for col, n in enumerate(basis):
        for site in range(sites if periodic else sites - 1):
            other = (site + 1) % sites
            if n[other]:
                moved = n.copy()
                moved[other] -= 1
                moved[site] += 1
                hop[indices[tuple(moved)], col] += np.sqrt((n[site] + 1) * n[other])
    kinetic = -(hop + hop.conj().T)
    potential = np.diag(interaction / 2 * (basis * (basis - 1)).sum(1))
    feedback = np.stack([hop + hop.conj().T, 1j * (hop - hop.conj().T)])
    return basis, indices, kinetic, potential, feedback


def model_arrays(config):
    """Build fixed matrices independently of the batched JAX propagation."""
    if config.task == "bhm":
        basis, indices, kinetic, interaction, feedback = bhm_operators(
            interaction=config.interaction, periodic=config.periodic)
        objective = kinetic + interaction
        drift = objective
        measurements = basis.T
        initial = np.eye(35, dtype=complex)[indices[(1, 1, 1, 1)]]
        defects = [i for i, n in enumerate(basis) if sorted(n) == [0, 1, 1, 2]]
        initial_states = np.vstack([initial, np.eye(35, dtype=complex)[defects]])
        initial_probs = np.r_[1 - config.admixture, np.full(len(defects), config.admixture / len(defects))]
        groups = [kinetic] if config.interaction == 0 else [kinetic, interaction]
    elif config.task in ("ghz4", "ghz22"):
        eye = np.eye(2)
        x = np.array([[0, 1], [1, 0]])
        y = np.array([[0, -1j], [1j, 0]])
        z = np.diag([1., -1.])
        ops = lambda op: np.stack([kron_all([op if i == k else eye for i in range(4)]) for k in range(4)])
        xs, ys, zs = ops(x), ops(y), ops(z)
        if config.task == "ghz4":
            groups = [-sum(zs[i] @ zs[i + 1] for i in range(3)), -kron_all([x] * 4)]
        else:
            groups = [-zs[0] @ zs[1] - zs[2] @ zs[3], -xs[0] @ xs[1] - xs[2] @ xs[3]]
        objective = sum(groups)
        drift = np.zeros((16, 16), complex)  # Parent Hamiltonian is NOT applied.
        feedback = ys
        measurements = np.diagonal(zs, axis1=1, axis2=2)
        initial_states = np.eye(16, dtype=complex)[:1]
        initial_probs = np.ones(1)
    else:
        raise ValueError(config.task)
    energies, vectors = np.linalg.eigh(objective)
    eigensystems = [np.linalg.eigh(group) for group in groups]
    target = vectors[:, 0]
    return dict(drift=drift, objective=objective, feedback=feedback,
                measurements=measurements, target=target, ground_energy=energies[0],
                initial_states=initial_states, initial_probs=initial_probs,
                group_values=np.stack([e[0] for e in eigensystems]),
                group_vectors=np.stack([e[1] for e in eigensystems]),
                group_centers=np.array([np.vdot(target, g @ target).real for g in groups]))


class FeedbackModel:
    def __init__(self, config):
        if config.measurement_rule not in ("s4_s5", "born_exact"):
            raise ValueError(config.measurement_rule)
        self.config = config
        raw = model_arrays(config)
        self.arrays = {k: jnp.asarray(v, dtype=jnp.complex64 if np.iscomplexobj(v) else jnp.float32)
                       for k, v in raw.items()}
        self.beta_dim = len(raw["feedback"])
        self.action_dim = self.beta_dim + 4
        self.obs_dim = 5
        # GHZ feedback terms commute. This fixed common eigenbasis avoids a
        # batched eigendecomposition at every step without changing dynamics.
        if config.task != "bhm":
            ev, vec = np.linalg.eigh(np.array([[0, -1j], [1j, 0]]))
            self.y_vectors = jnp.asarray(kron_all([vec] * 4), jnp.complex64)
            self.y_eigenvalues = jnp.asarray(list(product(ev, repeat=4)), jnp.float32)

    def measure(self, psi, alpha, key):
        """Sample a record and apply its normalized diagonal Kraus operator.

        born_exact samples p(r) = sum_j |psi_j|^2 N(c_j, 1/(8 gamma dt)).
        The sampled mixture index is only an auxiliary random variable: it
        neither projects the state nor enters the controller observation.
        Keeping the original key for Gaussian noise preserves the legacy
        stream; fold_in supplies the extra independent mixture draw.
        """
        c = alpha @ self.arrays["measurements"]
        mean = jnp.sum(jnp.abs(psi) ** 2 * c, axis=-1)
        dw = jax.random.normal(key, mean.shape) * jnp.sqrt(self.config.dt)
        if self.config.measurement_rule == "born_exact":
            index = jax.random.categorical(jax.random.fold_in(key, 1),
                                           jnp.log(jnp.abs(psi)**2), axis=-1)
            center = jnp.take_along_axis(c, index[..., None], axis=-1)[..., 0]
            record = center + dw / (jnp.sqrt(8 * self.config.strength) * self.config.dt)
            exponent = -2 * self.config.strength * self.config.dt * (c - record[..., None])**2
        else:
            # Keep this arithmetic unchanged for archived S4/S5 runs.
            record = mean + dw / (jnp.sqrt(8 * self.config.strength) * self.config.dt)
            centered = c - mean[..., None]
            exponent = (-2 * self.config.strength * self.config.dt * centered**2
                        + jnp.sqrt(2 * self.config.strength) * centered * dw[..., None])
        exponent -= jnp.max(exponent, axis=-1, keepdims=True)
        updated = psi * jnp.exp(exponent)
        updated /= jnp.linalg.norm(updated, axis=-1, keepdims=True)
        return updated, jnp.concatenate([alpha, record[..., None]], axis=-1)

    def reset(self, key, count):
        key_init, key_measure = jax.random.split(key)
        index = jax.random.categorical(key_init, jnp.log(self.arrays["initial_probs"]), shape=(count,))
        psi = self.arrays["initial_states"][index]
        return self.measure(psi, jnp.zeros((count, 4)), key_measure)

    def unitary(self, psi, beta):
        if self.config.task != "bhm":
            vectors = self.y_vectors
            phase = jnp.exp(-1j * self.config.dt * (beta @ self.y_eigenvalues.T))
            return ((psi @ vectors.conj()) * phase) @ vectors.T
        hamiltonian = self.arrays["drift"] + jnp.einsum("bi,ijk->bjk", beta, self.arrays["feedback"])
        values, vectors = jnp.linalg.eigh(hamiltonian)
        coefficients = jnp.einsum("bji,bj->bi", vectors.conj(), psi)
        coefficients *= jnp.exp(-1j * self.config.dt * values)
        return jnp.einsum("bij,bj->bi", vectors, coefficients)

    def score(self, psi):
        energy = jnp.einsum("bi,ij,bj->b", psi.conj(), self.arrays["objective"], psi).real
        fidelity = jnp.abs(psi @ self.arrays["target"].conj()) ** 2
        return energy, fidelity

    def terminal_reward(self, psi, key):
        """One group and ONE projective outcome per trajectory, S10."""
        group_key, outcome_key = jax.random.split(key)
        groups = len(self.arrays["group_values"])
        group = jax.random.randint(group_key, (len(psi),), 0, groups)
        vectors = self.arrays["group_vectors"][group]
        probs = jnp.abs(jnp.einsum("bji,bj->bi", vectors.conj(), psi)) ** 2
        outcome = jax.random.categorical(outcome_key, jnp.log(probs), axis=-1)
        return -(self.arrays["group_values"][group, outcome] - self.arrays["group_centers"][group]) * groups

    def step(self, psi, action, key, terminal):
        key_measure, key_reward = jax.random.split(key)
        psi_after = self.unitary(psi, action[:, :self.beta_dim])
        energy, fidelity = self.score(psi_after)
        reward = jax.lax.cond(terminal, lambda _: self.terminal_reward(psi_after, key_reward),
                              lambda _: jnp.zeros(len(psi)), None)
        # The next weak measurement belongs to the NEXT interval. Do not
        # include its backaction in the terminal score/reward.
        next_psi, next_obs = jax.lax.cond(
            terminal, lambda _: (psi_after, jnp.zeros((len(psi), self.obs_dim))),
            lambda _: self.measure(psi_after, action[:, self.beta_dim:], key_measure), None)
        return next_psi, next_obs, reward, energy, fidelity
