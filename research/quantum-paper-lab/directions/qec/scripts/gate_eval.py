"""Matched tests, teacher agreement, batch speed and the independent MWPM grid."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pymatching
import torch

from gate_train import DISTANCES, NOISE, N, circuit, digest, jobs, key, match, sample, stream

THRESHOLDS = (.60, .70, .80, .90, .95)
BATCHES = (1, 8, 16, 32, 64, 128, 256, 512)


def load_model(folder, width, fit):
    from decoder.neural.model import SyndromeDecoder
    weights = torch.load(folder/'best_model.pt', map_location='cpu', weights_only=True)
    assert weights['epoch']+1 == fit['best_epoch']
    assert digest(*(a.numpy() for a in weights['model_state_dict'].values())) == fit['weights_sha256']
    model = SyndromeDecoder(width, 2)
    model.load_state_dict(weights['model_state_dict'])
    return model.eval()


@torch.no_grad()
def infer(model, x):
    preds, scores, seconds = [], [], 0.
    for start in range(0, len(x), 1024):
        batch = torch.tensor(x[start:start+1024], dtype=torch.float32)
        t = perf_counter()
        logits = model(batch)
        seconds += perf_counter()-t
        conf, pred = torch.softmax(logits, 1).max(1)
        preds.append(pred.numpy())
        scores.append(conf.numpy())
    return np.concatenate(preds), np.concatenate(scores), seconds


def route(y, pred, confidence, fallback, threshold):
    """Always score real logical flips. Teacher agreement has a different denominator of errors."""
    send = confidence < threshold
    before = pred != y
    after = np.where(send, fallback, pred) != y
    return dict(threshold=threshold, sent=int(send.sum()), wrong=int(after.sum()),
                fixed=int((before & ~after).sum()), introduced=int((~before & after).sum()),
                sent_nn_wrong=int((send & before).sum()), sent_mwpm_wrong=int((send & (fallback != y)).sum()),
                disagree=int((~send & (pred != fallback)).sum()))


def evaluate(model, mode, d, p, seed, stage=1):
    c = circuit(mode, d, p)
    sid = stream(d, p, seed, stage)
    x, y = sample(c, N, sid)
    pred, conf, sec = infer(model, x)
    teacher = match(c, x)
    split = match(c, x, True)
    bins, edges = np.histogram(conf, bins=30)
    record = dict(n=N, stim_seed=sid, samples_sha256=digest(x, y),
                  predictions_sha256=digest(pred, conf, teacher, split),
                  positive=int(y.sum()), nn_wrong=int((pred != y).sum()),
                  mwpm_wrong=int((teacher != y).sum()), split_wrong=int((split != y).sum()),
                  disagree=int((pred != teacher).sum()), confidence=float(conf.astype(float).mean()),
                  seconds=sec, histogram=bins.tolist(), bounds=[float(edges[0]), float(edges[-1])])
    if d == 7:
        for name, fallback in [('gate', teacher), ('split_gate', split)]:
            record[name] = [route(y, pred, conf, fallback, th) for th in THRESHOLDS]
        # Save a concrete counterexample for auditing the assumption "routed = correct".
        bad = np.flatnonzero((conf < .95) & (teacher != y))
        if len(bad):
            i = int(bad[0])
            record['example'] = dict(index=i, detectors=np.flatnonzero(x[i]).tolist(),
                                     logical=int(y[i]), nn=int(pred[i]), mwpm=int(teacher[i]),
                                     split=int(split[i]), confidence=float(conf[i]))
    return record


@torch.no_grad()
def throughput(model, x):
    data = torch.tensor(x, dtype=torch.float32)
    results = []
    for repeat in range(5):
        for b in BATCHES:
            t = perf_counter()
            for i in range(0, len(data), b):
                model(data[i:i+b])
            seconds = perf_counter()-t
            results.append(dict(batch=b, repeat=repeat, seconds=seconds))
    return results


def grid(mode, d, p, model=None):
    # Run the same 5,000-shot aggregate as run_baseline.py. Time construction, sampling,
    # decoding and scoring together. NN and actual routing are evaluated afterwards.
    trials = []
    for i in range(6):
        sid = stream(d, p, 42, 10+i)
        t = perf_counter()
        c = circuit(mode, d, p)
        dem = c.detector_error_model()
        x, y = sample(c, 5000, sid)
        matcher = pymatching.Matching.from_detector_error_model(dem)
        m = matcher.decode_batch(x)[:, 0]
        errors = int((m != y).sum())
        elapsed = perf_counter()-t
        row = dict(stim_seed=sid, samples_sha256=digest(x, y), mwpm_wrong=errors,
                   seconds=elapsed)
        if model is not None:
            pred, conf, sec = infer(model, x)
            row.update(nn_wrong=int((pred != y).sum()), gate_wrong=route(y, pred, conf, m, .95)['wrong'],
                       forward_seconds=sec)
        trials.append(row)
    return dict(d=d, p=p/10000, mode=mode, detectors=c.num_detectors, observables=c.num_observables,
                lines=len(str(c).splitlines()), edges=matcher.num_edges, trials=trials)


def run(work, output):
    torch.set_num_threads(1)
    data = dict(fits={}, scores={}, grids=[], throughput={})
    for job in jobs():
        mode, d, p, seed = job
        name = key(*job)
        fit = json.loads((work/name/'fit.json').read_text())
        data['fits'][name] = fit
        model = load_model(work/name, circuit(mode, d, p).num_detectors, fit)
        if mode == 'paper' and seed == 42:
            data['grids'].append(grid(mode, d, p, model))
        if d == 7 or p == 10:
            score = data['scores'][name] = {'held': evaluate(model, *job)}
            if mode == 'repo':
                score['file'] = evaluate(model, *job, stage=0)
                if d == 7 and seed == 42:
                    score['frozen'] = {str(a): evaluate(model, mode, d, a, seed)
                                       for a in NOISE if a != p}
            if (d, p, seed) == (7, 10, 42):
                x, _ = sample(circuit(mode, d, p), N, stream(d, p, seed, int(mode == 'paper')))
                data['throughput'][mode] = throughput(model, x)
        print('EVAL', name, flush=True)
    for d in DISTANCES:
        for p in NOISE:
            data['grids'].append(grid('repo', d, p))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, indent=1)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    options = parser.parse_args()
    run(options.work, options.output)
