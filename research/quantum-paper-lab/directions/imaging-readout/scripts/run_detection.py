"""Reuse skimage deconvolution and SciPy fitting on a labelled synthetic image split.

Methods follow the families in arXiv:2409.16856; image generation and settings here
are integration fixtures, not the authors' camera simulation or reported benchmark.
"""
import argparse
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from detection_protocol import fixtures, choose_threshold, classification_errors
from scipy.optimize import lsq_linear
from skimage.restoration import richardson_lucy, unsupervised_wiener, wiener


def score(method, images, templates, masks, positions, psf):
    """将 (frames,40,40) 图像变为 (frames,16) 的未阈值化分数。

    五种方法复用 SciPy/skimage；ROI 半径 5 像素，RL 20 次，Wiener balance=10。
    非负 PSF 拟合包含常量背景；这里不是论文完整非线性拟合。"""
    result = []
    design = np.column_stack([templates.reshape(16, -1).T, np.ones(1600)])
    for index, image in enumerate(images):
        if method == "roi":
            values = np.einsum("nyx,yx->n", masks, image)
        elif method == "psf_nonnegative_fit":
            fit = lsq_linear(design, image.ravel(), bounds=(0, np.inf), method="bvls")
            if not fit.success:
                raise RuntimeError(f"PSF fit failed: {fit.message}")
            values = fit.x[:-1]
        else:
            if method == "wiener":
                restored = wiener(image, psf, balance=10, clip=False)
            elif method == "unsupervised_wiener":
                restored, _ = unsupervised_wiener(image, psf, clip=False, rng=1000+index)
            elif method == "richardson_lucy":
                restored = richardson_lucy(image, psf, num_iter=20, clip=False)
            else:
                raise ValueError(method)
            values = np.array([restored[y,x] for y,x in positions])
        result.append(values)
    result = np.array(result)
    assert np.isfinite(result).all()
    return result


def main():
    """用独立校准帧选阈值，再统计五种方法的留出 FP/FN、错误率和每帧秒数。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    train, train_labels, templates, masks, positions, psf = fixtures(110, 16)
    test, labels, *_ = fixtures(220, 32)
    records = []
    for method in ("roi", "wiener", "unsupervised_wiener", "richardson_lucy", "psf_nonnegative_fit"):
        calibration = score(method, train, templates, masks, positions, psf)
        threshold = choose_threshold(calibration, train_labels)
        started = time.perf_counter()
        predicted = score(method, test, templates, masks, positions, psf) > threshold
        elapsed = time.perf_counter()-started
        errors = classification_errors(predicted, labels)
        records.append(dict(method=method, calibration_threshold=threshold, **errors, seconds_per_frame=elapsed/len(test)))
    # A known noiseless image checks site ordering and the fitting adapter independently of noisy scoring.
    truth = np.arange(1,17)*7.
    fitted = score("psf_nonnegative_fit", [2+np.einsum("n,nyx->yx", truth, templates)], templates, masks, positions, psf)
    np.testing.assert_allclose(fitted[0], truth, atol=1e-7)
    with args.output.open("x") as stream:
        json.dump(dict(scope="synthetic integration, not the paper's EMCCD data", frames_calibration=16,
            frames_test=32, seeds=[110,220], roi_radius_pixels=5, wiener_balance=10,
            richardson_lucy_iterations=20, psf_sigma_pixels=1.4, photons_per_atom=100,
            background=1.5, read_noise_sigma=.7, fit="fixed PSF nonnegative linear fit, not full nonlinear Gauss-Newton",
            input_sha256=hashlib.sha256(train.tobytes()+train_labels.tobytes()+test.tobytes()+labels.tobytes()).hexdigest(),
            records=records), stream, indent=2)
    print("Five detection methods evaluated on 512 held-out sites; threshold calibration uses separate images.")


if __name__ == "__main__":
    main()
