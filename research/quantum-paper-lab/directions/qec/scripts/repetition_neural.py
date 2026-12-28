"""Retrain the repetition-code decoders of Jarapla & Gundu (IJSRCSE 14(5), 914)."""

import argparse
import copy
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import perf_counter_ns

import numpy as np
import pymatching
import stim
import torch
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from torch import nn

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
MAIN = ('MLP', 'LSTM', 'Transformer')
ABLATE = ('LSTM-bit', 'Transformer-nopos', 'Transformer-bit', 'Transformer-bit-nopos')
DRIFT = (0.01, 0.02, 0.03, 0.05, 0.07)
RATES = (1000, 5000, 20000, 50000)


def memory(d, p):
    return stim.Circuit.generated(
        'repetition_code:memory', distance=d, rounds=5, after_clifford_depolarization=p
    )


def sample(d, p, n, seed):
    draws = memory(d, p).compile_detector_sampler(seed=seed)
    x, y = draws.sample(n, separate_observables=True)
    assert x.shape == (n, 6 * (d - 1)) and y.shape == (n, 1)
    return x, y[:, 0]


def split(y, seed, fit80=False):
    idx = np.arange(len(y))
    train, held = train_test_split(idx, test_size=0.2, random_state=seed, stratify=y)
    if fit80:
        return train, held, np.array([], dtype=int)
    fit, val = train_test_split(train, test_size=0.2, random_state=seed + 100, stratify=y[train])
    return fit, val, held


