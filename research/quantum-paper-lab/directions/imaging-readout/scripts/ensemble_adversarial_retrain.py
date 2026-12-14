"""Independently retrain the ten Fig. 6 ensemble members with FGSM."""
import argparse
import copy
import ctypes
import json
import math
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import torch
from torch import nn

from ensemble_author_inference import sha
from ensemble_one_parameter import DATA, DIRECTION, PARENT, data, network, setup_worker
from ensemble_two_parameter import KERNEL, save_json
from ensemble_one_parameter import RESULT as CLEAN

RESULT = DIRECTION / 'results/ensemble-adversarial-retrain-20261211'
CACHE = Path('tmp/anteneh-1d-adversarial')
EXTRA_KERNEL = Path(__file__).with_name('ensemble_histogram_input_gradient.c')
AUTHOR_RUN = DATA/'mlruns/317560054260808253/2b395482675d4ea98c8817b2037db293'
SEED = 20261311
EPSILON = 1.0


def make_plan():
    archived = {f.name: f.read_text().strip() for f in (AUTHOR_RUN/'params').iterdir()}
    single = json.loads((CLEAN/'training-plan.json').read_text())
    trial = single['trials'][single['winner']]
    assert archived['adversarial'] == 'True' and archived['single_model_run_id'] == PARENT
    assert trial['trial'] == int(archived['best_trial_number']) == 8
    assert archived['best_model_uri'] == f"runs:/{trial['run_id']}/torch_model"
    for key in ('lr','beta1','beta2','batch_size','num_bins','dropout'):
        assert trial['params'][key] == archived[key]
    epochs = int(archived['early_stopping_epoch'])
    members = int(archived['ensemble_size'])
    for i in range(members):
        lines = (AUTHOR_RUN/f'metrics/val/epoch_rmse__model_{i+1}').read_text().splitlines()
        assert [int(s.split()[2]) for s in lines] == list(range(1, epochs+1))
    assert epochs == trial['epochs'] == 146 and members == 10
    assert float(archived['feature_noise_std']) == float(archived['label_noise_std']) == 0
    return dict(archived=archived, trial=trial, members=members, epochs=epochs, train_n=32000, val_n=8000,
                member_seeds=list(range(SEED,SEED+members)), epsilon=EPSILON, input_clip_training=False,
                selection='Use all ten members at the last logged epoch; use published trial for the single.',
                test='Fig. 6: 40 detunings x 10000 records, 48 waits, sigma=.76, NumPy seed 42, minimum .001.',
                primary='Per-detuning RMSE/gamma. Equal-weight mean is a summary of the 40 RMSEs.',
                baseline='Previously retrained ordinary single, same 20-trial replay; Bayesian reference on clean and jittered data.',
                model='Driven two-level atom, gamma=Omega=1, uniform training detuning [0,5]. Gaussian NLL(clean)+Gaussian NLL(FGSM).')


def kernels():
    lib = ctypes.CDLL(str((CACHE/'histogram.so').resolve()))
    ptr, integer, real = ctypes.c_void_p, ctypes.c_int, ctypes.c_float
    lib.histogram.argtypes = [ptr,ptr,integer,integer,integer,real,ptr,ptr]
    lib.histogram.restype = None
    lib.input_gradient.argtypes = [ptr,ptr,ptr,integer,integer,integer,real,ptr]
    lib.input_gradient.restype = None
    return lib


class CountsWithInputGrad(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x, centers, log_sigma, lib):
        x = x.contiguous()
        ctx.lib, ctx.sigma = lib, log_sigma.exp().item()
        counts = x.new_zeros(len(x),len(centers))
        deriv = torch.zeros_like(counts) if ctx.needs_input_grad[2] else None
        lib.histogram(x.data_ptr(), centers.data_ptr(), len(x), x.shape[1], len(centers),
                      ctx.sigma, counts.data_ptr(), deriv.data_ptr() if deriv is not None else None)
        ctx.save_for_backward(x,centers,deriv)
        return counts

    @staticmethod
    def backward(ctx, grad):
        x, centers, deriv = ctx.saved_tensors
        dx = None
        if ctx.needs_input_grad[0]:
            dx = torch.empty_like(x)
            grad = grad.contiguous()
            ctx.lib.input_gradient(x.data_ptr(), centers.data_ptr(), grad.data_ptr(), len(x),
                                   x.shape[1], len(centers), ctx.sigma, dx.data_ptr())
        return dx, None, (grad*deriv).sum() if deriv is not None else None, None


def accelerate(net, lib):
    layer = net.hidden_layers[0]
    def forward(x):
        counts = CountsWithInputGrad.apply(x, layer.bin_centers, layer.log_sigma, lib)
        return counts/(counts.sum(1,keepdim=True)+1e-8)
    layer.forward = forward


def fgsm(net, x, y, objective):
    features = x.detach().requires_grad_()
    mu, variance = net(features).chunk(2, dim=1)
    clean = objective(mu,y,variance)
    grad, = torch.autograd.grad(clean,features,retain_graph=True)
    mu, variance = net(x.detach()+EPSILON*grad.sign()).chunk(2,dim=1)
    return clean+objective(mu,y,variance), grad


def optimizer(net, params):
    return torch.optim.Adam(net.parameters(), lr=float(params['lr']), weight_decay=float(params['weight_decay']),
                            betas=(float(params['beta1']),float(params['beta2'])))


