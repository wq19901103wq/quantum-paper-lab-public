"""Independent full-budget Anteneh Fig. 11 training on the published simulated library.

From the project root, run this script with the qec scientific Python environment.
Rerun the same command to resume the latest atomic batch checkpoint.
"""
import argparse
import fcntl
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch
from torch import nn

from ensemble_author_inference import load_neural_classes, sha
from ensemble_optomech import write

RESULT = Path(__file__).resolve().parents[1]/'results/ensemble-optomech-fig11-20261211'
SOURCE = Path('tmp/research-all/ensemble-source')
MODEL_SHA = 'd5e856561f82a43ff36cb05b9fe34cdc46cd11128cb4b8366dc584f73de77ac8'


def load_data(source):
    folder = source/'data/abc_non_lin_om_data'
    data, rows, checks = {}, [], {}
    for split, n in [('train', 320000), ('test', 80000)]:
        root = folder/split
        x = np.load(root/'taus.npy')
        y = np.load(root/'deltas.npy')
        ids = np.load(root/'original_rows.npy')
        assert x.shape == (n, 80) and np.isfinite(x).all()
        assert y.shape == ids.shape == (n,)
        assert np.array_equal(y, (ids//4000+1)/10)
        assert np.array_equal(np.unique(y, return_counts=True)[1], np.full(100, n//100))
        rows.append(ids)
        data[split] = torch.from_numpy(x).float(), torch.from_numpy(-y).float()[:, None]
        checks[split] = dict(rows=n, per_detuning=n//100, label_mismatches=0,
                             stored_range=[float(y.min()), float(y.max())],
                             physical_range=[float(-y.max()), float(-y.min())],
                             sha256={f.name:sha(f) for f in sorted(root.glob('*.npy'))})
    assert np.array_equal(np.sort(np.concatenate(rows)), np.arange(400000))
    checks['distinct_original_rows'] = 400000
    checks['train_test_overlap'] = 0
    return data, checks


def save_checkpoint(path, state):
    tmp = path.with_suffix('.tmp')
    torch.save(state, tmp)
    tmp.replace(path)


@torch.inference_mode()
def evaluate(models, dataset, device, result):
    x, y = dataset
    predictions = []
    for model in models:
        model.to(device).eval()
        predictions.append(torch.cat([model(b.to(device))[:, 0].cpu() for b in x.split(250)]))
        model.cpu()
    estimate = torch.stack(predictions).mean(dim=0).numpy()
    truth = y.numpy().ravel()
    assert np.isfinite(estimate).all() and len(estimate) == 80000
    target = np.rint(truth*10).astype(int)
    points = []
    for label in range(-100, 0):
        mask = target == label
        assert mask.sum() == 800
        mse = np.mean((estimate[mask].astype(float)-truth[mask])**2)
        points.append(dict(delta=label/10, n=800, rmse=float(np.sqrt(mse+1e-8))))
    np.savez_compressed(result/'cnn-predictions.npz', estimate=estimate, truth=truth)
    write(result/'cnn-results.json', dict(members=10, epochs_each=50, points=points))


def train(source, result, device):
    source = source.resolve()
    plan_path = result/'training-plan.json'
    plan = json.loads(plan_path.read_text())
    assert sha(source/'ml/models.py') == MODEL_SHA
    data, checks = load_data(source)
    write(result/'labels.json', checks)
    load_neural_classes(source)
    from ml.models import EnsembleComponentConv
    cfg = plan['train']
    torch.manual_seed(cfg['seed'])
    models = [EnsembleComponentConv(out_features=200, hidden_dims=[128, 64, 32])
              for _ in range(cfg['members'])]
    cache = result/'cache'
    cache.mkdir(exist_ok=True)
    x, y = data['train']
    batches = len(x)//cfg['batch_size']
    epochs = cfg['epochs']
    assert batches*epochs*len(models) == cfg['total_member_updates'] == 640000
    signature = hashlib.sha256((sha(plan_path)+MODEL_SHA+json.dumps(checks,sort_keys=True)+device).encode()).hexdigest()
    start = time.monotonic()
    clock_start = datetime.now(timezone.utc).isoformat()
    session_updates = 0
    loss_fn = nn.GaussianNLLLoss()
    for j, model in enumerate(models):
        final = cache/f'member-{j:02d}.pt'
        if final.exists():
            saved = torch.load(final, map_location='cpu', weights_only=True)
            assert saved['signature'] == signature and saved['step'] == epochs*batches
            model.load_state_dict(saved['model'])
            continue
        ckpt = cache/'current.pt'
        model.to(device)
        opt = torch.optim.Adam(model.parameters(), lr=cfg['lr'], betas=tuple(cfg['betas']))
        steps = 0
        if ckpt.exists():
            state = torch.load(ckpt, map_location='cpu', weights_only=True)
            assert state['signature'] == signature
            if state['member'] == j:
                steps = state['step']
                model.load_state_dict(state['model'])
                opt.load_state_dict(state['optimizer'])
            else:
                assert state['member'] == j-1 and state['step'] == epochs*batches
        model.train()
        for epoch in range(steps//batches, epochs):
            gen = torch.Generator().manual_seed(cfg['seed']+j*epochs+epoch)
            order = torch.randperm(len(x), generator=gen).view(batches, cfg['batch_size'])
            for b in range(steps%batches, batches):
                idx = order[b]
                opt.zero_grad(set_to_none=True)
                mu, var = model(x[idx].to(device)).chunk(2, dim=1)
                loss = loss_fn(mu, y[idx].to(device), var)
                loss.backward()
                opt.step()
                value = loss.item()
                if not np.isfinite(value):
                    raise FloatingPointError(f'Non-finite train loss, member {j}, epoch {epoch}, batch {b}')
                steps += 1
                session_updates += 1
                if steps % 128 == 0 or steps == 1:
                    save_checkpoint(ckpt, dict(member=j, step=steps, signature=signature,
                                    model=model.state_dict(), optimizer=opt.state_dict()))
                    elapsed = time.monotonic()-start
                    write(result/'progress.json', dict(pid=os.getpid(), status='training', device=device,
                          started_session_utc=clock_start, updated_utc=datetime.now(timezone.utc).isoformat(),
                          completed_members=j, member=j+1, completed_member_epochs=steps//batches,
                          updates=j*epochs*batches+steps, planned=cfg['total_member_updates'],
                          session_updates=session_updates, elapsed_session_seconds=elapsed, latest_loss=value))
        model.cpu()
        save_checkpoint(final, dict(model=model.state_dict(), signature=signature, step=steps))
    evaluate(models, data['test'], device, result)
    from ensemble_optomech_compare import compare
    compare(result)
    write(result/'progress.json', dict(status='completed', completed_members=10, updates=640000, planned=640000,
          device=device, updated_utc=datetime.now(timezone.utc).isoformat()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--result', type=Path, default=RESULT)
    parser.add_argument('--device', choices=['mps', 'cuda', 'cpu'], default='mps')
    args = parser.parse_args()
    with (args.result/'.training.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        train(args.source, args.result, args.device)
