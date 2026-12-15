"""Fig. 3 paired loss comparison: L1 amplitude + L2 phase vs third-party complex loss.

Paper: PRL 135, 060602 (2025) / arXiv:2412.14647v1, Fig. 3 AI hologram
generation.  The local reconstruction is fixed exactly as in
HOLOGRAM_AI_COMPARISON.md (network, initialization order, data order, seed,
30 epochs, batch 16, fixed first-102 / last-26 split).  This script reruns that
fixed condition twice on the archived dataset, changing only the training loss:

  * paper-described : amplitude L1 + phase L2 (hologram_ai.hologram_loss)
  * third-party     : loss = mean( w |A_pred exp(i phi_pred) - A_t exp(i phi_t)|^2 )
                      with w = 200 where A_t > 0.1, else 1.

The complex loss is an independent implementation of the formula reported in
ahouharuka/ai-hologram-rearrangement (AI/AI_10.py L34-55, commit
b8344d0678df520e3eb45677b5177522d35ed7a0).  Only the loss form is reused; that
repo's U-Net, 90/10 split, batch 32 and 50 epochs are deliberately NOT used so
the two losses stay paired under the identical local configuration.

Output (`--outdir`) is `metrics.json` and `comparison.csv`.  Per-sample phase
error std uses the phase-only-SLM projected evaluation
(hologram_ai.evaluate_prediction), compared column-by-column with the ~0.2 rad
Fig. 3 reference.  No hyper-parameter tuning and no model selection.

Run example (research/quantum-paper-lab):
  python directions/rearrangement/scripts/lin_complex.py \\
      --data directions/rearrangement/results/hologram-ai-corrected-20261102/metrics.dataset.npz \\
      --outdir replay/lin-single
"""
import argparse
import csv
import json
import math
import platform
import random
import statistics as st
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hologram_ai import HologramCNN, evaluate_prediction, hologram_loss

DEFAULT_SEED = 20261028
REFERENCE_PHASE_STD_RAD = 0.2
THRESHOLD = 0.1
WEIGHT_HIGH = 200.0
ARCHIVED_L1L2_FINAL_LOSS = 3.231928577610091


def compute_split(n):
    """Fixed first-80% / last-20% split; 128 samples -> 102/26 (archived run)."""
    return int(0.8 * n)


# ---------------------------------------------------------------- 第三方损失

def compute_loss_weights(target_amp, threshold=THRESHOLD, value=WEIGHT_HIGH):
    """w = value where A_t > threshold and 1 otherwise (strict >, per L34-55)."""
    return torch.where(target_amp > threshold,
                       torch.full_like(target_amp, value),
                       torch.ones_like(target_amp))


def complex_loss(pred, target, threshold=THRESHOLD, value=WEIGHT_HIGH):
    """mean( w |A_pred exp(i phi_pred) - A_t exp(i phi_t)|^2 ).

    Expanded in real/imag parts (same value as the complex modulus squared but
    avoids complex autograd): |z|^2 = (A_p cos phi_p - A_t cos phi_t)^2
                                       + (A_p sin phi_p - A_t sin phi_t)^2.
    The exp(i phi) form makes the phase naturally 2*pi-periodic.
    """
    a_pred = pred[:, 0]
    phi_pred = pred[:, 1]
    a_t = target[:, 0]
    phi_t = target[:, 1]
    w = compute_loss_weights(a_t, threshold, value)
    d_re = a_pred * torch.cos(phi_pred) - a_t * torch.cos(phi_t)
    d_im = a_pred * torch.sin(phi_pred) - a_t * torch.sin(phi_t)
    return (w * (d_re.square() + d_im.square())).mean()


# ---------------------------------------------------------------- 训练

def train_model(model, inputs, targets, loss_fn, epochs=30, batch=16, lr=1e-3,
                seed=DEFAULT_SEED, verbose=True):
    """Adam training with the same seed/order semantics as run_hologram_ai.train.

    `torch.manual_seed(seed)` followed by a separately seeded generator for
    randperm give the two arms the same initialization and batch order.
    """
    torch.manual_seed(seed)
    generator = torch.Generator().manual_seed(seed)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    losses = []
    n = len(inputs)
    for epoch in range(epochs):
        order = torch.randperm(n, generator=generator)
        model.train()
        for start in range(0, n, batch):
            idx = order[start:start + batch]
            optimizer.zero_grad()
            loss = loss_fn(model(inputs[idx]), targets[idx])
            loss.backward()
            optimizer.step()
        model.eval()
        with torch.no_grad():
            total = sum(float(loss_fn(model(inputs[i:i + batch]), targets[i:i + batch]))
                        * len(inputs[i:i + batch]) for i in range(0, n, batch))
            losses.append(total / n)
        if verbose and ((epoch + 1) % 5 == 0 or epoch == 0):
            print(json.dumps({'epoch': epoch + 1, 'loss': losses[-1]}), flush=True)
    return losses


