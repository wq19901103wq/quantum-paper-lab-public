"""Replay the published one-parameter trials (Figs. 3–5) and final ten-member training budget.

Run from the workspace root. Candidate configurations and realized stopping/pruning
epochs come from the corresponding MLflow archive. The test set is only opened by comparison.
"""
import argparse
import ast
import json
import math
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path
import subprocess
import time

import numpy as np
import torch
from torch import nn

from ensemble_author_inference import load_neural_classes, sha
from ensemble_two_parameter import histogram_forward, save_json, KERNEL, SOURCE
from ensemble_two_parameter import load_kernel as load_shared_kernel
import ensemble_two_parameter as shared

DIRECTION = Path(__file__).resolve().parents[1]
RESULT = DIRECTION/'results/ensemble-one-parameter-20261210'
CACHE = Path('tmp/anteneh-1d')
DATA = Path('tmp/research-all/ensemble')
TEST = Path('tmp/research-all/ensemble-test')
SINGLE = DATA/'mlruns/129589046160618173'
PARENT = 'd58675227a444d6692795d289a1178c9'
ENS = DATA/'mlruns/317560054260808253/4c31804a77724d85aa3c2d95c1d3db82'
SEED = 20261210


NOISE_RUNS = {
    'feature': ('141fe5017b2d4c70ab7e737653b39df9', 'f410556cdf244eafa04a65957a1da985'),
    'label': ('6f0556c0c023485e9f27c229b44f7803', 'eaab7fbc04c14dd68bd019c00216c03b'),
}
CONDITION = 'clean'


def set_condition(condition):
    global CONDITION, RESULT, CACHE, PARENT, ENS, SEED
    if condition == CONDITION:
        return
    if condition not in NOISE_RUNS:
        raise ValueError(condition)
    CONDITION = condition
    PARENT, ensemble_id = NOISE_RUNS[condition]
    ENS = DATA/'mlruns/317560054260808253'/ensemble_id
    assert (ENS/'params/single_model_run_id').read_text().strip() == PARENT
    RESULT = DIRECTION/f'results/ensemble-{condition}-retrain-20261211'
    CACHE = Path(f'tmp/anteneh-1d-{condition}')
    SEED = 20261211


def noise_settings():
    params = SINGLE/PARENT/'params'
    return dict(feature=float((params/'feature_noise_std').read_text()),
                label=float((params/'label_noise_std').read_text()),
                seed=int((params/'seed').read_text()))


def noisy_array(array, std, seed, waiting_times):
    # ml/data.py uses legacy NumPy Gaussian draws on the full float64 array.
    noisy = array + np.random.RandomState(seed).normal(0., std, array.shape)
    return noisy.clip(min=.001) if waiting_times else np.abs(noisy)


def metric(path):
    return float(path.read_text().splitlines()[-1].split()[1])


def plan():
    trials = []
    for tag in SINGLE.glob('*/tags/mlflow.parentRunId'):
        if tag.read_text().strip() != PARENT:
            continue
        run = tag.parents[1]
        params = {p.name: p.read_text().strip() for p in (run/'params').iterdir()}
        epoch = int((run/'metrics/val/epoch_rmse').read_text().splitlines()[-1].split()[2])
        is_complete = (run/'metrics/rmse').exists()
        trials.append(dict(trial=int((run/'tags/mlflow.runName').read_text().split()[-1]),
            run_id=run.name, params=params, epochs=epoch, author_completed=is_complete,
            author_val_rmse=metric(run/'metrics/val/epoch_rmse')*8000))
    trials.sort(key=lambda t:t['trial'])
    assert [t['trial'] for t in trials] == list(range(20))
    winner = int((SINGLE/PARENT/'params/best_trial_number').read_text())
    assert winner == min((t for t in trials if t['author_completed']),key=lambda t:t['author_val_rmse'])['trial']
    members = int((ENS/'params/ensemble_size').read_text())
    assert {int((ENS/f'metrics/val/epoch_rmse__model_{i+1}').read_text().splitlines()[-1].split()[2])
            for i in range(members)} == {trials[winner]['epochs']}
    return dict(trials=trials, winner=winner, members=members, condition=CONDITION,
        noise=noise_settings(), parent_id=PARENT, ensemble_id=ENS.name,
        author_test_rmse=dict(single=metric(SINGLE/PARENT/'metrics/mean_test_rmse'),
                              ensemble=metric(ENS/'metrics/mean_test_rmse')))


def load_kernel():
    shared.LIBRARY = CACHE/'histogram.so'
    return load_shared_kernel()


def setup_worker(condition="clean"):
    set_condition(condition)
    torch.set_num_threads(1)
    load_neural_classes(SOURCE.resolve())


def data(split):
    x, y = [np.load(DATA/f'{split}_{k}_1D.npy') for k in ('data','labels')]
    settings = noise_settings()
    if settings['feature']:
        x = noisy_array(x, settings['feature'], settings['seed'], True)
    if settings['label']:
        y = noisy_array(y, settings['label'], settings['seed'], False)
    x, y = torch.from_numpy(x).float(), torch.from_numpy(y).float()
    assert x.shape == (32000 if split=='train' else 8000,48) and y.shape == (len(x),)
    return x, y[:,None]


def network(params, component):
    from ml.models import HistogramNetwork, EnsembleComponent
    cls = EnsembleComponent if component else HistogramNetwork
    return cls(num_bins=int(params['num_bins']), hidden_dims=ast.literal_eval(params['hidden_layer_sizes']),
               init_sigma=.1 if component else 1., dropout=float(params['dropout']))


