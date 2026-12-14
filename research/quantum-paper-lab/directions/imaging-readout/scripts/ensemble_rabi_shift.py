"""Anteneh et al., arXiv:2509.10756v3, Fig. 7a. Run from the project root.

Generate 10,000 fresh quantum trajectories at each of 5 x 40 settings.
The published test weights are frozen. No training, tuning or seed selection.
"""
import argparse
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import scipy
from scipy.linalg import expm
from scipy.sparse import csr_matrix
import torch

from ensemble_author_inference import load_neural_classes, sha


OMEGAS = (0.25, 0.5, 1., 1.5, 1.75)
COMMIT = 'b1affcb7c6033c2c6a18d5e772130c730afae471'
MODEL_SHA = '7ae1c7e35cbc0d5605ae9d388f9fe9946b7167cec6659527ec27e3e42b4d8a14'


def survival(t, omega, delta):
    """Squared no-click norm starting in the ground state, gamma=1."""
    z = (delta - 0.5j) / 2
    k = np.sqrt(z*z + omega*omega)
    if abs(k) < 1e-12:
        decay = np.exp(-1j*z*t)
        ground = decay*(1 + 1j*z*t)
        excited = decay*(-1j*omega*t)
    else:
        slow = np.exp(-1j*(z-k)*t)
        fast = np.exp(-1j*(z+k)*t)
        diff = (slow-fast)/(2*k)
        ground = (slow+fast)/2 + z*diff
        excited = -omega*diff
    return abs(ground)**2 + abs(excited)**2


def simulate(omega, delta, rng):
    mean_wait = 2 + (4*delta**2+1)/(4*omega**2)
    window = 60 * mean_wait
    times = np.r_[np.arange(0, 80, .001), np.arange(80, max(81, 2*window), .025)]
    hazard = -np.log(np.maximum(survival(times, omega, delta), np.finfo(float).tiny))
    # Oscillatory waiting densities have isolated zeros. Only roundoff may reverse S.
    assert np.min(np.diff(hazard)) >= -1e-12
    hazard = np.maximum.accumulate(hazard)
    gaps = np.empty((10000, 48), dtype=np.float32)
    rows = np.arange(len(gaps))
    have = np.zeros(len(rows), dtype=int)
    restarts = 0
    while len(rows):
        h = rng.exponential(size=(len(rows), 48))
        assert h.max() < hazard[-1]
        fresh = np.interp(h, hazard, times)
        # Like the author's mcsolve segments, discard the final censored gap.
        keep = np.minimum((fresh.cumsum(axis=1) <= window).sum(axis=1), 48-have)
        rr, cc = np.where(np.arange(48) < keep[:, None])
        gaps[rows[rr], have[rr]+cc] = fresh[rr, cc]
        have += keep
        pending = have < 48
        rows, have = rows[pending], have[pending]
        restarts += len(rows)
    probes = np.geomspace(1e-9, 23., 600)
    inverse_error = np.max(abs(survival(np.interp(probes, hazard, times), omega, delta)-np.exp(-probes)))
    probe_times = [0., .2, 1., 5., 23., mean_wait]
    effective_h = np.array([[0., omega], [omega, delta-.5j]])
    exact = [np.linalg.norm(expm(-1j*effective_h*t)[:, 0])**2 for t in probe_times]
    operator_error = np.max(abs(survival(np.array(probe_times), omega, delta)-exact))
    assert inverse_error < 1.e-6 and operator_error < 1.e-11
    return gaps, restarts, float(inverse_error), float(operator_error)


class EnsembleEvaluation:
    """Tabulate each member's Gaussian histogram followed by its first linear map.

    The raw Gaussian features are summed over photon intervals and normalized.
    Linearity allows the first matrix product to be applied before that sum.
    The denominator is tabulated separately. All later layers are the author's.
    Compare with the untouched torch model on trajectories from every condition.
    """
    step = .01

    def __init__(self, model):
        self.model = model
        hist = [m.hidden_layers[0] for m in model.models]
        assert all(h.normalize for h in hist)
        last = max(float(h.bin_centers.max()+16*h.log_sigma.exp()) for h in hist)
        self.grid = np.arange(np.ceil(last/self.step)+4) * self.step
        blocks = []
        for m, h in zip(model.models, hist):
            center = h.bin_centers.numpy().astype(float)
            sigma = h.log_sigma.exp().item()
            raw = np.exp(-.5*((self.grid[:, None]-center)/sigma)**2)
            linear = m.hidden_layers[1]
            blocks.append(np.column_stack((raw @ linear.weight.numpy().T, raw.sum(axis=1))))
        self.table = np.ascontiguousarray(np.concatenate(blocks, axis=1), dtype=np.float32)

    def __call__(self, gaps):
        # Cubic Lagrange interpolation. The first two grid cells use a one-sided stencil.
        u = np.minimum(gaps.astype(float)/self.step, len(self.grid)-2.)
        left = np.clip(np.floor(u).astype(int)-1, 0, len(self.grid)-4)
        t = u-left
        coeff = np.stack((-(t-1)*(t-2)*(t-3), 3*t*(t-2)*(t-3),
                          -3*t*(t-1)*(t-3), t*(t-1)*(t-2)), axis=-1)/6
        cols = (left[:, :, None]+np.arange(4)).astype(np.int32)
        stride = gaps.shape[1]*4
        sparse = csr_matrix((coeff.astype(np.float32).ravel(), cols.ravel(),
                             np.arange(len(gaps)+1, dtype=np.int32)*stride),
                            shape=(len(gaps), len(self.grid)))
        sums = torch.from_numpy(sparse @ self.table)
        outputs = []
        for m, block in zip(self.model.models, sums.chunk(len(self.model.models), dim=1)):
            x = block[:, :-1] / (block[:, -1:]+1e-8) + m.hidden_layers[1].bias
            for layer in m.hidden_layers[2:]:
                x = layer(x)
            outputs.append(m.output_layer(x))
        means, logits = torch.stack(outputs).unbind(-1)
        variances = torch.nn.functional.softplus(logits)+1e-6
        return (variances.mean(0) + means.var(0, unbiased=False)).numpy()


