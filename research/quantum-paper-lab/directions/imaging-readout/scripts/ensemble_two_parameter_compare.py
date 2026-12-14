"""Compare the two original Fig. 10 panels to the 40 x 40 simulation grid."""
import argparse
import json
import platform
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
import scipy
import torch

from ensemble_author_inference import sha
from ensemble_two_parameter import RESULT, SOURCE, LABELS, KERNEL, save_json
from ensemble_rabi_shift import COMMIT

BAYES = RESULT.parent/'ensemble-bayes-2d-cache-20261102'
PAPER = RESULT/'paper-figure10.png'


def paper_grid():
    assert sha(PAPER) == '2304e3ddef994b467c2a2925ee689aa126f50ae31f330d837d9d53576e0b79df'
    rgb = np.asarray(Image.open(PAPER).convert('RGB'))
    assert rgb.shape == (1200,3000,3)
    viridis = np.rint(matplotlib.colormaps['viridis'](np.arange(256))[:,:3]*255)
    def index(colors):
        return ((colors[...,None,:]-viridis)**2).sum(-1).argmin(-1)
    # Paper tick centers (bottom to top) and the printed two-decimal labels.
    tick_y = np.array([941,835,729,623,516,410,304,198])
    tick_values = [.11,.17,.23,.29,.34,.40,.46,.52]
    scale, offset = np.polyfit(tick_y,tick_values,1)
    # 29 equally spaced levels in the network colorbar. Snap the calibrated
    # contour spacing to the nearest .001 and its lower edge to that spacing.
    bar = rgb[157:952,2660]
    boundaries = np.nonzero((bar[1:]!=bar[:-1]).any(1))[0]+158
    step = float(np.round(-scale*np.mean(np.diff(boundaries)),3))
    bottom = float(np.round((954*scale+offset)/step)*step)
    assert step == .015 and abs(bottom-.105)<1e-8
    colorbar = np.unique(index(rgb[np.arange(165,950,4),2660]))
    # The printed colorbar ends below the Bayes maximum. Its lower 29 colors
    # occur in the same order in both panels; the right panel adds six more.
    right = rgb[159:950:6,1455:2450:6]
    palette = np.sort(np.unique(index(np.unique(right.reshape(-1,3),axis=0))))
    assert len(colorbar)==29 and len(palette)==35 and np.array_equal(palette[:29],colorbar)
    y = np.clip(np.rint(np.linspace(954,154,40)).astype(int),157,951)
    def panel(left):
        x = np.clip(np.rint(np.linspace(left,left+1001,40)).astype(int),left+3,left+998)
        indices = index(rgb[y[:,None],x])
        assert np.isin(indices,palette).all()
        return bottom+(np.searchsorted(palette,indices)+.5)*step
    return panel(267), panel(1452), step


def triplet(reference, result):
    diff = result-reference
    return dict(reference=float(reference.mean()), result=float(result.mean()), difference=float(diff.mean()),
                mean_absolute_difference=float(abs(diff).mean()),max_absolute_difference=float(abs(diff).max()))


def plot(labels, fields):
    delta, omega = (np.unique(labels[:,i]) for i in range(2))
    fig, axes = plt.subplots(2,3,figsize=(11.4,6.9),layout='constrained',sharex=True,sharey=True)
    names = ['Paper ensemble (digitized)','Retrained ensemble','Retrained minus paper',
             'Paper Bayes (digitized)','Bayes cache, paper metric','Ensemble minus Bayes\nper-component RMSE']
    for k,(ax,values,name) in enumerate(zip(axes.flat,fields,names)):
        if k in (2,5):
            limit = np.ceil(abs(values).max()*100)/100
            levels = np.linspace(-limit,limit,25)
            cmap = 'RdBu_r'
        else:
            levels = np.arange(.09,.661,.015)
            cmap = 'viridis'
        m = ax.contourf(delta,omega,values.T,levels=levels,cmap=cmap,extend='both')
        fig.colorbar(m,ax=ax,shrink=.88,format='%.2f')
        ax.set_title(name, fontsize=11.5)
        if k>=3:
            ax.set_xlabel(r'$\Delta/\gamma$')
        if k%3==0:
            ax.set_ylabel(r'$\Omega/\gamma$')
    fig.suptitle('Fig. 10   |   Joint estimation from 48 photon waiting times\n'
                 r'RMSE in units of $\gamma$; axes follow the test labels', fontsize=14)
    fig.savefig(RESULT/'comparison.png',dpi=175)
    plt.close(fig)


