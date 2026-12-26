"""Full-channel evaluation for both completed matched MLP training sizes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pymatching

from yan_frozen import predict, score, SHOTS
from yan_lookup import all_matching, circuit, distribution, events, pack
from yan_scale import HERE, SEEDS, SPLITS, read, selected


def infer(source, root, dest):
    import torch
    from yan_scale import replay
    torch.set_num_threads(2)
    sys.path.insert(0, str(source.resolve()))
    import qec_decoder as q
    for size in (100000, 500000):
        folder = root/str(size)
        sig = read(folder/'signature.json')
        replay(source, folder, size, sig)
        device = sig['device']
        model = q.MLPDecoder(24, ratio=1.).to(device).eval()
        for seed in SEEDS:
            job = folder/f'mlp-seed{seed}'
            state = torch.load(job/'checkpoint.pt', map_location='cpu', weights_only=True)
            weights = state['best']['weights']
            digest = hashlib.sha256()
            for k, v in sorted(weights.items()):
                digest.update(k.encode())
                digest.update(v.numpy().tobytes())
            target = dest/f'{size}-{seed}.npz'
            if target.exists():
                with np.load(target) as f:
                    if f['weights'].item() != digest.hexdigest():
                        raise ValueError('changed model')
                continue
            model.load_state_dict(weights)
            pred = predict(lambda x: model(x.to(device)).cpu(), SHOTS, sig['train']['batch_size'])
            np.savez_compressed(target, bits=np.packbits(pred, bitorder='little'), weights=digest.hexdigest())
            print(size, seed, 'complete', flush=True)


def summarize(dest):
    c = circuit(3)
    joint = distribution(25, events(c.detector_error_model()))
    base = all_matching(pymatching.Matching.from_detector_error_model(c.detector_error_model(decompose_errors=True)))
    totals = {}
    for size in (100000, 500000):
        folder = HERE/str(size)
        keys = {}
        for name, ref in read(folder/'signature.json')['data'].items():
            x, y = c.compile_detector_sampler(seed=ref['seed']).sample(ref['shots'], separate_observables=True)
            if hashlib.sha256(x.tobytes()+y.tobytes()).hexdigest() != ref['xy_sha256']:
                raise ValueError('changed inputs')
            keys[name] = pack(x)
        seen = np.zeros(SHOTS, dtype=bool)
        seen[keys['train']] = True
        models = []
        for seed in SEEDS:
            job = folder/f'mlp-seed{seed}'
            epoch, _ = selected(read(job/'history.json'), size, seed)
            with np.load(dest/f'{size}-{seed}.npz') as f:
                pred = np.unpackbits(f['bits'], bitorder='little')
                digest = f['weights'].item()
            if pred.shape != (SHOTS,):
                raise ValueError('incomplete predictions')
            changed = {}
            for name in SPLITS:
                with np.load(job/(name+'.npz')) as f:
                    changed[name] = int(np.count_nonzero(pred[keys[name]] != f['neural'][:, 0]))
            models.append(dict(seed=seed, epoch=epoch, weights_sha256=digest, changed=changed,
                               **score(joint, pred, seen, base)))
        mean = {k: sum(m[k] for m in models)/len(models)
                for k in ('population_pct','minus_mwpm_pp','seen_pp','novel_pp')}
        totals[size] = dict(models=models, mean=mean)
    a, b = (row['mean']['minus_mwpm_pp'] for row in totals.values())
    return dict(mwpm_pct=float(100*np.where(base, joint[0], joint[1]).sum()), by_size=totals,
                crossover=None if min(abs(a), abs(b)) < 1e-9 else b < 0 < a)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--checkpoints', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if bool(args.source) != bool(args.checkpoints):
        parser.error('provide both --source and --checkpoints or neither')
    args.out.mkdir(exist_ok=True, parents=True)
    if args.source:
        infer(args.source, args.checkpoints, args.out)
    result = summarize(args.out)
    (args.out/'metrics.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(result['crossover'])
