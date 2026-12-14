"""Replay frozen policies on recorded histories. Pass author checkout and a fresh output directory."""
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F

ROOT = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
DATA = ROOT / 'data/source_data_fig3'
torch.set_num_threads(1)
with np.load(DATA / 'hardware_histories.npz') as tracks:
    observations = tracks['observations']
    steps, cohort = tracks['steps'], tracks['cohort']
windows, episodes = [], []
for e, duration in enumerate(steps):
    for t in range(22, min(100, duration)):
        windows.append(observations[e, t-7:t].ravel())
        episodes.append(e)
x = torch.tensor(np.asarray(windows), requires_grad=True)
counts = np.bincount(episodes, minlength=len(steps))

def evaluate(checkpoint):
    with zipfile.ZipFile(checkpoint) as z:
        meta = json.loads(z.read('data'))['policy_kwargs']
        assert meta['net_arch']['pi'] == [16, 16] and 'LeakyReLU' in meta['activation_fn']
        weights = torch.load(io.BytesIO(z.read('policy.pth')), map_location='cpu', weights_only=True)
    def layer(inputs, key):
        return F.linear(inputs, weights['actor.'+key+'.weight'], weights['actor.'+key+'.bias'])
    h = F.leaky_relu(layer(x, 'latent_pi.0'))
    h = F.leaky_relu(layer(h, 'latent_pi.2'))
    depth = ((layer(h, 'mu').tanh()+1)/2).square()
    g = torch.autograd.grad(depth.sum(), x)[0].detach().numpy().astype(float).reshape(-1, 7, 4)
    kernels = []
    for lag in range(7):
        k = 6-lag
        derivative = g[:, k, 1].copy()
        for j in range(k, 7):
            fast = (1-.935)*.935**(j-k)
            slow = (1-.99)*.99**(j-k)
            derivative += g[:, j, 2]*fast + 2*g[:, j, 3]*(slow-fast)
        kernels.append(derivative)
    return depth.detach().numpy().ravel(), np.column_stack(kernels)

outputs = [evaluate(ROOT/'models'/f'{name}.zip') for name in ('mlp_sim', 'mlp_experimental')]
depth = np.column_stack([v[0] for v in outputs])
squares = np.zeros((len(steps), 2, 7))
np.add.at(squares, episodes, np.stack([v[1] for v in outputs], axis=1)**2)
replay = dict(depth=depth, episode_states=counts, episode_sum_squared_kernels=squares, episode_cohort=cohort)
np.savez_compressed(OUT/'replay.npz', **replay)

# Reimplement the two source-plot summaries without loading any plotting packages.
def summarize(arrays):
    d = arrays['depth'].astype(float)
    n = arrays['episode_states']
    sums = arrays['episode_sum_squared_kernels']
    rms = np.sqrt(sums.sum(axis=0)/n.sum())
    ends = np.cumsum(n)
    totals = np.asarray([d[start:stop].sum(axis=0) for start,stop in zip(np.r_[0,ends[:-1]],ends)])
    features = np.column_stack([n, totals, sums.reshape(len(n), 14)])
    rng = np.random.default_rng(20261004)
    bootstrap = np.zeros((10000, features.shape[1]))
    for group in ('pretraining','late_train','fixed_expt'):
        rows = features[arrays['episode_cohort']==group]
        weights = rng.multinomial(len(rows), np.full(len(rows), 1/len(rows)), size=10000)
        bootstrap += weights @ rows
    per_history = bootstrap[:,1:]/bootstrap[:,:1]
    depth_ci = np.quantile(per_history[:,:2],[.025,.975],axis=0)
    rms_ci = np.quantile(np.sqrt(per_history[:,2:].reshape(-1,2,7)),[.025,.975],axis=0)
    depth_result = dict(mean_depth=d.mean(axis=0).tolist(), ci95=depth_ci.tolist(),
                        fraction_experiment_deeper=float(np.mean(d[:,1]>d[:,0])))
    return dict(depth=depth_result, rms=rms.tolist(), ci95=rms_ci.tolist())

with np.load(DATA/'policy_comparison.npz') as ref:
    assert np.array_equal(ref['episode_states'], counts) and np.array_equal(ref['episode_cohort'], cohort)
    archive = summarize(ref)
    compare = dict(max_absolute_per_history_depth_delta=float(np.abs(depth-ref['depth']).max()))
current = summarize(replay)
compare['mean_depth_delta'] = (np.asarray(current['depth']['mean_depth'])-archive['depth']['mean_depth']).tolist()
compare['fraction_experiment_deeper_delta'] = current['depth']['fraction_experiment_deeper'] - archive['depth']['fraction_experiment_deeper']
compare['rms_delta'] = (np.asarray(current['rms'])-archive['rms']).tolist()
compare['max_absolute_rms_delta'] = float(np.max(np.abs(compare['rms_delta'])))
compare['max_absolute_rms_ci_delta'] = float(np.abs(np.asarray(current['ci95'])-archive['ci95']).max())
result = dict(histories=len(x), episodes=len(steps), episodes_producing_windows=int(np.count_nonzero(counts)),
              cohorts={name: int((cohort==name).sum()) for name in np.unique(cohort)},
              intervals='paired cohort-stratified bootstrap over episodes, 10000 draws, seed 20261004',
              versions=dict(python=sys.version, numpy=np.__version__, torch=torch.__version__),
              archive=archive, replay=current, comparison=compare)
(OUT/'comparison.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps({k:result[k] for k in ['histories','episodes','episodes_producing_windows','cohorts','comparison']}, indent=2))
print('Archive mean depth, fraction experiment deeper and sensitivity',archive['depth'],archive['rms'])
