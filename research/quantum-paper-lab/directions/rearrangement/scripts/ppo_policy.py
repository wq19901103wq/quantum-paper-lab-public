"""Replay four frozen 50-site PPO actors with and without categorical sampling."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import torch
from torch import nn
from paper_1d import assignment_plan, destinations, evaluate_episode, seeded_inputs, sha256
from ppo_environment import PaperCNN, Rearrangement1D

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results/ppo-policy-20261222"
OLD = ROOT / "results/ppo-long-20261216/metrics.json"
SEED = 20261222
N = 1000
LIMIT = 10000


def actor(file, *, checkpoint=None, archive=None):
    """Export only inference tensors from a verified local SB3 archive, or load them."""
    if checkpoint is not None:
        from stable_baselines3 import PPO
        from ppo_method import state_digest
        if sha256(checkpoint) != archive['checkpoint_sha256']:
            raise ValueError('Unexpected SB3 checkpoint')
        model = PPO.load(checkpoint, device='cpu')
        if state_digest(model.get_parameters()) != archive['final_parameters_sha256']:
            raise ValueError('Training weights differ')
        pi = model.policy
        net = nn.Sequential(pi.pi_features_extractor.network, pi.mlp_extractor.policy_net,
                            pi.action_net).eval()
        x = torch.tensor(np.random.default_rng(0).integers(0, 2, (17, 2, 50)), dtype=torch.float32)
        torch.testing.assert_close(net(x).softmax(1), pi.get_distribution(x).distribution.probs)
        np.savez_compressed(file, **{k: v.detach().numpy() for k, v in net.state_dict().items()})
    net = nn.Sequential(PaperCNN(Rearrangement1D().observation_space).network,
                        nn.Sequential(nn.Linear(456, 128), nn.ReLU()), nn.Linear(128, 50))
    with np.load(file, allow_pickle=False) as raw:
        net.load_state_dict({k: torch.from_numpy(v) for k, v in raw.items()})
    return net.eval()


def draw(prob, legal, u, v, horizon):
    """Sample attempts until a move and its index. A wait past the horizon times out."""
    mass = np.where(legal, prob, 0.)
    cdf = np.cumsum(mass, axis=1)
    total = cdf[:, -1]
    wait = np.full(len(prob), horizon+1, dtype=int)
    wait[total >= 1] = 1
    mid = (total > 0) & (total < 1)
    with np.errstate(over='ignore'):
        missed = np.log1p(-u[mid]) / np.log1p(-total[mid])
    wait[mid] = 1 + np.minimum(missed, horizon).astype(int)
    # Strictly exceed the quantile, even if the first few actions have zero mass.
    target = np.minimum(v*total, np.nextafter(total, 0))
    choice = (cdf <= target[:, None]).sum(axis=1)
    return wait, choice


@torch.inference_mode()
def sample(states, net=None, *, limit=LIMIT, seed=SEED):
    """Keep the original time limit including invalid attempts; do not reject initial states."""
    state = states.copy()
    count, sites = state.shape
    dest = destinations(sites)
    rng = np.random.default_rng(seed)
    steps = np.zeros(count, dtype=int)
    moves = np.zeros_like(steps)
    roi = slice(3*sites//10, 7*sites//10)
    success = state[:, roi].all(axis=1)
    while (active := np.flatnonzero(~success & (steps < limit))).size:
        x = state[active]
        if net is None:
            prob = np.full(x.shape, 1/sites)
        else:
            roi_only = np.zeros_like(x)
            roi_only[:, roi] = x[:, roi]
            obs = torch.from_numpy(np.stack([x, roi_only], axis=1)).float()
            prob = net(obs).softmax(1).numpy().astype(float)
            prob /= prob.sum(axis=1, keepdims=True)
        legal = (x == 1) & (x[:, dest] == 0)
        u, v = rng.random((2, count))[:, active]
        wait, action = draw(prob, legal, u, v, limit)
        take = wait <= limit-steps[active]
        steps[active] = np.minimum(limit, steps[active]+wait)
        idx, a = active[take], action[take]
        assert legal[take, a].all()
        state[idx, a] = 0
        state[idx, dest[a]] = 1
        moves[idx] += 1
        success[idx] = state[idx, roi].all(axis=1)
    np.testing.assert_array_equal(states.sum(axis=1), state.sum(axis=1))
    return success, steps, moves


@torch.inference_mode()
def replay(net, inputs, records):
    """Check every deterministic episode against the original SB3 outcomes."""
    def policy(obs):
        return int(net(torch.from_numpy(obs[None])).argmax())
    for (seed, state), original in zip(inputs, records, strict=True):
        result = evaluate_episode(state, policy, deterministic=True)
        if seed != original['seed'] or any(result[k] != original[k] for k in
                ('success', 'steps', 'valid_moves', 'final')):
            raise ValueError(f'Greedy replay mismatch at seed {seed}')
    return tuple(np.array([r[k] for r in records]) for k in ('success', 'steps', 'valid_moves'))


def stats(x):
    return None if not len(x) else dict(mean=float(x.mean()), sd=float(x.std(ddof=1)) if len(x)>1 else None)


def summarize(arrays, reference, optimum, paper):
    """Compare motion counts on all episodes and only on joint successes."""
    success, steps, moves = arrays
    common = success & reference[0]
    if np.any(success & (~np.isfinite(optimum) | (moves < optimum))):
        raise ValueError('Claimed success below the feasible optimum')
    def difference(data):
        if len(data) < 2:
            return None
        return [float(data.mean()-paper['ppo_mean']), float(data.std(ddof=1)-paper['ppo_std'])]
    used = steps > 0
    return dict(successes=int(success.sum()), moves_all=stats(moves),
                attempts=stats(steps), accuracy=stats(moves[used]/steps[used]),
                moves_success=stats(moves[success]), minus_ppo_all=difference(moves),
                minus_ppo_success=difference(moves[success]),
                matched=int(common.sum()), excess_over_optimum=stats((moves-optimum)[success]),
                paired_moves_minus_uniform=stats((moves-reference[2])[common]),
                faster_than_uniform=int((moves[common] < reference[2][common]).sum()))


def run(output, weights=DATA, export=None):
    """Re-evaluate the full held-out set and write one row per policy and initial seed."""
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    output.parent.mkdir(parents=True, exist_ok=True)
    branches = json.loads(OLD.read_text())['branches']
    paper = json.loads((ROOT/'configs/ppo-paper-v1.json').read_text())['table_3'][0]
    inputs = seeded_inputs(50, N)
    states = np.stack([x for _, x in inputs])
    cost = np.array([assignment_plan(x)['cost'] for x in states], dtype=float)
    ref = sample(states)
    results = {'uniform': ref}
    actors = {}
    for name, data in branches.items():
        net = actor(weights/(name+'.npz'), checkpoint=export/name/'model.zip' if export else None,
                    archive=data)
        actors[name] = net
        results[name+'_greedy'] = replay(net, inputs, data['comparisons']['deterministic']['records'])
        results[name+'_sample'] = sample(states, net)
    metrics = dict(paper=paper, seed=SEED, episodes=N, limit=LIMIT, reachable=int(np.isfinite(cost).sum()),
                   optimum=stats(cost[np.isfinite(cost)]),
                   policies={k:summarize(v, ref, cost, paper) for k,v in results.items()})
    with output.with_name('episodes.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['policy','seed','success','attempts','moves','minimum_if_reachable'])
        for k,(won,steps,moves) in results.items():
            for i,(seed,_) in enumerate(inputs):
                w.writerow([k,seed,int(won[i]),steps[i],moves[i],int(cost[i]) if np.isfinite(cost[i]) else ''])
    # Repeated action draws on the same initial states are not new test inputs.
    metrics['repeats'] = {}
    for seed in range(SEED+1, SEED+5):
        baseline = sample(states, seed=seed)
        rows = {'uniform': summarize(baseline, baseline, cost, paper)}
        for name, net in actors.items():
            rows[name+'_sample'] = summarize(sample(states, net, seed=seed), baseline, cost, paper)
        metrics['repeats'][seed] = rows
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--weights', type=Path, default=DATA)
    ap.add_argument('--export', type=Path, help='Optional local branch directory for verified checkpoints')
    args = ap.parse_args()
    run(args.output, args.weights, args.export)
