"""Replay Fig. 4b actions with matched loading noise, changing feedback or step 24 only."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.stats import t

from run_mot_fig4b import FixedOffsetMOT, GAMMA_MHZ

ROOT = Path(__file__).resolve().parents[1]/'results/mot-fig4b-20261211'
PAIRS = {'feedback': ('shift', 'blind'), 'delay_shift': ('late_shift', 'shift'),
         'delay_no_shift': ('late_no_shift', 'no_shift'), 'shift_cost': ('shift', 'no_shift')}


class Replay(FixedOffsetMOT):
    """按作者查表模型回放指定动作，沿用同种子的装载噪声。"""
    def observe(self):
        """固定动作不用图像，跳过不影响装载随机数流的观测。"""
        # Fixed actions consume no images. The release observe() uses no loading RNG.
        return None


def simulate(env, actions):
    """重置一次，逐步施加控制，返回全部物理量和奖励。"""
    env.reset()
    for action in actions:
        env.step(action)
    return np.array(env.history)


def effects(data):
    """对同一噪声下的回合做差，计算均值、双侧配对 t 区间与胜负数。"""
    result = {}
    for name, (a, b) in PAIRS.items():
        diff = data[a]-data[b]
        avg = diff.mean()
        radius = t.ppf(.975, len(diff)-1)*diff.std(ddof=1)/np.sqrt(len(diff))
        result[name] = dict(delta=avg, ci95=[avg-radius, avg+radius],
                            higher=int((diff > 0).sum()), lower=int((diff < 0).sum()),
                            tied=int((diff == 0).sum()))
    return result


def main(data, output):
    """核对查表数组与原始轨迹，回放五种条件，导出逐种子奖励。"""
    run = json.loads((ROOT/'run.json').read_text())
    for name, digest in run['data_sha256'].items():
        if name.endswith('.npy') and hashlib.sha256((data/name).read_bytes()).hexdigest() != digest:
            raise ValueError(name)
    with np.load(ROOT/'trajectories.npz') as archive:
        traces = archive['traces']
        np.testing.assert_array_equal(archive['seeds'], np.arange(200))
        np.testing.assert_array_equal(archive['conditions'], ['no_shift','with_shift'])
    np.testing.assert_array_equal(traces[0,:,:15,1], traces[1,:,:15,1])
    rewards = {k: np.zeros(200) for k in ('no_shift','shift','blind','late_no_shift','late_shift')}
    max_error = 0.
    for seed in range(200):
        for i, key in enumerate(('no_shift','shift')):
            source = traces[i, seed]
            def play(actions):
                """每次从同一初始状态和噪声序列开始。"""
                return simulate(Replay(data, None, seed, 5.*i), actions)
            raw = play(source[:,1])
            max_error = max(max_error, float(np.max(np.abs(raw-source))))
            np.testing.assert_allclose(raw, source, atol=1e-10, rtol=0)
            rewards[key][seed] = raw[-1,-1]
            actions = source[:,1].copy()
            actions[23] = actions[22]
            delayed = play(actions)
            np.testing.assert_array_equal(delayed[:23], raw[:23])
            np.testing.assert_array_equal(delayed[-1,1:5], raw[-1,1:5])
            rewards['late_'+key][seed] = delayed[-1,-1]
            if i:
                blind = play(traces[0,seed,:,1])
                np.testing.assert_array_equal(blind[:15], raw[:15])
                rewards['blind'][seed] = blind[-1,-1]

    curves = np.genfromtxt(ROOT/'paper-curves.csv', names=True, delimiter=',')
    original = np.stack([curves['no_shift'],curves['with_shift']])
    actual = -traces[:,:,:,2].mean(axis=1)/GAMMA_MHZ
    residual = actual-original
    summary = dict(episodes=200, max_replay_error=max_error,
                   matches=int(np.sum(abs(residual) <= .01)),
                   step16_MHz=dict(paper=float((original[1,15]-original[0,15])*GAMMA_MHZ),
                                   local=float((actual[1,15]-actual[0,15])*GAMMA_MHZ)),
                   step24_delta_gamma=residual[:,23].tolist(),
                   means={k:float(v.mean()) for k,v in rewards.items()}, effects=effects(rewards))
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.with_name('paired.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['seed', *rewards])
        writer.writerows(zip(range(200), *rewards.values(), strict=True))
    output.write_text(json.dumps(summary, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--data', type=Path)
    source.add_argument('--upstream', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    main(args.data or args.upstream/'exp_MOT_dataset/FluoImgs7_results', args.output)
