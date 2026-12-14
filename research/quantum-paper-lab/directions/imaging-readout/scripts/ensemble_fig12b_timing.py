"""Measure the three author notebook inference functions at every batch size in Fig. 12b."""
import argparse
import gc
import hashlib
import importlib.metadata
import json
import os
import platform
import timeit
from functools import partial
from pathlib import Path

import numpy as np
import pymc as pm
import torch

from ensemble_author_inference import load_neural_classes, sha

NOTEBOOK_SHA = 'a697050572b17ad04469c8b186e10a7c475f59f069398588b1aba55fbf94310e'
MODEL_SHA = '7ae1c7e35cbc0d5605ae9d388f9fe9946b7167cec6659527ec27e3e42b4d8a14'
METHODS = ('int8', 'abc', 'nuts')


def author_functions(path):
    assert sha(path) == NOTEBOOK_SHA
    cells = json.loads(path.read_bytes())['cells']
    scope = dict(np=np, exp=np.exp, cos=np.cos, cosh=np.cosh, partial=partial,
                 pm=pm, torch=torch, no_grad=torch.no_grad)
    for i in (1, 52, 53):
        exec(compile(''.join(cells[i]['source']), f'{path}:cell{i}', 'exec'), scope)
    return scope


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, default=Path('tmp/research-all'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--method', choices=METHODS, required=True)
    args = parser.parse_args()
    source = args.assets / 'ensemble-source'
    data = args.assets / 'ensemble-test'
    x_path = data / 'validation-trajectories-1D-delta-nsets-10000.npy'
    labels_path = data / 'validation-deltas-1D-delta-nsets-10000.npy'
    model_path = (args.assets / 'ensemble/mlruns/317560054260808253/models/'
                  'm-f0c9f1655f5d4c909e65c84d3f32e10b/artifacts/data/model.pth')
    abc_dir = source / 'data/abc_non_lin_om_data/train'
    functions = author_functions(source / 'plots.ipynb')
    x = np.load(x_path)
    assert x.shape == (40, 10000, 48) and np.load(labels_path).ravel()[0] == 0
    torch.set_num_threads(4)
    args.output.mkdir(parents=True, exist_ok=True)
    identity = dict(notebook=NOTEBOOK_SHA, test=sha(x_path), labels=sha(labels_path),
                    first_nine=hashlib.sha256(x[0, :9].tobytes()).hexdigest(),
                    platform=platform.platform(), python=platform.python_version(),
                    torch_threads=torch.get_num_threads(), environment={key: os.getenv(key)
                    for key in ('PYTENSOR_FLAGS', 'NUMBA_CACHE_DIR', 'OMP_NUM_THREADS',
                                'OPENBLAS_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'SDKROOT',
                                'CPLUS_INCLUDE_PATH')}, packages={p: importlib.metadata.version(p)
                    for p in ('torch', 'numpy', 'pymc', 'pytensor', 'nutpie', 'numba',
                              'pyarrow', 'llvmlite', 'scipy', 'arviz', 'xarray', 'pandas')})
    if args.method == 'int8':
        load_neural_classes(source.resolve())
        assert sha(model_path) == MODEL_SHA
        torch.backends.quantized.engine = 'qnnpack'
        identity.update(model=MODEL_SHA, quantized_backend=torch.backends.quantized.engine)
    elif args.method == 'abc':
        taus_path, deltas_path = abc_dir / 'taus.npy', abc_dir / 'deltas.npy'
        library = np.column_stack((np.load(taus_path), -np.load(deltas_path).reshape(-1, 1)))
        assert library.shape == (320000, 81)
        identity.update(taus=sha(taus_path), deltas=sha(deltas_path))

    env_path = args.output / f'{args.method}-environment.json'
    if env_path.exists():
        assert json.loads(env_path.read_text()) == identity
    else:
        env_path.write_text(json.dumps(identity, indent=2) + '\n')
    path = args.output / f'{args.method}-times.jsonl'
    saved = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
    for n in range(1, 10):
        batch = x[0, :n]
        if args.method == 'int8':
            model = torch.load(model_path, map_location='cpu', weights_only=False).eval()
            model = torch.ao.quantization.quantize_dynamic(model, {torch.nn.Linear}, dtype=torch.qint8)
            call = partial(functions['NN_inference'], torch.from_numpy(batch).float(), model, 'cpu')
        elif args.method == 'abc':
            call = partial(functions['ABC_inference'], batch, library)
        else:
            call = partial(functions['HMC_inference'], batch)
        timer = timeit.Timer(call)
        for rep in range(1, 21):
            if (n - 1) * 20 + rep <= len(saved):
                assert (saved[(n-1)*20+rep-1]['n'], saved[(n-1)*20+rep-1]['rep']) == (n, rep)
                continue
            if args.method == 'nuts':
                gc.collect()  # release old model graphs outside the next batch timer
            seconds = timer.timeit(number=1)
            row = {'n': n, 'rep': rep, 'seconds': seconds}
            with path.open('a') as f:
                f.write(json.dumps(row) + '\n')
        print(f'{args.method} finished n={n}', flush=True)


if __name__ == '__main__':
    main()
