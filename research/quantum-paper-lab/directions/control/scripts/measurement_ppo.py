"""Recurrent continuous-action PPO, adapted from PureJaxRL (Apache-2.0).

Sequence minibatching, GAE and clipped losses follow ppo_rnn.py, commit
31756b197773a52db763fdbe6d635e4b46522a73. Physics and architecture settings
are from Nie et al.; choices not specified there are listed in the comparison.
Each rollout is one complete episode, so recurrent carries start at zero.
"""
from dataclasses import dataclass
from functools import partial

import flax.linen as nn
from flax.training.train_state import TrainState
import jax
import jax.numpy as jnp
import numpy as np
import optax


@dataclass(frozen=True)
class PPOConfig:
    envs: int = 512
    updates: int = 20000
    epochs: int = 4
    minibatches: int = 4
    learning_rate: float = 5e-5
    discount: float = .995
    gae_lambda: float = .95
    actor_clip: float = .05
    value_clip: float = .5
    value_coefficient: float = 1.
    max_grad_norm: float = .3
    action_rule: str = "mean_clip"
    # Local exploration diagnostic, disabled for the paper-setting runs.
    feedback_std_floor: float = 0.


class ScannedGRU(nn.Module):
    @partial(nn.scan, variable_broadcast="params", in_axes=0, out_axes=0,
             split_rngs={"params": False})
    @nn.compact
    def __call__(self, carry, inputs):
        return nn.GRUCell(features=128)(carry, inputs)


class ActorCritic(nn.Module):
    action_dim: int
    action_rule: str
    feedback_dim: int = 0
    feedback_std_floor: float = 0.

    @nn.compact
    def __call__(self, hidden, observations):
        dense = lambda n, gain: nn.Dense(n, kernel_init=nn.initializers.orthogonal(gain),
                                         bias_init=nn.initializers.zeros)
        # Supplement says linear embedding; unlike stock PureJaxRL this has
        # no ReLU before GRU. The unspecified embedding width is 128.
        embedded = dense(128, np.sqrt(2))(observations)
        hidden, features = ScannedGRU()(hidden, embedded)
        actor = nn.relu(dense(256, np.sqrt(2))(features))
        actor = nn.relu(dense(128, np.sqrt(2))(actor))
        mean = dense(self.action_dim, .01)(actor)
        log_std = jnp.clip(dense(self.action_dim, .01)(actor), -5., 2.)
        if self.feedback_std_floor > 0:
            # Apply in the distribution itself: rollout and PPO likelihood
            # use the same floor. Measurement channels are unaffected.
            # Below the floor the variance gradient is zero; means still learn.
            log_std = log_std.at[..., :self.feedback_dim].set(jnp.maximum(
                log_std[..., :self.feedback_dim], np.log(self.feedback_std_floor)))
        if self.action_rule == "mean_clip":
            mean = 5 * jnp.tanh(mean)
        critic = nn.relu(dense(256, np.sqrt(2))(features))
        critic = nn.relu(dense(128, np.sqrt(2))(critic))
        value = dense(1, 1.)(critic)[..., 0]
        return hidden, mean, log_std, value


def log_probability(raw, mean, log_std, rule):
    terms = -.5 * ((raw - mean) * jnp.exp(-log_std))**2 - log_std - .5 * np.log(2 * np.pi)
    if rule == "squashed":
        # Stable log |d (5*tanh(x)) / dx|, using the SAME raw action for both
        # policies; no inverse tanh near saturation.
        terms -= np.log(5.) + 2 * (np.log(2.) - raw - jax.nn.softplus(-2 * raw))
    return terms.sum(-1)


def physical_action(raw, rule):
    return 5 * jnp.tanh(raw) if rule == "squashed" else jnp.clip(raw, -5., 5.)


def generalized_advantage(rewards, values, config):
    """Complete finite trajectories: the value beyond the terminal step is 0."""
    def backward(carry, inputs):
        gae, next_value = carry
        reward, value = inputs
        delta = reward + config.discount * next_value - value
        gae = delta + config.discount * config.gae_lambda * gae
        return (gae, value), gae
    zeros = jnp.zeros_like(values[0])
    _, advantages = jax.lax.scan(backward, (zeros, zeros), (rewards, values), reverse=True)
    return advantages, advantages + values


