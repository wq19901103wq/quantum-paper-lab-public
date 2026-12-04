"""Evaluation helpers for arXiv:2401.04893v1; reuse SciPy assignment and SB3.

The assignment baseline is NOT the paper's unspecified A* implementation.
Directed reachability comes from Algorithm 1. Costs count single-site moves.
"""
import hashlib
import numpy as np
from scipy.optimize import linear_sum_assignment
from ppo_environment import Rearrangement1D


def seeded_inputs(sites, episodes, *, first_seed=19100, loading_probability=.6):
    """生成各算法共用的初态列表 [(seed, occupancy)]。

    sites 为位点数（至少 20 且为 10 的倍数），episodes 可为零；每个 seed
    独立使用 NumPy Generator，以概率 loading_probability 装载。返回 int8
    二值一维数组，不改变全局 RNG，也不筛掉原子不足或方向不可达的初态。
    """
    if not isinstance(sites, int) or sites < 20 or sites % 10:
        raise ValueError('sites must be an integer multiple of 10 and at least 20')
    if not isinstance(episodes, int) or episodes < 0:
        raise ValueError('episodes must be a nonnegative integer')
    if not 0 <= loading_probability <= 1:
        raise ValueError('loading_probability must be between 0 and 1')
    return [(seed, (np.random.default_rng(seed).random(sites) < loading_probability).astype(np.int8))
            for seed in range(first_seed, first_seed + episodes)]


def destinations(sites):
    """返回每个源位点的唯一相邻目标索引：左半向右、右半向左（Algorithm 1）。"""
    indices = np.arange(sites)
    return indices + np.where(indices < sites // 2, 1, -1)


def valid_actions(state):
    """输入二值占据向量，返回源有原子且目标为空的动作索引；不修改状态。"""
    return np.flatnonzero((state == 1) & (state[destinations(len(state))] == 0))


def assignment_plan(occupancy):
    """Minimum feasible transport, followed by collision-free adjacent moves.

    Each source can reach towards the centre, including the opposite central
    site, but no further. Minimum-cost matching on this line can be uncrossed
    without raising its cost. The scheduler moves only matched particles into
    empty neighbours. No optimizer is reimplemented here.
    """
    state = np.asarray(occupancy, dtype=np.int8).copy()
    n = len(state)
    if n < 10 or n % 10 or not np.isin(state, [0, 1]).all():
        raise ValueError('binary occupancy length must be a multiple of 10')
    targets = np.arange(3*n//10, 7*n//10)
    sources = np.flatnonzero(state)
    if state[targets].all():
        return dict(status='already_filled', cost=0, actions=[])
    if len(sources) < len(targets):
        return dict(status='insufficient_atoms', cost=None, actions=[])
    left = np.where(sources < n//2, sources, n//2-1)
    right = np.where(sources < n//2, n//2, sources)
    costs = np.abs(targets[:, None]-sources).astype(float)
    costs[(targets[:, None] < left) | (targets[:, None] > right)] = np.inf
    try:
        rows, cols = linear_sum_assignment(costs)
    except ValueError as exc:
        if 'infeasible' not in str(exc):
            raise
        return dict(status='directionally_unreachable', cost=None, actions=[])
    cost = int(costs[rows, cols].sum())
    positions = np.sort(sources[cols])
    assert np.abs(positions-targets).sum() == cost
    actions = []
    while not np.array_equal(positions, targets):
        progressed = False
        for i, target in enumerate(targets):
            source = positions[i]
            if source == target:
                continue
            destination = source + (1 if source < n//2 else -1)
            if state[destination]:
                continue
            assert abs(destination-target) < abs(source-target)
            state[source], state[destination] = 0, 1
            positions[i] = destination
            actions.append(int(source))
            progressed = True
        if not progressed:
            raise AssertionError('Feasible matching did not produce an executable plan')
    assert state[targets].all() and len(actions) == cost
    return dict(status='planned', cost=cost, actions=actions)


def evaluate_episode(occupancy, action_fn, *, max_steps=10000, deterministic=False):
    """Count attempted actions and actual moves; never discard failed episodes.

    For a frozen deterministic policy, a repeated occupancy implies an exact
    cycle. Fast-forward complete cycles to the time limit, preserving counts,
    rewards and final state. This does not mask actions or rescue the policy.
    """
    env = Rearrangement1D(sites=len(occupancy), max_steps=max_steps)
    obs, info = env.reset(options={'occupancy': occupancy})
    atoms = info['atoms']
    seen = {}
    steps = moves = physical_steps = skipped_steps = 0
    total_reward = 0.
    end, limit = info['success'], False
    cycle_length = None
    while not (end or limit):
        key = env.state.tobytes()
        if deterministic and key in seen:
            old_steps, old_moves, old_reward = seen[key]
            period = steps-old_steps
            cycles = (max_steps-steps)//period
            if cycles:
                cycle_length = period
                moves += cycles*(moves-old_moves)
                total_reward += cycles*(total_reward-old_reward)
                jump = cycles*period
                skipped_steps += jump
                steps += jump
                env.steps += jump
                if steps == max_steps:
                    limit = True
                    break
            seen.clear()
        seen[key] = (steps, moves, total_reward)
        action = int(action_fn(obs))
        obs, reward, end, limit, info = env.step(action)
        assert info['atoms'] == atoms
        steps += 1
        physical_steps += 1
        moves += int(info['moved'])
        total_reward += reward
    return dict(success=bool(end), truncated=bool(limit), steps=steps,
                valid_moves=moves, valid_action_fraction=moves/steps if steps else None,
                reward=total_reward, final=env.state.astype(int).tolist(),
                evaluated_steps=physical_steps, skipped_cycle_steps=skipped_steps,
                cycle_length=cycle_length)


def summarize(records):
    """汇总回合记录，同时保留全部回合与成功回合的搬运次数。

    标准差使用 ddof=1；不足两个样本时 std=None。零步回合的有效动作比例
    为 None，空样本均值为 None；成功比例仍以全部回合为分母。"""
    successful = [r for r in records if r['success']]
    def stats(values):
        """返回非空数值序列的均值与样本标准差；单例标准差和空序列返回值均显式为空。"""
        return dict(mean=float(np.mean(values)), std=float(np.std(values, ddof=1))
                    if len(values)>1 else None) if values else None
    return dict(episodes=len(records), successes=len(successful),
                success_fraction=len(successful)/len(records) if records else None,
                moves_all_episodes=stats([r['valid_moves'] for r in records]),
                moves_successful_episodes=stats([r['valid_moves'] for r in successful]),
                attempted_actions_all_episodes=stats([r['steps'] for r in records]),
                valid_action_fraction=stats([r['valid_action_fraction'] for r in records
                                             if r['valid_action_fraction'] is not None]))


def sha256(path):
    """计算 Path 指向文件的 SHA256，用于关联配置和权重；文件不存在时抛错。"""
    return hashlib.sha256(path.read_bytes()).hexdigest()
