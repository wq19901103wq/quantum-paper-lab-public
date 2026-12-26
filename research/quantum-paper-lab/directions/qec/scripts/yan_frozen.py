"""Score fixed Yan d=3 classifiers by summing over the complete circuit distribution."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

from yan_lookup import circuit, distribution, events, pack, ROOT

HIST = ROOT/'yan-mlp-large-d3-100k-20261217'
SHOTS = 1 << 24


def inputs():
    c = circuit(3)
    known = json.loads((ROOT/'yan-large-d3-100k-20261217/signature.json').read_text())['data']
    samples = {}
    for name, ref in known.items():
        x, y = c.compile_detector_sampler(seed=ref['seed']).sample(ref['shots'], separate_observables=True)
        if hashlib.sha256(x.tobytes()+y.tobytes()).hexdigest() != ref['xy_sha256']:
            raise ValueError('unexpected circuit sample')
        samples[name] = pack(x), y[:, 0]
    return c, samples


def predict(model, count, batch):
    import torch
    pred = np.empty(count, dtype=np.uint8)
    with torch.inference_mode():
        for start in range(0, count, batch):
            keys = np.arange(start, min(start+batch, count), dtype='<u4')
            x = np.unpackbits(keys.view('u1').reshape(-1, 4)[:, :3], axis=1, bitorder='little')
            logits = model(torch.tensor(x, dtype=torch.float32)).numpy()[:, 0]
            if not np.isfinite(logits).all():
                raise ValueError('nonfinite logits')
            pred[start:start+len(x)] = logits > 0
            if (start+len(x)) % (1 << 20) == 0:
                print('scored', start+len(x), flush=True)
    return pred


def infer(source, folder, records, samples, dest):
    import torch
    from yan_mlp_large_compare import check_raw
    if json.loads((folder/'records.json').read_text()) != records:
        raise ValueError('wrong model records')
    check_raw(folder, records, source)
    import qec_decoder as author
    model = author.MLPDecoder(24, ratio=1.).eval()
    for rec in records:
        name = f"mlp-seed{rec['seed']}"
        weights = folder/name/'best.pt'
        target = dest/(name+'.npz')
        if target.exists():
            with np.load(target) as f:
                if f['weights'].item() != hashlib.sha256(weights.read_bytes()).hexdigest():
                    raise ValueError('weights changed')
            continue
        model.load_state_dict(torch.load(weights, map_location='cpu', weights_only=True))
        pred = predict(model, SHOTS, 1024)
        for split in ('selection', 'final'):
            with np.load(folder/name/(split+'-predictions.npz')) as f:
                if not np.array_equal(pred[samples[split][0]], f['neural'][:, 0]):
                    raise ValueError('full-domain predictions differ from sample replay')
        np.savez_compressed(target, bits=np.packbits(pred, bitorder='little'),
                            weights=hashlib.sha256(weights.read_bytes()).hexdigest())
        print(name, 'complete', flush=True)


def score(joint, decision, seen, base):
    error = np.where(decision, joint[0], joint[1])
    ref = np.where(base, joint[0], joint[1])
    diff = error - ref
    return dict(population_pct=float(100*error.sum()), minus_mwpm_pp=float(100*diff.sum()),
                seen_pp=float(100*diff[seen].sum()), novel_pp=float(100*diff[~seen].sum()))


def main():
    import pymatching
    from yan_lookup import all_matching
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--folder', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    dest = args.out
    dest.mkdir(parents=True, exist_ok=True)
    c, samples = inputs()
    records = json.loads((HIST/'records.json').read_text())
    if args.source and args.folder:
        infer(args.source, args.folder, records, samples, dest)
    joint = distribution(25, events(c.detector_error_model()))
    base = all_matching(pymatching.Matching.from_detector_error_model(c.detector_error_model(decompose_errors=True)))
    seen = np.zeros(SHOTS, dtype=bool)
    seen[samples['train'][0]] = True
    results = []
    for rec in records:
        with np.load(dest/f"mlp-seed{rec['seed']}.npz") as f:
            pred = np.unpackbits(f['bits'], bitorder='little')
            weights = f['weights'].item()
        if pred.shape != (SHOTS,):
            raise ValueError('incomplete population')
        counts = {}
        for name in ('selection', 'final'):
            k, y = samples[name]
            bad, mwpm = pred[k] != y, base[k] != y
            counts[name] = dict(errors=int(bad.sum()), mwpm_errors=int(mwpm.sum()),
                                paired_both_wrong=int((bad & mwpm).sum()))
            if any(rec['sets'][name][k] != v for k, v in counts[name].items()):
                raise ValueError('different paired counts')
        results.append(dict(seed=rec['seed'], epoch=rec['best_epoch'], weights_sha256=weights,
                            counts=counts, **score(joint, pred, seen, base)))
    summary = dict(mwpm_pct=score(joint, base, seen, base)['population_pct'], models=results,
                   mean={k: sum(r[k] for r in results)/len(results)
                         for k in ('population_pct', 'minus_mwpm_pp', 'seen_pp', 'novel_pp')})
    (dest/'metrics.json').write_text(json.dumps(summary, indent=2, allow_nan=False)+'\n')
    print(summary)


if __name__ == '__main__':
    main()