class PPO:
    def __init__(self, model, config):
        if config.envs % config.minibatches:
            raise ValueError("envs must be divisible by minibatches")
        if config.action_rule not in ("mean_clip", "squashed"):
            raise ValueError(config.action_rule)
        if not 0 <= config.feedback_std_floor <= np.exp(2.):
            raise ValueError("feedback_std_floor must be in [0, exp(2)]")
        self.model, self.config = model, config
        self.network = ActorCritic(model.action_dim, config.action_rule,
                                   model.beta_dim, config.feedback_std_floor)
        self.update = jax.jit(self._update)
        self.evaluate = jax.jit(self._evaluate, static_argnames=("count", "zero", "deterministic"))

    def initialize(self, key):
        params = self.network.init(key, jnp.zeros((self.config.envs, 128)),
                                   jnp.zeros((1, self.config.envs, self.model.obs_dim)))
        c = self.config
        def schedule(count):
            completed = count // (c.epochs * c.minibatches)
            return c.learning_rate * jnp.maximum(0., 1 - completed / c.updates)
        tx = optax.chain(optax.clip_by_global_norm(c.max_grad_norm), optax.adam(schedule, eps=1e-5))
        return TrainState.create(apply_fn=self.network.apply, params=params, tx=tx)

    def rollout(self, params, key, count, zero=False, deterministic=False):
        key, reset_key = jax.random.split(key)
        psi, obs = self.model.reset(reset_key, count)
        hidden = jnp.zeros((count, 128))
        def advance(carry, t):
            psi, obs, hidden, rng = carry
            rng, action_key, dynamics_key = jax.random.split(rng, 3)
            hidden, mean, log_std, value = self.network.apply(params, hidden, obs[None])
            mean, log_std, value = mean[0], log_std[0], value[0]
            # Mean-action evaluation is a diagnostic only. Keep key splitting
            # identical so both modes share initial states and Wiener draws.
            raw = mean if deterministic else mean + jnp.exp(log_std) * jax.random.normal(action_key, mean.shape)
            action = jnp.zeros_like(raw) if zero else physical_action(raw, self.config.action_rule)
            logp = log_probability(raw, mean, log_std, self.config.action_rule)
            next_psi, next_obs, reward, energy, fidelity = self.model.step(
                psi, action, dynamics_key, t == self.model.config.steps - 1)
            batch = dict(obs=obs, action=raw, logp=logp, value=value, reward=reward,
                         energy=energy, fidelity=fidelity, control=action, log_std=log_std)
            return (next_psi, next_obs, hidden, rng), batch
        carry, trajectory = jax.lax.scan(advance, (psi, obs, hidden, key), jnp.arange(self.model.config.steps))
        return carry[-1], trajectory

    def _update(self, state, key):
        c = self.config
        key, trajectory = self.rollout(state.params, key, c.envs)
        advantage, target = generalized_advantage(trajectory["reward"], trajectory["value"], c)
        trajectory.update(advantage=advantage, target=target)
        # Remove diagnostic arrays from repeated gradient scans.
        training = {k: trajectory[k] for k in ("obs", "action", "logp", "value", "advantage", "target")}

        def loss(params, batch):
            _, mean, log_std, values = self.network.apply(params, jnp.zeros((c.envs // c.minibatches, 128)), batch["obs"])
            logp = log_probability(batch["action"], mean, log_std, c.action_rule)
            ratio = jnp.exp(logp - batch["logp"])
            adv = batch["advantage"]
            adv = (adv - adv.mean()) / (adv.std() + 1e-8)
            actor = -jnp.minimum(ratio * adv, jnp.clip(ratio, 1-c.actor_clip, 1+c.actor_clip) * adv).mean()
            clipped = batch["value"] + jnp.clip(values - batch["value"], -c.value_clip, c.value_clip)
            critic = .5 * jnp.maximum((values - batch["target"])**2, (clipped - batch["target"])**2).mean()
            total = actor + c.value_coefficient * critic
            return total, jnp.array([total, actor, critic, ((ratio - 1) - (logp - batch["logp"])).mean()])

        def epoch(carry, _):
            state, rng = carry
            rng, shuffle_key = jax.random.split(rng)
            order = jax.random.permutation(shuffle_key, c.envs)
            # Shuffle environments, NEVER time steps, then split trajectories.
            def split(x):
                x = x[:, order]
                return x.reshape(x.shape[0], c.minibatches, -1, *x.shape[2:]).swapaxes(0, 1)
            batches = jax.tree_util.tree_map(split, training)
            def minibatch(state, batch):
                (_, stats), grads = jax.value_and_grad(loss, has_aux=True)(state.params, batch)
                return state.apply_gradients(grads=grads), stats
            state, statistics = jax.lax.scan(minibatch, state, batches)
            return (state, rng), statistics
        (state, key), statistics = jax.lax.scan(epoch, (state, key), None, c.epochs)
        stats = dict(energy=trajectory["energy"][-1].mean(), fidelity=trajectory["fidelity"][-1].mean(),
                     fidelity_max=trajectory["fidelity"][-1].max(),
                     fidelity_above_half=(trajectory["fidelity"][-1] > .500001).sum(),
                     reward=trajectory["reward"][-1].mean(), losses=statistics.mean((0, 1)),
                     std_by_channel=jnp.exp(trajectory["log_std"]).mean((0, 1)),
                     action_abs=abs(trajectory["control"]).mean(),
                     action_saturation=(abs(trajectory["control"]) >= 4.999).mean())
        return state, key, stats

    def _evaluate(self, params, key, count=1000, zero=False, deterministic=False):
        _, trajectory = self.rollout(params, key, count, zero, deterministic)
        return {k: trajectory[k] for k in ("energy", "fidelity", "control", "reward")}