class Sequence(nn.Module):
    def __init__(self, name, d):
        super().__init__()
        self.width = 1 if '-bit' in name else d - 1
        self.lstm = name.startswith('LSTM')
        if self.lstm:
            self.body = nn.LSTM(self.width, 32, 2, batch_first=True)
        else:
            self.embed = nn.Linear(self.width, 32)
            self.pos = (
                None if 'nopos' in name else nn.Parameter(torch.randn(1, 6 * (d - 1) // self.width, 32))
            )
            layer = nn.TransformerEncoderLayer(32, 4, 64, dropout=0.1, batch_first=True)
            self.body = nn.TransformerEncoder(layer, 2, enable_nested_tensor=False)
        self.head = nn.Sequential(nn.Linear(32, 16), nn.ReLU(), nn.Linear(16, 1))

    def forward(self, x):
        seq = x.reshape(len(x), -1, self.width)
        if self.lstm:
            features = self.body(seq)[1][0][-1]
        else:
            z = self.embed(seq)
            features = self.body(z if self.pos is None else z + self.pos).mean(dim=1)
        return self.head(features)


def network(name, d):
    if name == 'MLP':
        return nn.Sequential(
            nn.Linear(6 * (d - 1), 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
        )
    return Sequence(name, d)


def threshold(probs, labels):
    """Strict > cut. Sweep groups of tied probabilities together, highest cut first."""
    distinct, inv = np.unique(probs.astype(float), return_inverse=True)
    gains = np.bincount(inv, weights=2 * labels.astype(float) - 1)
    best = int(np.argmax(np.r_[0, gains[::-1].cumsum()]))
    if best == 0:
        return 1.0
    if best == len(distinct):
        return float(np.nextafter(distinct[0], -np.inf))
    return float((distinct[-best - 1] + distinct[-best]) / 2)


@torch.inference_mode()
def predict(net, x):
    net.eval()
    return (
        torch.cat([net(b) for b in torch.from_numpy(x).float().split(1024)])
        .flatten()
        .sigmoid()
        .numpy()
        .astype(float)
    )


def fit_model(name, d, x, y, fit, val, seed):
    torch.manual_seed(seed)
    net = network(name, d)
    opt = torch.optim.Adam(net.parameters(), lr=0.001)
    weight = float((~y[fit]).sum() / y[fit].sum())
    loss = nn.BCEWithLogitsLoss(pos_weight=torch.tensor([weight]))
    xt, yt = torch.from_numpy(x[fit]).float(), torch.from_numpy(y[fit, None]).float()
    xv, yv = torch.from_numpy(x[val]).float(), torch.from_numpy(y[val, None]).float()
    generator = torch.Generator().manual_seed(seed + 5000)
    best, epoch_best, history = float('inf'), 0, []
    for epoch in range(1, 101):
        net.train()
        for ix in torch.randperm(len(fit), generator=generator).split(128):
            opt.zero_grad(set_to_none=True)
            loss(net(xt[ix]), yt[ix]).backward()
            opt.step()
        net.eval()
        with torch.inference_mode():
            value = float(loss(net(xv), yv))
        history.append(value)
        if value < best:
            best, epoch_best, state = value, epoch, copy.deepcopy(net.state_dict())
        if epoch - epoch_best >= 15:
            break
    net.load_state_dict(state)
    probs = predict(net, x[val])
    cut = threshold(probs, y[val])
    return net, dict(
        init=seed,
        params=sum(p.numel() for p in net.parameters()),
        weight=weight,
        epochs=epoch,
        best_epoch=epoch_best,
        val_loss=history,
        threshold=cut,
        validation_errors=int(((probs > cut) != y[val]).sum()),
    )


def metrics(y, pred, probs=None):
    n = len(y)
    tp, fp, fn, tn = (int(np.sum(v)) for v in (y & pred, ~y & pred, y & ~pred, ~y & ~pred))
    result = dict(
        n=n,
        errors=fp + fn,
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        ler=100 * (fp + fn) / n,
        accuracy=100 * (tp + tn) / n,
        recall=tp / (tp + fn),
        balanced=0.5 * (tp / (tp + fn) + tn / (tn + fp)),
        f1=2 * tp / (2 * tp + fp + fn),
    )
    if probs is not None:
        result['auc'] = float(roc_auc_score(y, probs))
        result['ler_at_half'] = 100 * float(np.mean((probs > 0.5) != y))
    return result


def fingerprint(x, y):
    return hashlib.sha256(x.tobytes() + y.tobytes()).hexdigest()


def evaluate(x, y, matching, nets, info):
    mw = matching.decode_batch(x)[:, 0].astype(bool)
    rows = {'Majority': metrics(y, np.zeros_like(y)), 'MWPM': metrics(y, mw)}
    for name, net in nets.items():
        probs = predict(net, x)
        pred = probs > info[name]['threshold']
        row = metrics(y, pred, probs)
        row['wrong_only_network'] = int(np.sum((pred != y) & (mw == y)))
        row['wrong_only_matching'] = int(np.sum((pred == y) & (mw != y)))
        rows[name] = row
    return dict(test_sha256=fingerprint(x, y), scores=rows)


def matcher(d, p):
    dem = memory(d, p).detector_error_model(decompose_errors=True)
    return pymatching.Matching.from_detector_error_model(dem)


def train_case(job):
    family, d, n, i, work = job
    key = f'{family}-d{d}-n{n}-s{i}'
    record = work / (key + '.json')
    if record.exists():
        return key + ' cached'
    low = family == 'low'
    scale = family.startswith('scale')
    p = 0.003 if low else 0.05
    base = 100000 * d + 100 * i + (10 * n if scale else 0) + (60 if low else 0)
    x, y = sample(d, p, n, base)
    train, val, test = split(y, base + 1, family == 'scale80')
    mt = matcher(d, p)
    names = ('MLP',) if low else MAIN
    if family == 'distance' and d == 5:
        names += ABLATE
    info, nets = {}, {}
    for name in names:
        net, stats = fit_model(name, d, x, y, train, val, base + 2)
        info[name], nets[name] = stats, net
        if family == 'distance' and d in (5, 11) and i == 0 and name in MAIN:
            torch.save(net.state_dict(), work / f'd{d}-{name}.pt')
    xt, yt = sample(5, 0.05, 5000, 9000001) if scale else (x[test], y[test])
    data = dict(
        family=family,
        d=d,
        n=n,
        p=p,
        seed=i,
        stim_seed=base,
        split_seed=base + 1,
        train=len(train),
        val=len(val),
        train_sha256=fingerprint(x[train], y[train]),
        val_sha256=fingerprint(x[val], y[val]),
        fit=info,
        **evaluate(xt, yt, mt, nets, info),
    )
    if family == 'distance' and d == 5 and i < 3:
        data['drift'] = []
        for j, rate in enumerate(DRIFT):
            source = 8000000 + 10 * i + j
            xd, yd = sample(5, rate, 10000, source)
            data['drift'].append(
                dict(p=rate, stim_seed=source, **evaluate(xd, yd, mt, {k: nets[k] for k in MAIN}, info))
            )
    tmp = record.with_suffix('.part')
    tmp.write_text(json.dumps(data, allow_nan=False))
    tmp.replace(record)
    return key + ' ' + str([(k, stats['epochs']) for k, stats in info.items()])


def jobs(work):
    for n in reversed(RATES):
        for i in range(3):
            for family in ('scale80', 'scale64'):
                yield family, 5, n, i, work
    for i in range(5):
        for d in (5, 11, 3, 7):
            yield 'distance', d, 5000, i, work
        yield 'low', 11, 5000, i, work


if __name__ == '__main__':
    from concurrent.futures import as_completed

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--workers', type=int, default=5)
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        tasks = [executor.submit(train_case, job) for job in jobs(args.work)]
        for task in as_completed(tasks):
            print(task.result(), flush=True)