def probe(layer, x, kernel):
    coeff = torch.rand((len(x),len(layer.bin_centers)),generator=torch.Generator().manual_seed(147))
    ref = layer(x)
    grad = torch.autograd.grad((ref*coeff).sum(),layer.log_sigma)[0]
    actual = histogram_forward(layer,kernel)(x)
    deriv = torch.autograd.grad((actual*coeff).sum(),layer.log_sigma)[0]
    errs = [float((actual-ref).detach().abs().max()), abs((deriv-grad).item())]
    assert errs[0]<3e-6 and errs[1]<4e-5, errs
    return errs


def fit(task):
    from ml.loss import RMSELoss, MSLELoss
    name, config, seed = task
    info = RESULT/f'{name}.json'
    weights = RESULT/f'{name}.pt'
    if info.exists() and weights.is_file():
        prior = json.loads(info.read_text())
        assert sha(weights) == prior['weights_sha256'] and prior['seed'] == seed
        assert prior.get('condition', 'clean') == CONDITION and prior['epochs'] == config['epochs']
        return
    start = time.monotonic()
    component = name.startswith('member')
    params = config['params']
    batch = int(params['batch_size'])
    epochs = config['epochs']
    torch.manual_seed(seed)
    x,y = data('train')
    vx,vy = data('val')
    net = network(params,component)
    layer = net.hidden_layers[0]
    kernel = load_kernel()
    original = layer.forward
    checks = [probe(layer,x[:16],kernel)]
    layer.forward = histogram_forward(layer,kernel)
    opt = torch.optim.Adam(net.parameters(),lr=float(params['lr']),
        betas=(float(params['beta1']),float(params['beta2'])),weight_decay=float(params['weight_decay']))
    objective = nn.GaussianNLLLoss() if component else {'MSLELoss':MSLELoss,'RMSELoss':RMSELoss}[params['train_loss_function']]()
    val_loss = RMSELoss()
    history = []
    ckpt = CACHE/f'{name}.pt'
    elapsed = 0
    if ckpt.exists():
        saved = torch.load(ckpt,weights_only=True)
        assert saved.get('condition', 'clean') == CONDITION and saved.get('seed', seed) == seed
        net.load_state_dict(saved['net'])
        opt.load_state_dict(saved['adam'])
        torch.set_rng_state(saved['rng'])
        history = saved['history']
        elapsed = saved['seconds']
    for epoch in range(len(history)+1,epochs+1):
        net.train()
        costs = []
        for indices in torch.randperm(len(x)).split(batch):
            opt.zero_grad(set_to_none=True)
            out = net(x[indices])
            loss = objective(out[:,:1], y[indices], out[:,1:]) if component else objective(out,y[indices])
            loss.backward()
            opt.step()
            costs.append(loss.detach())
        net.eval()
        with torch.no_grad():
            pred = torch.cat([net(b)[:,:1] for b in vx.split(512)])
            rmse = val_loss(pred,vy).item()
        assert math.isfinite(rmse), (name,epoch)
        history.append([epoch,torch.stack(costs).mean().item(),rmse])
        if epoch == 1 or epoch % 10 == 0:
            tmp = ckpt.with_suffix('.part')
            torch.save(dict(condition=CONDITION,seed=seed,net=net.state_dict(),adam=opt.state_dict(),rng=torch.get_rng_state(),
                            history=history,seconds=elapsed+time.monotonic()-start),tmp)
            tmp.replace(ckpt)
            print(f'{name} {epoch}/{epochs} val {rmse:.5f}',flush=True)
    layer.forward = original
    checks.append(probe(layer,vx[:16],kernel))
    torch.save(net.state_dict(),weights)
    save_json(info,dict(name=name,condition=CONDITION,trial=config['trial'],seed=seed,epochs=epochs,batch=batch,
        updates=epochs*math.ceil(len(x)/batch),final_val_rmse=history[-1][-1],
        final_sigma=layer.log_sigma.detach().exp().item(),history_columns=['epoch','mean_batch_loss','validation_rmse'],
        history=history,weights_sha256=sha(weights),probe_errors=checks,seconds=elapsed+time.monotonic()-start))
    print(f'finished {name}: {epochs} epochs, val {history[-1][-1]:.6f}',flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--condition', choices=['clean', *NOISE_RUNS], default='clean')
    args=parser.parse_args()
    set_condition(args.condition)
    CACHE.mkdir(parents=True,exist_ok=True)
    RESULT.mkdir(parents=True,exist_ok=True)
    subprocess.run(['cc','-O3','-shared','-fPIC',str(KERNEL),'-o',str(CACHE/'histogram.so')],check=True)
    p = plan()
    save_json(RESULT/'training-plan.json',p)
    jobs=[(f'trial-{t["trial"]:02}',t,SEED+t['trial']) for t in p['trials']]
    jobs += [(f'member-{i:02}',p['trials'][p['winner']],SEED+100+i) for i in range(p['members'])]
    # Run the published comparison models first. A failed worker aborts the
    # pool rather than repeatedly relaunching workers after a native error.
    jobs.sort(key=lambda job: not (job[0].startswith('member') or job[1]['trial'] == p['winner']))
    with ProcessPoolExecutor(args.workers, mp_context=get_context('spawn'), initializer=setup_worker, initargs=(args.condition,)) as pool:
        for _ in pool.map(fit,jobs,chunksize=1):
            pass


if __name__=='__main__':
    main()
