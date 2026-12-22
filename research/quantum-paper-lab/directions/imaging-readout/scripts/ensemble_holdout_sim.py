"""Frozen Fig. 5 inference on a common independent set of quantum trajectories."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
import torch

import ensemble_one_parameter as base
import ensemble_two_parameter as shared
from ensemble_author_inference import load_neural_classes, sha
from ensemble_author_noise import MODELS
from ensemble_rabi_shift import simulate

RESULT = base.DIRECTION/'results/ensemble-holdout-20261223'
OLD = RESULT.parent/'ensemble-selection-20261221'
SEEDS = (260121, 260122, 260123)
TEST_SEED = 20261223


def read(path):
    return json.loads(path.read_text())


def local_models(studies, weights, export):
    """Load all final selected models; optionally export only their numeric local states."""
    search = read(OLD/'search.json')['studies']
    local = {}
    params = {}
    if studies is None:
        with np.load(weights, allow_pickle=False) as z:
            params = dict(z)
    for seed in SEEDS:
        key = f'label-{seed}'
        study = search[key]
        winner = study['winner']
        files = [(f'trial-{winner:02}', study['trials'][winner])]
        files += [(f'member-{i:02}', info) for i, info in enumerate(study['members'])]
        if len(files) != 11 or study['condition'] != 'label':
            raise ValueError('Incomplete label study')
        nets = []
        for i, (name, info) in enumerate(files):
            net = base.network(info['params'], i > 0)
            prefix = f'{key}/{name}/'
            if studies is not None:
                path = studies/key/(name+'.pt')
                if sha(path) != info['weights_sha256']:
                    raise ValueError(f'Changed state: {key}/{name}')
                state = torch.load(path, weights_only=True, map_location='cpu')
                params.update({prefix+k: v.numpy() for k,v in state.items()})
            net.load_state_dict({k: torch.from_numpy(params[prefix+k]) for k in net.state_dict()})
            nets.append(net.eval())
        local[key] = nets
    if studies is not None:
        np.savez_compressed(export/'local-weights.npz', **params)
    return local


def models(source, mlruns, studies, weights, output):
    """Reuse pinned upstream model classes and the published noisy-label pair."""
    ident = read(RESULT.parent/'ensemble-label-noise-20261102/run.json')['identity']
    for file in ('layers.py', 'models.py'):
        if sha(source/'ml'/file) != ident['source_hashes'][file]:
            raise ValueError(f'Unexpected source: {file}')
    load_neural_classes(source)
    released = []
    for name in ('single', 'ensemble'):
        experiment, run = MODELS['label'][name]
        path = mlruns/experiment/'models'/run/'artifacts/data/model.pth'
        if sha(path) != ident['model_hashes'][name]:
            raise ValueError(f'Unexpected author model: {name}')
        # The pinned MLflow artifacts contain full modules, not just tensors.
        model = torch.load(path, map_location='cpu', weights_only=False).eval()
        released.extend([model] if name == 'single' else model.models)
    if len(released) != 11:
        raise ValueError('Expected a single model and ten ensemble members')
    return {'author': released, **local_models(studies, weights, output)}


def simulate_set():
    """Preserve the common trajectory order across all networks."""
    rng = np.random.default_rng(TEST_SEED)
    batches, checks = [], []
    for delta in np.linspace(0., 2.1, 40):
        x, restarts, inverse, operator = simulate(1., delta, rng)
        if x.shape != (10000, 48) or not np.isfinite(x).all() or x.min() <= 0:
            raise ValueError('Invalid waiting times')
        batches.append(x)
        checks.append(dict(delta=delta, restarts=int(restarts), mean_gap=float(x.mean(dtype=float)),
                           inverse_error=inverse, operator_error=operator))
    return np.stack(batches), checks


@torch.inference_mode()
def infer(nets, x, kernel):
    """Check the histogram shortcut, then keep paired error moments for every 100 rows."""
    probe = torch.from_numpy(x[:, :6].reshape(-1, 48))
    check = []
    for net in nets:
        native = net(probe)
        layer = net.hidden_layers[0]
        previous = layer.forward
        layer.forward = shared.histogram_forward(layer, kernel)
        error = float((net(probe)-native).abs().max())
        if not np.isfinite(error):
            raise ValueError('Nonfinite output')
        if error >= 2e-5:
            layer.forward = previous
        check.append(error)
    moments = []
    for gaps, delta in zip(x, np.linspace(0., 2.1, 40), strict=True):
        chunks = torch.from_numpy(gaps).split(512)
        means = [torch.cat([net(z) for z in chunks])[:, 0] for net in nets]
        prediction = torch.stack([means[0], torch.stack(means[1:]).mean(0)])
        error = (prediction.numpy().astype(float)-delta).reshape(2, 100, 100)
        if not np.isfinite(error).all():
            raise ValueError('Nonfinite residual')
        moments.append(np.stack([error.mean(-1), (error**2).mean(-1)]))
    return np.stack(moments), check


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path, required=True)
    ap.add_argument('--mlruns', type=Path, required=True)
    ap.add_argument('--weights', type=Path, default=RESULT/'local-weights.npz')
    ap.add_argument('--studies', type=Path, help='Optional original training directory for numeric export')
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    groups = models(args.source, args.mlruns, args.studies, args.weights, args.output)
    x, checks = simulate_set()
    meta = dict(seed=TEST_SEED, shape=x.shape, data_sha256=hashlib.sha256(x).hexdigest(),
                simulation=checks, max_abs_forward={})
    blocks = {}
    with tempfile.TemporaryDirectory() as tmp:
        shared.LIBRARY = Path(tmp)/'histogram.so'
        subprocess.run(['cc','-O3','-shared','-fPIC',shared.KERNEL,'-o',shared.LIBRARY], check=True)
        kernel = shared.load_kernel()
        for name, nets in groups.items():
            blocks[name], meta['max_abs_forward'][name] = infer(nets, x, kernel)
            print(name, 'evaluated', flush=True)
    np.savez_compressed(args.output/'blocks.npz', **blocks)
    (args.output/'simulation.json').write_text(json.dumps(meta, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
