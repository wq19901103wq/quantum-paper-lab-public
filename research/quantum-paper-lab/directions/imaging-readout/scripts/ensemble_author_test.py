"""Recompute the noiseless 1D test in 2509.10756v3 Fig. 3.

Author neural classes/weights and exact 400,000 archived trajectories; Bayesian
posterior mean on 500 points in [0,5], as Appendix A (not the notebook's NUTS
example with [0,2.1]). Log scaling and batching only change numerical execution.
"""
import argparse
import importlib.util
import json
import platform
import resource
import sys
import time
from pathlib import Path

import numpy as np
import torch
from scipy.integrate import cumulative_trapezoid

from ensemble_author_inference import load_neural_classes, sha


def bayes_mean(author, x, grid):
    pdf = author.compute_waiting_time(x[:, :, None], 1., grid[None, None, :])
    if np.any(pdf < 0) or not np.isfinite(pdf).all():
        raise ValueError('Negative or nonfinite waiting-time density')
    # The resonance distribution has nodes. A zero at one parameter value
    # excludes that value, not the entire trajectory. Retain the author's
    # likelihood rather than flooring zeros to an arbitrary positive density.
    with np.errstate(divide='ignore'):
        loglik = np.log(pdf).sum(axis=1)
    if not np.isfinite(loglik).any(axis=1).all():
        raise ValueError('No finite posterior support on the parameter grid')
    weights = np.exp(loglik-loglik.max(axis=1, keepdims=True))
    return np.trapz(weights*grid, grid, axis=1)/np.trapz(weights, grid, axis=1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source','data','labels','ensemble','single','output'):
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--batch-size',type=int,default=128)
    p.add_argument('--threads',type=int,default=2)
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False)
    started=time.perf_counter()
    torch.set_num_threads(a.threads)
    omitted=load_neural_classes(a.source.resolve())
    x=np.load(a.data,mmap_mode='r'); y=np.load(a.labels)
    assert x.shape==(40,10000,48) and y.shape==(40,)
    np.testing.assert_allclose(y,np.linspace(0,2.1,40),rtol=0,atol=1e-14)
    assert np.isfinite(x).all() and np.all(x>0)
    spec=importlib.util.spec_from_file_location('author_bayes',a.source/'ml/bayes.py')
    author=importlib.util.module_from_spec(spec);spec.loader.exec_module(author)
    # Author function imports cumulative_trapezoid but calls its old name.
    author.cumtrapz=cumulative_trapezoid
    grid=np.linspace(0,5,500)
    probe=x[[0,10,20,39],0,:]
    expected=np.array([author.get_estimates_Bayesian(t,only_mean=True) for t in probe])
    actual=bayes_mean(author,probe,grid)
    np.testing.assert_allclose(actual,expected,rtol=1e-12,atol=1e-12)
    comparisons=dict(author_grid_probe_max_abs=float(abs(expected-actual).max()))
    methods={n:torch.load(getattr(a,n),map_location='cpu',weights_only=False).eval()
             for n in ('single','ensemble')}
    arrays={'delta':y};records=[];times={n:0. for n in ('single','ensemble','bayes')}
    for n in times: arrays[n+'_mean']=np.empty((40,10000))
    arrays['ensemble_variance']=np.empty((40,10000))
    for k,delta in enumerate(y):
        for n,model in methods.items():
            begin=time.perf_counter()
            with torch.inference_mode():
                for offset in range(0,10000,a.batch_size):
                    stop=min(offset+a.batch_size,10000)
                    batch=torch.tensor(x[k,offset:stop],dtype=torch.float32)
                    out=model(batch)
                    if n=='ensemble':
                        mu,var=out
                        arrays['ensemble_variance'][k,offset:stop]=var.numpy().ravel()
                    else: mu=out
                    arrays[n+'_mean'][k,offset:stop]=mu.numpy().ravel()
            times[n]+=time.perf_counter()-begin
        begin=time.perf_counter()
        for offset in range(0,10000,a.batch_size):
            stop=min(offset+a.batch_size,10000)
            arrays['bayes_mean'][k,offset:stop]=bayes_mean(author,x[k,offset:stop],grid)
        times['bayes']+=time.perf_counter()-begin
        row=dict(delta=float(delta),samples=10000,methods={})
        for n in times:
            err=arrays[n+'_mean'][k]-delta
            row['methods'][n]=dict(rmse=float(np.sqrt(np.mean(err**2))),
                                  bias=float(err.mean()),variance=float(np.var(err)))
        records.append(row)
        print(json.dumps(row),flush=True)
        # Save complete points incrementally, so an interruption does not lose them.
        np.savez_compressed(a.output/f'point-{k:02d}.npz',delta=delta,
            **{n:v[k] for n,v in arrays.items() if n!='delta'})
        (a.output/'progress.json').write_text(json.dumps(dict(completed_points=k+1,records=records,times=times),indent=2))
    summary={}
    for n in times:
        errors=arrays[n+'_mean']-y[:,None]
        summary[n]=dict(mean_point_rmse=float(np.mean([r['methods'][n]['rmse'] for r in records])),
                        global_rmse=float(np.sqrt(np.mean(errors**2))),
                        inference_seconds=times[n])
    summary['ensemble_better_rmse_points']=sum(r['methods']['ensemble']['rmse']<r['methods']['single']['rmse'] for r in records)
    # Grid refinement on 4 deterministic samples at each of the 40 parameters.
    subset=x[:,[0,2500,5000,7500],:].reshape(-1,48)
    refined=bayes_mean(author,subset,np.linspace(0,5,1000))
    coarse=arrays['bayes_mean'][:,[0,2500,5000,7500]].ravel()
    comparisons.update(grid_refinement_samples=160,grid_refinement_mean_abs=float(abs(refined-coarse).mean()),
                       grid_refinement_max_abs=float(abs(refined-coarse).max()))
    np.savez_compressed(a.output/'predictions.npz',**arrays)
    metrics=dict(primary_metric='RMSE and bias of detuning/gamma, separately at each delta',
                 records=records,summary=summary,numerical_comparison=comparisons,
                 author_logged_mean_point_rmse=dict(ensemble=.17214337,single=.17479554),
                 paper_reproduced=False,completed_scope='Fig.3 noiseless 1D predictions and Bayesian/single baselines; no CRB reconstruction yet')
    (a.output/'metrics.json').write_text(json.dumps(metrics,indent=2))
    run=dict(status='passed',command=sys.argv,scope='Fig.3 noiseless 1D author-weight inference on all 400000 test trajectories, single network and Bayesian baselines; no retraining or CRB reconstruction',source_commit='b1affcb7c6033c2c6a18d5e772130c730afae471',
             source_url='https://github.com/amanuelanteneh/ensemble-param-est',
             paper_version='https://arxiv.org/html/2509.10756v3',
             test_archive='https://doi.org/10.5281/zenodo.8305509',
             model_archive='https://doi.org/10.5281/zenodo.17014659',
             data_shape=list(x.shape),source_hashes={n:sha(a.source/'ml'/n) for n in ['models.py','layers.py','bayes.py']},
             input_hashes={n:sha(getattr(a,n)) for n in ['data','labels','ensemble','single']},
             compatibility_omissions=omitted,bayes_compatibility='cumtrapz alias to cumulative_trapezoid; log-scaled vectorized trapezoidal integral',
             prior=[0,5],grid_points=500,omega=1,gamma=1,training_performed=False,
             batch_size=a.batch_size,threads=a.threads,torch=torch.__version__,numpy=np.__version__,platform=platform.platform(),
             wall_seconds=time.perf_counter()-started,
             peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024),
             paper_reproduced=False)
    (a.output/'run.json').write_text(json.dumps(run,indent=2))
    print(json.dumps(summary),flush=True)


if __name__=='__main__':
    main()