@torch.inference_mode()
def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--weights', type=Path, required=True)
    p.add_argument('--clean-result', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    start = time.monotonic()
    torch.set_num_threads(2)
    hashes = {f: sha(args.source/'ml'/f) for f in ['models.py', 'layers.py']}
    clean_run = json.loads((args.clean_result/'run.json').read_text())
    assert sha(args.weights) == clean_run['input_hashes']['ensemble'] == MODEL_SHA
    assert all(hashes[f] == clean_run['source_hashes'][f] for f in hashes)
    load_neural_classes(args.source.resolve())
    model = torch.load(args.weights, weights_only=False, map_location='cpu').eval()
    assert len(model.models) == 10
    fast = EnsembleEvaluation(model)
    pred = args.clean_result/'predictions.npz'
    with np.load(pred) as z:
        deltas = z['delta'].ravel()
        archive_var = z['ensemble_variance'].astype(float)
        assert archive_var.shape == (40, 10000) and np.allclose(deltas, np.linspace(0, 2.1, 40))
    args.output.mkdir(exist_ok=True, parents=True)
    rows = []
    for i, omega in enumerate(OMEGAS):
        for j, delta in enumerate(deltas):
            rng = np.random.default_rng([20261210, i, j])
            gaps, restarts, err_s, err_h = simulate(omega, delta, rng)
            variance = fast(gaps).astype(float)
            # Fixed evenly spaced cases across the 10,000 trajectory IDs.
            probes = np.linspace(0, len(gaps)-1, 48, dtype=int)
            expected = model(torch.from_numpy(gaps[probes]))[1].ravel().numpy()
            error = float(np.max(abs(variance[probes]-expected)))
            assert np.all(np.isfinite(variance)) and min(variance)>0 and error < 1.e-5, error
            rows.append(dict(omega=omega, delta=float(delta), mean=float(variance.mean()),
                             se=float(variance.std(ddof=1)/np.sqrt(len(gaps))),
                             window_restarts=int(restarts), max_forward_error=error,
                             max_inverse_probability_error=err_s, max_expm_error=err_h))
        print(f'Ω={omega:g}, 40 x 10000 finished in {time.monotonic()-start:.1f} s', flush=True)
    metrics = dict(metric='Mean total ensemble predictive variance per detuning, gamma=1',
                   records=rows, archived_omega1_mean=archive_var.mean(axis=1).tolist(),
                   archived_omega1_se=(archive_var.std(axis=1, ddof=1)/100).tolist())
    (args.output/'simulation.json').write_text(json.dumps(metrics, indent=2)+'\n')
    run = dict(status='passed', command=sys.argv,
               scope='Fig. 7a, independent quantum trajectories with frozen author ensemble at 5 x 40 settings',
               paper_version='https://arxiv.org/html/2509.10756v3#S3.F7',
               source_commit=COMMIT, author_model_sha256=MODEL_SHA, source_hashes=hashes,
               checkpoint_archive='https://doi.org/10.5281/zenodo.17014659',
               clean_data_archive='https://doi.org/10.5281/zenodo.8305509', clean_prediction_sha256=sha(pred),
               clean_test_data_sha256=clean_run['input_hashes']['data'],
               torch=torch.__version__, scipy=scipy.__version__, numpy=np.__version__, platform=platform.platform(),
               seed='numpy.default_rng([20261210, omega_index, delta_index])', shape=[5,40,10000,48],
               gamma=1, observation_window_in_mean_waits=60, interpolation_step=fast.step,
               model_reference_probes_per_setting=48, paper_reproduced=False, training_performed=False,
               wall_seconds=time.monotonic()-start)
    (args.output/'run.json').write_text(json.dumps(run, indent=2)+'\n')


if __name__ == '__main__':
    main()