# ---------------------------------------------------------------- 数据与评估

def sibling_samples_path(data_path):
    p = Path(data_path)
    if p.name.endswith('.dataset.npz'):
        return p.with_name(p.name.replace('.dataset.npz', '.samples.json'))
    return p.with_suffix('.samples.json')


def load_dataset(data_path):
    data_path = Path(data_path)
    if not data_path.exists():
        raise FileNotFoundError(f'--data file not found: {data_path}')
    with np.load(data_path, allow_pickle=False) as npz:
        inputs = npz['inputs'].astype(np.float32)
        targets = npz['targets'].astype(np.float32)
    if inputs.shape != targets.shape:
        raise ValueError(f'inputs/targets shape mismatch: {inputs.shape} vs {targets.shape}')
    if inputs.ndim != 4 or inputs.shape[1] != 2 or inputs.shape[2] != inputs.shape[3]:
        raise ValueError('expected (N, 2, H, W) arrays with square H == W')
    samples_path = sibling_samples_path(data_path)
    if not samples_path.exists():
        raise FileNotFoundError(f'sibling samples file not found: {samples_path}')
    samples = json.loads(samples_path.read_text())
    if len(samples) != len(inputs):
        raise ValueError(f'samples length {len(samples)} != dataset length {len(inputs)}')
    return inputs, targets, samples, samples_path


def evaluate_model(model, inputs, samples, split):
    """Projected phase-only-SLM per-sample physics metrics (Fig. 3 reference)."""
    model.eval()
    test_inputs = torch.from_numpy(inputs[split:])
    with torch.no_grad():
        pred = model(test_inputs).numpy()
    metrics = []
    for i in range(len(test_inputs)):
        sample = samples[split + i]
        params = [np.array(sample[k]) for k in ('weights', 'phases', 'ys', 'xs')]
        metrics.append(evaluate_prediction(pred[i, 0], pred[i, 1], *params))
    return metrics


def aggregate(metrics):
    if not metrics:
        raise ValueError('no per-sample metrics to aggregate')
    return {key: float(np.mean([m[key] for m in metrics])) for key in metrics[0]}


def threshold_diagnostics(targets, threshold=THRESHOLD, value=WEIGHT_HIGH):
    """Coverage of the A_t > 0.1 mask on the raw local teacher amplitudes."""
    a = targets[:, 0]
    return dict(threshold=threshold, weight_high=value,
                a_gt_threshold_fraction=float((a > threshold).astype(np.float32).mean()),
                a_min=float(a.min()), a_max=float(a.max()), a_mean=float(a.mean()))


# ---------------------------------------------------------------- 统计

def quantile(xs, p):
    x = sorted(xs)
    t = (len(x) - 1) * p
    i = int(t)
    return x[i] + (x[min(i + 1, len(x) - 1)] - x[i]) * (t - i)


def paired_bootstrap(deltas, seed=19100, repeats=10000):
    """Resample the fixed held-out rows (with replacement); percentiles only
    describe this 26-sample held-out set, not training seeds or the paper."""
    rows = list(map(float, deltas))
    n = len(rows)
    rng = random.Random(seed)
    draws = [st.mean(rows[rng.randrange(n)] for _ in range(n)) for _ in range(repeats)]
    return dict(mean_rad=st.mean(rows),
                ci95_rad=[quantile(draws, 0.025), quantile(draws, 0.975)],
                seed=seed, repeats=repeats)


def reference_summary(values, reference=REFERENCE_PHASE_STD_RAD):
    values = list(map(float, values))
    mean = st.mean(values)
    return dict(mean_rad=mean,
                minus_reference_rad=mean - reference,
                relative_error=(mean - reference) / reference,
                above_reference=sum(v > reference for v in values))


def _clean(value, path, nonfinite):
    """Recursively replace non-finite floats with None and record their paths.

    Keeps the JSON dump alive when a loss diverges (NaN), so a failed training
    attempt is still reported instead of crashing the whole run.
    """
    if isinstance(value, float):
        if not math.isfinite(value):
            nonfinite.append('/'.join(map(str, path)))
            return None
        return value
    if isinstance(value, dict):
        return {k: _clean(v, path + [k], nonfinite) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(v, path + [i], nonfinite) for i, v in enumerate(value)]
    return value