def probe(net, x, y, params, lib):
    # Compare both train-mode forwards, raw input gradients and the combined Adam update.
    x = x.clone()
    x[0,:5] = x.new_tensor([-.5,.001,99.9,100.3,110])
    nets = [copy.deepcopy(net),copy.deepcopy(net)]
    accelerate(nets[1],lib)
    start_rng = torch.get_rng_state()
    outputs = []
    for model in nets:
        torch.set_rng_state(start_rng)
        opt = optimizer(model,params)
        loss, grad = fgsm(model.train(),x,y,nn.GaussianNLLLoss())
        loss.backward()
        opt.step()
        outputs.append((loss.item(),grad))
    (l0,g0),(l1,g1) = outputs
    sign_changes = int((g0.sign()!=g1.sign()).sum())
    significant = int(((g0.sign()!=g1.sign()) & (g0.abs()>1e-6)).sum())
    weight_diff = max(float((a-b).detach().abs().max()) for a,b in zip(nets[0].parameters(),nets[1].parameters()))
    result = dict(inputs=g0.numel(), sign_changes=sign_changes, significant_sign_changes=significant,
                  max_input_gradient_error=float((g0-g1).abs().max()),loss_error=abs(l0-l1),max_adam_step_error=weight_diff)
    # BatchNorm makes certain parameter gradients nearly zero; Adam can magnify such residuals.
    assert significant == 0 and sign_changes <= 1 and result['max_input_gradient_error'] < 1e-4, result
    assert abs(l0-l1)<2e-4 and weight_diff<9e-4, result
    torch.set_rng_state(start_rng)
    return result


def fit(i):
    plan = json.loads((RESULT/'training-plan.json').read_text())
    params, epochs = plan['trial']['params'], plan['epochs']
    batch, seed = int(params['batch_size']), plan['member_seeds'][i]
    name = f'member-{i:02}'
    info, weights, ckpt = RESULT/f'{name}.json', RESULT/f'{name}.pt', CACHE/f'{name}.pt'
    if info.exists() and weights.exists():
        record = json.loads(info.read_text())
        assert record['seed']==seed and record['epochs']==epochs and record['weights_sha256']==sha(weights)
        return
    torch.manual_seed(seed)
    x,y = data('train')
    vx,vy = data('val')
    net = network(params,True)
    assert EPSILON == .01*net.max_val
    lib = kernels()
    checks = probe(net,x[:32],y[:32],params,lib)
    accelerate(net,lib)
    opt, objective = optimizer(net,params), nn.GaussianNLLLoss()
    history, elapsed = [], 0
    if ckpt.is_file():
        saved = torch.load(ckpt,weights_only=True)
        assert saved['seed']==seed and saved['plan_sha256']==sha(RESULT/'training-plan.json')
        net.load_state_dict(saved['net'])
        opt.load_state_dict(saved['adam'])
        torch.set_rng_state(saved['rng'])
        history,elapsed = saved['history'], saved['seconds']
    start = time.monotonic()
    for epoch in range(len(history)+1,epochs+1):
        net.train()
        losses = []
        for idx in torch.randperm(len(x)).split(batch):
            opt.zero_grad(set_to_none=True)
            loss,_ = fgsm(net,x[idx],y[idx],objective)
            loss.backward()
            opt.step()
            losses.append(loss.detach())
        net.eval()
        with torch.no_grad():
            means = torch.cat([net(b)[:,:1] for b in vx.split(512)])
            rmse = ((means-vy).square().mean()+1e-8).sqrt().item()
        value = torch.stack(losses).mean().item()
        assert math.isfinite(rmse) and math.isfinite(value)
        history.append([epoch,value,rmse])
        if epoch==1 or epoch%10==0:
            tmp = ckpt.with_suffix('.part')
            torch.save(dict(seed=seed, plan_sha256=sha(RESULT/'training-plan.json'), net=net.state_dict(),
                            adam=opt.state_dict(), rng=torch.get_rng_state(), history=history,
                            seconds=elapsed+time.monotonic()-start),tmp)
            tmp.replace(ckpt)
            print(f'{name} {epoch}/{epochs} validation RMSE {rmse:.5f}',flush=True)
    torch.save(net.state_dict(),weights)
    save_json(info,dict(seed=seed,epochs=epochs,batch=batch,updates=epochs*math.ceil(len(x)/batch),
                        weights_sha256=sha(weights),initial_probe=checks,final_sigma=net.hidden_layers[0].log_sigma.exp().item(),
                        history_columns=['epoch','mean_sum_of_clean_and_adversarial_NLL','clean_validation_RMSE'],
                        history=history,seconds=elapsed+time.monotonic()-start))
    print(f'{name} finished',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=5)
    args = parser.parse_args()
    CACHE.mkdir(exist_ok=True,parents=True)
    RESULT.mkdir(exist_ok=True,parents=True)
    subprocess.run(['cc','-O3','-fPIC','-shared',str(KERNEL),str(EXTRA_KERNEL),'-o',str(CACHE/'histogram.so')],check=True)
    plan = make_plan()
    save_json(RESULT/'training-plan.json',plan)
    with ProcessPoolExecutor(args.workers,mp_context=get_context('spawn'),initializer=setup_worker) as pool:
        list(pool.map(fit,range(plan['members'])))
