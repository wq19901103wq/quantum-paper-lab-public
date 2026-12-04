"""原子检测算法对比的一次运行（arXiv:2409.16856 的本地版）。

对每个曝光时间生成校准集（选阈值）与留出测试集（FP/FN、方差与运行
时间），算法为 ROI、Wiener(balance=10)、RL(4 次迭代) 与分块加权
Gauss-Newton；此历史入口未使用 State-Reconstruction 库与作者 qCMOS 模拟器，
保留历史经验曲线（未对齐论文式 (10)，不能视为 Cramér-Rao 界）。阈值复用 detection_protocol 的
校准协议，错误统计复用其 classification_errors。
"""
import argparse
import json
import statistics as stats
import time
from pathlib import Path

import numpy as np

from atom_detection import (PHOTOELECTRON_RATE, cr_bound_fn,
                            deconvolution_scores, gauss_newton_scores,
                            gaussian_psf, roi_scores, simulate_images)
from detection_protocol import choose_threshold, classification_errors

EXPOSURES_MS = (5, 10, 20, 40, 80)


def evaluate(scores_calib, labels_calib, scores_test, labels_test):
    """校准阈值后在测试集上返回 FP/FN 与两类分数的均值/方差。"""
    threshold = choose_threshold(scores_calib, labels_calib)
    predicted = (scores_test > threshold).astype(int)
    errors = classification_errors(predicted, labels_test)
    empty = scores_test[labels_test == 0]
    occupied = scores_test[labels_test == 1]
    return dict(threshold=threshold,
                fp=errors['false_positive'], fn=errors['false_negative'],
                empty_sites=errors['empty_sites'], occupied_sites=errors['occupied_sites'],
                error_rate=errors['error_rate'],
                empty_mean=float(empty.mean()), empty_var=float(empty.var()),
                occupied_mean=float(occupied.mean()),
                occupied_var=float(occupied.var()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exposures', type=float, nargs='+',
                        default=list(EXPOSURES_MS))
    parser.add_argument('--calib-frames', type=int, default=8)
    parser.add_argument('--test-frames', type=int, default=12)
    parser.add_argument('--seed', type=int, default=20261028)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a new output file; previous results are retained')
    started_all = time.perf_counter()
    rng = np.random.default_rng(args.seed)
    psf = gaussian_psf()
    n_sites = GRID_SQUARED = 40 * 40
    records = []
    for exposure in args.exposures:
        k_pe = PHOTOELECTRON_RATE * exposure / 1e3
        labels_calib = (rng.random((args.calib_frames, n_sites)) < 0.5)
        labels_test = (rng.random((args.test_frames, n_sites)) < 0.5)
        calib = simulate_images(labels_calib, exposure, rng, psf)
        test = simulate_images(labels_test, exposure, rng, psf)
        algorithms = {}
        started = time.perf_counter()
        algorithms['roi'] = roi_scores(test)
        roi_time = (time.perf_counter() - started) / len(test)
        started = time.perf_counter()
        algorithms['wiener'] = deconvolution_scores(
            test, psf, method='wiener', balance=10)
        wiener_time = (time.perf_counter() - started) / len(test)
        started = time.perf_counter()
        algorithms['rl4'] = deconvolution_scores(
            test, psf, method='rl', iterations=4)
        rl_time = (time.perf_counter() - started) / len(test)
        # GN 的校准分数用于阈值选择。
        gn_calib = np.zeros((args.calib_frames, n_sites))
        started = time.perf_counter()
        for f in range(args.calib_frames):
            gn_calib[f] = gauss_newton_scores(calib[f], psf)
        for f in range(args.test_frames):
            algorithms.setdefault('gn', np.zeros((args.test_frames, n_sites)))[f] = \
                gauss_newton_scores(test[f], psf)
        gn_time = (time.perf_counter() - started) \
            / (args.calib_frames + args.test_frames)
        runtimes = dict(roi=roi_time, wiener=wiener_time, rl4=rl_time, gn=gn_time)
        # 其余算法的校准分数。
        calib_scores = dict(
            roi=roi_scores(calib),
            wiener=deconvolution_scores(calib, psf, method='wiener', balance=10),
            rl4=deconvolution_scores(calib, psf, method='rl', iterations=4),
            gn=gn_calib)
        for name, scores in algorithms.items():
            row = dict(exposure_ms=exposure, photoelectrons=k_pe,
                       algorithm=name, runtime_seconds=runtimes[name])
            row.update(evaluate(calib_scores[name], labels_calib.astype(float),
                                scores, labels_test.astype(float)))
            records.append(row)
            print(json.dumps(row), flush=True)
        print(json.dumps(dict(exposure_ms=exposure,
                              cr_sn_fn=float(cr_bound_fn([k_pe])[0]))), flush=True)
    result = dict(
        paper='https://arxiv.org/abs/2409.16856',
        paper_version='arXiv:2409.16856v1 (2024-09-25), §IV detection methods, §V comparison',
        paper_reproduced=False,
        scope='Historical Gaussian simulation comparison of ROI/Wiener/RL/local tiled fit; '
              'no optical crosstalk and no verified paper CR bound',
        config=dict(exposures_ms=args.exposures, calib_frames=args.calib_frames,
                    test_frames=args.test_frames, fill=0.5,
                    photoelectron_rate=PHOTOELECTRON_RATE, psf='gaussian sigma 2.5px',
                    offset=100., read_sigma=5., gain=1.0,
                    wiener_balance=10, rl_iterations=4, gn_tile=8,
                    gn_inner_iters=8, gn_weight_every=3),
        cr_bound_sn={str(k): dict(fn=float(cr_bound_fn([k])[0]))
                     for k in (PHOTOELECTRON_RATE * e / 1e3 for e in args.exposures)},
        records=records,
        limitations=['17px Gaussian PSF support is smaller than 20px site spacing: no optical crosstalk. The paper uses a validated '
                     'simulator PSF and a qCMOS model with its own readout chain.',
                     'Readout constants (offset/read sigma/gain) and image counts '
                     'are local defaults; neither paper rates nor ranking follow from this model.',
                     'State-Reconstruction (Wei library) not integrated; CR bound '
                     'reference is a historical curve with formula differences, not a verified bound.',
                     'Wiener/RL sampled at site pixels; the paper integrates '
                     'reconstructed photoelectron counts.'])
    result['elapsed_seconds'] = time.perf_counter() - started_all
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as out:
        json.dump(result, out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write('\n')


if __name__ == '__main__':
    main()