def main(*, replay=False):
    if replay:
        run = json.loads((RESULT/'run.json').read_text())
        for file, key in ((RESULT/'test-grid.npz', 'test_sha256'), (PAPER, 'paper_png_sha256'),
                          (BAYES/'curves.npz', 'bayes_curves_sha256')):
            if sha(file) != run[key]:
                raise ValueError(f'Archived input differs: {file}')
    paper_nn,paper_bayes,step=paper_grid()
    with np.load(RESULT/'test-grid.npz') as t, np.load(BAYES/'curves.npz') as b:
        labels = t['labels']
        assert np.array_equal(labels,b['labels'])
        network = t['rmse'].reshape(40,40)
        se = t['rmse_se']
        vector = b['vector_rmse'].reshape(40,40)
        component = b['notebook_nn_rmse'].reshape(40,40)
        reference_error = float(t['reference_error'].max())
        inverse_error = float(t['inverse_error'].max())
        direct_error = float(t['expm_error'].max())
    smooth = lambda f:gaussian_filter(f,sigma=2,mode='reflect')
    nn,by,common=smooth(network),smooth(vector),smooth(component)
    fair = nn-common
    reading = paper_bayes-by
    # Derive a sensitivity band for raster readings from the known Bayes field.
    # This is an empirical resolution estimate, not a statistical confidence bound.
    tol = float(np.ceil(abs(reading).max()*1000)/1000)
    local_minus_paper = nn-paper_nn
    boundary = np.zeros((40,40),dtype=bool)
    boundary[[0,-1],:] = True
    boundary[:,[0,-1]]=True
    worst = np.unravel_index(np.argmax(abs(local_minus_paper)), nn.shape)
    metrics=dict(
        grid_pairs=1600, per_pair=10000, paper_contour_step=step, paper_reading_sensitivity=tol,
        paper_ensemble_vs_retraining=triplet(paper_nn,nn),
        paper_bayes_vs_cache=triplet(paper_bayes,by),
        per_component_cache_vs_retraining=triplet(common,nn),
        per_component_cache_vs_paper_network=triplet(common,paper_nn),
        largest_network_difference=dict(delta_omega=labels.reshape(40,40,2)[worst].tolist(),
            paper=float(paper_nn[worst]), retrained=float(nn[worst]), difference=float(local_minus_paper[worst])),
        raw_grid_rmse_means=dict(network=float(network.mean()),bayes_component=float(component.mean()),
                                 bayes_vector=float(vector.mean())),
        network_point_mc_se_median=float(np.median(se)),network_point_mc_se_max=float(se.max()),
        retrain_minus_paper_points_beyond_reading_band=int((abs(local_minus_paper)>tol).sum()),
        bayes_digitization_mae_if_transposed=float(abs(paper_bayes-by.T).mean()),
        smoothed_points_network_lower=int((fair<0).sum()),
        raw_points_network_lower=int((network<component).sum()),
        boundary_points=int(boundary.sum()),boundary_retrained_minus_bayes=triplet(common[boundary],nn[boundary]),
        boundary_network_lower_smoothed=int((fair[boundary]<0).sum()),
        smoothed_paper_network_lower_beyond_reading_band=int((paper_nn<common-tol).sum()),
        smoothed_paper_bayes_lower_beyond_reading_band=int((paper_nn>common+tol).sum()),
        smoothed_paper_unresolved=int((abs(paper_nn-common)<=tol).sum()),
        max_author_forward_error=reference_error,max_inverse_probability_error=inverse_error,
        max_matrix_exponential_probability_difference=direct_error)
    save_json(RESULT/'metrics.json',metrics)
    np.savez_compressed(RESULT/'paper-comparison.npz',labels=labels,
                        paper_network=paper_nn.ravel(),paper_bayes=paper_bayes.ravel(),local_network=nn.ravel(),
                        cached_bayes=by.ravel(), common_bayes=common.ravel(),local_minus_paper=local_minus_paper.ravel())
    plot(labels,[paper_nn,nn,local_minus_paper,paper_bayes,by,fair])
    if replay:
        return  # Keep the original training provenance and weight hashes.
    members=[json.loads((RESULT/f'member-{i:02}.json').read_text()) for i in range(10)]
    assert sum(m['updates'] for m in members) == 160000
    script_dir = Path(__file__).resolve().parent.relative_to(Path.cwd())
    save_json(RESULT/'run.json',dict(status='passed',paper_reproduced=False,training_performed=True,
        scope='Fig. 10, full-budget independent simulation and archived Bayesian baseline',
        paper_version='https://arxiv.org/html/2509.10756v3#S3.F10',
        paper_png='https://arxiv.org/html/2509.10756v3/img/2D_rmse.png',paper_png_sha256=sha(PAPER),
        source_commit=COMMIT,author_repository='https://github.com/amanuelanteneh/ensemble-param-est',
        source_hashes={f:sha(SOURCE/f) for f in ['ml/models.py','ml/layers.py','ml/train.py','ml/loss.py',
                                                  'train_2d_ensemble.ipynb']},
        labels_sha256=sha(LABELS),bayes_curves_sha256=sha(BAYES/'curves.npz'),
        test_labels_and_bayes_cache_archive='https://doi.org/10.5281/zenodo.8305509',
        published_model_archive_searched='https://doi.org/10.5281/zenodo.17014659',
        samples='independent TLS no-click inversion, original input ranges and train/test window conventions',
        comparison_samples='network and cache share true parameters, with independent photon records',
        heatmap_axes='Label order is delta-major, omega-minor. Notebook cell 18 maps rows to its printed omega axis. Our figure transposes both decoded panels and simulation fields to show physical coordinates.',
        heatmap_smoothing='Gaussian sigma=2 grid steps, reflect padding, applied to grid-point RMSE before plotting. Digitized paper panels are already smoothed.',
        heatmap_metrics='network: sqrt((MSE_delta+MSE_omega)/2+1e-8); original Bayes: sqrt(MSE_delta+MSE_omega); common denominator uses network definition',
        gamma=1,train_delta=[0,3],train_omega=[.25,5],test_delta=[0,2.1],test_omega=[.25,2.1],
        seed_trajectories='numpy.default_rng([20261210,10,split]) train/val; [20261210,11,grid_index] test',
        train=160000,validation=400,test=16000000,waits=48,ensemble_seed=42,members=10,epochs_each=100,
        batch_size=1000,updates_per_member=16000,loss='GaussianNLLLoss',optimizer='Adam',
        lr=.001,adam_betas=[.9,.999],bins=300,hidden=[128,64,32,16],initial_sigma=.1,
        selection='final epoch 100, validation at epoch 99, no early stopping or parameter search',
        precision='CPU float32, author training notebook uses CUDA AMP',
        sources_missing='original 2D checkpoint and the exact original training/test samples for network replay',
        runtime=dict(platform=platform.platform(),torch=torch.__version__,numpy=np.__version__,scipy=scipy.__version__),
        kernel_sha256=sha(KERNEL), test_sha256=sha(RESULT/'test-grid.npz'),
        model_sha256=[m['weights_sha256'] for m in members],
        commands=[f'python {script_dir}/ensemble_two_parameter.py {stage}' for stage in ['prepare','train','test']],
        working_directory='project root', author_checkout_path=str(SOURCE), test_labels_path=str(LABELS),
        command=[sys.executable, *sys.argv],reference_probes_per_condition=12,
        notebook_conflict='v3 and notebook code use 160000 training rows; saved interactive cell output shows 64000'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay', action='store_true', help='Use archived grids without training sources')
    main(replay=parser.parse_args().replay)