def _write_csv(path, split, phase_l1l2, phase_complex,
               reference=REFERENCE_PHASE_STD_RAD):
    with path.open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['sample_index',
                    'l1l2_phase_std_rad', 'l1l2_minus_0.2_rad', 'l1l2_relative_error',
                    'l1l2_above_0.2',
                    'complex_phase_std_rad', 'complex_minus_0.2_rad',
                    'complex_relative_error', 'complex_above_0.2',
                    'complex_minus_l1l2_rad'])
        for i, (a, b) in enumerate(zip(phase_l1l2, phase_complex), start=split):
            w.writerow([i, a, a - reference, (a - reference) / reference, a > reference,
                        b, b - reference, (b - reference) / reference, b > reference,
                        b - a])


# ---------------------------------------------------------------- 入口

SEEDS = (20261028, 20261029, 20261030, 20261031, 20261101)


def summarize_seeds(folder):
    fields = ('phase_error_std_rad', 'amplitude_relative_error', 'relative_intensity_cv')
    rows = []
    configs = []
    for seed in SEEDS:
        data = json.loads((folder / str(seed) / 'metrics.json').read_text())
        cfg = data['config'].copy()
        if cfg.pop('seed') != seed or (configs and cfg != configs[0]):
            raise ValueError('Expected paired results from identical training settings')
        configs.append(cfg)
        for field in fields:
            a, b = (data['test_metrics_' + k][field] for k in ('l1l2','complex'))
            rows.append((seed, field, a, b, b-a))
    with (folder/'comparison.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(('seed','metric','l1l2','complex','complex_minus_l1l2'))
        writer.writerows(rows)
    summary = {}
    for field in fields:
        subset = [r for r in rows if r[1] == field]
        summary[field] = dict(l1l2=st.mean(r[2] for r in subset),
                              complex=st.mean(r[3] for r in subset),
                              mean_delta=st.mean(r[4] for r in subset),
                              lower_complex_count=sum(r[4] < 0 for r in subset))
    result = dict(seeds=SEEDS, exploratory_seed=DEFAULT_SEED, config=configs[0],
                  reference_phase_std_rad=REFERENCE_PHASE_STD_RAD, metrics=summary,
                  paper_reproduced=False)
    (folder/'metrics.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--data', type=Path,
                        default=Path(__file__).resolve().parents[1]/'results/hologram-ai-corrected-20261102/metrics.dataset.npz',
                        help='path to metrics.dataset.npz (keys inputs/targets, both Nx2xHxW)')
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument('--output', type=Path, help='Run all five paired seeds and write metrics.json')
    dest.add_argument('--outdir', type=Path,
                        help='output directory for metrics.json and comparison.csv')
    parser.add_argument('--epochs', type=int, default=30)
    parser.add_argument('--batch', type=int, default=16)
    parser.add_argument('--lr', type=float, default=1e-3)
    parser.add_argument('--seed', type=int, default=DEFAULT_SEED)
    parser.add_argument('--threads', type=int, default=1)
    args = parser.parse_args(argv)

    if args.output:
        if args.output.name != 'metrics.json' or args.output.exists():
            parser.error('Choose a new metrics.json path')
        for seed in SEEDS:
            main(['--data', str(args.data), '--seed', str(seed), '--outdir',
                  str(args.output.parent / str(seed)), '--threads', str(args.threads),
                  '--epochs', str(args.epochs), '--batch', str(args.batch), '--lr', str(args.lr)])
        return summarize_seeds(args.output.parent)

    output_json = args.outdir / 'metrics.json'
    output_csv = args.outdir / 'comparison.csv'
    if output_json.exists():
        parser.error('Choose a new --outdir; previous results are retained')

    torch.set_num_threads(args.threads)
    inputs, targets, samples, samples_path = load_dataset(args.data)
    image = inputs.shape[2]
    n = len(inputs)
    split = compute_split(n)
    if n != 128:
        print(f'[note] dataset has {n} samples (reference aligned run used 128); '
              f'split = {split}/{n - split}', flush=True)
    train_inputs = torch.from_numpy(inputs[:split])
    train_targets = torch.from_numpy(targets[:split])


    # 1) paper-described L1 amplitude + L2 phase (same conditions as archived run).
    torch.manual_seed(args.seed)
    model_l1l2 = HologramCNN(image)
    losses_l1l2 = train_model(model_l1l2, train_inputs, train_targets, hologram_loss,
                              epochs=args.epochs, batch=args.batch, lr=args.lr,
                              seed=args.seed)
    metrics_l1l2 = evaluate_model(model_l1l2, inputs, samples, split)

    # 2) third-party complex loss with identical initialization and data order.
    torch.manual_seed(args.seed)
    model_complex = HologramCNN(image)
    losses_complex = train_model(model_complex, train_inputs, train_targets, complex_loss,
                                 epochs=args.epochs, batch=args.batch, lr=args.lr,
                                 seed=args.seed)
    metrics_complex = evaluate_model(model_complex, inputs, samples, split)

    phase_l1l2 = [m['phase_error_std_rad'] for m in metrics_l1l2]
    phase_complex = [m['phase_error_std_rad'] for m in metrics_complex]
    deltas = [c - l for c, l in zip(phase_complex, phase_l1l2)]

    result = dict(
        paper='https://doi.org/10.1103/2ym8-vs82',
        paper_version='PRL 135, 060602 (2025); arXiv:2412.14647v1 Fig.3',
        paper_reproduced=False,
        scope='Paired Fig.3 loss comparison on the fixed local reconstruction: '
              'same network/init/order/seed/30-epoch/batch16/102-26 split for both '
              'losses; only the loss term changes.',
        config=dict(image=image, dataset=n, epochs=args.epochs, batch=args.batch,
                    lr=args.lr, seed=args.seed, train_split=split, test_split=n - split,
                    cnn_width=(16, 32),
                    losses=dict(
                        l1l2='L1 amplitude + L2 phase (paper-described, hologram_ai)',
                        complex='mean(w |A_pred exp(i phi_pred) - A_t exp(i phi_t)|^2), '
                                'w=200 iff A_t>0.1 else 1 (independent third-party form)'),
                    selection='last epoch, fixed first-102/last-26 split, no test selection'),
        third_party_loss=dict(
            source='https://github.com/ahouharuka/ai-hologram-rearrangement/'
                   'blob/b8344d0678df520e3eb45677b5177522d35ed7a0/AI/AI_10.py#L34-L55',
            formula='mean(w |A_pred exp(i phi_pred) - A_t exp(i phi_t)|^2)',
            weight_rule='w=200 where A_t>0.1, else 1',
            reused='loss formula only; that repo\'s U-Net, 90/10 split, batch 32 '
                   'and 50 epochs are NOT reused'),
        reference_phase_std_rad=REFERENCE_PHASE_STD_RAD,
        test_metrics_l1l2=aggregate(metrics_l1l2),
        test_metrics_complex=aggregate(metrics_complex),
        per_sample_phase_std_rad=dict(l1l2=phase_l1l2, complex=phase_complex),
        summary_vs_reference=dict(
            l1l2=reference_summary(phase_l1l2),
            complex=reference_summary(phase_complex),
            complex_minus_l1l2=paired_bootstrap(deltas)),
        alignment=dict(
            l1l2_final_train_loss=losses_l1l2[-1],
            archived_l1l2_final_train_loss=ARCHIVED_L1L2_FINAL_LOSS,
            l1l2_delta=losses_l1l2[-1] - ARCHIVED_L1L2_FINAL_LOSS,
            note='soft check only; expects the archived 3.23193 when torch '
                 'version and data match the 2026-11-02 run'),
        threshold_diagnostics=threshold_diagnostics(targets),
        losses_l1l2=losses_l1l2,
        losses_complex=losses_complex,
        samples_file=samples_path.name,
        environment=dict(python=platform.python_version(), torch=torch.__version__,
                         numpy=np.__version__, threads=args.threads),
        limitations=[
            'Only the third-party loss form is reused; the ahouharuka repo\'s '
            'U-Net, 90/10 split, batch 32 and 50 epochs are deliberately NOT '
            'used so the paired comparison stays on the fixed local reconstruction.',
            'The A_t>0.1 mask is applied to the raw local teacher amplitude '
            '(orthonormal-FFT cropped WGS field). With that normalization A_t has '
            'a per-pixel mean square near 1, so the mask coverage differs from '
            'the third-party normalization; coverage is reported in '
            'threshold_diagnostics, and no tuning was applied.',
            'Fig.3 ~0.2 rad is an approximate reference, not a per-sample pass/fail '
            'line; per-sample column differences only describe this fixed '
            '26-sample held-out set.',
            'Local scale (64x64, 32 traps, 128 samples) and the missing author '
            'training recipe still prevent a full Fig.3 or whole-paper reproduction.',
            'The bootstrap interval resamples the fixed held-out rows only; it is '
            'not over training seeds or paper read-out uncertainty.',
        ])
    if args.seed != DEFAULT_SEED:
        result.pop('alignment')
    nonfinite = []
    result = _clean(result, [], nonfinite)
    if nonfinite:
        result['nonfinite_entries'] = nonfinite

    args.outdir.mkdir(parents=True, exist_ok=True)
    with output_json.open('x') as out:
        json.dump(result, out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write('\n')
    _write_csv(output_csv, split, phase_l1l2, phase_complex)

    print(json.dumps({k: v for k, v in result.items()
                      if k not in ('losses_l1l2', 'losses_complex',
                                   'per_sample_phase_std_rad')},
                     ensure_ascii=False), flush=True)
    return result


if __name__ == '__main__':
    main()