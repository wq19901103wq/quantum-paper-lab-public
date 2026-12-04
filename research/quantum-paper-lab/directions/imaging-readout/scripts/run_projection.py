"""Reuse CAPS Python projector construction and C++ inference on the detection split.

Known PSF/site geometry are supplied. Automatic calibration and the low-spacing
Wei state_reconstruction path are not exercised by this separated-site fixture.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
from detection_protocol import fixtures, choose_threshold, classification_errors

ROOT = Path(__file__).resolve().parents[1]


def main():
    """核对 CAPS 构建哈希，调用作者投影生成器和 C++ 重建，用共同留出集评分。

    提供已知 PSF、几何与背景；不覆盖自动校准及低间距 Wei 投影分支。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upstream', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    build = ROOT / '.build/projection'
    manifest = json.loads((build / 'manifest.json').read_text())
    from build_projection import COMMIT
    if manifest['commit'] != COMMIT:
        raise ValueError('Projection build has wrong revision')
    extension = next(build.glob('neutral_atom_image_analysis_cpp*.so'))
    if hashlib.sha256(extension.read_bytes()).hexdigest() != manifest['extension_sha256']:
        raise ValueError('Projection binary changed since build')
    sys.path.insert(0, str(build))
    sys.path.insert(0, str(args.upstream))
    from neutral_atom_image_analysis.api import ImageAnalysisProjection
    import neutral_atom_image_analysis_cpp as core
    train, train_labels, templates, masks, positions, psf = fixtures(110, 16)
    test, labels, *_ = fixtures(220, 32)
    model = ImageAnalysisProjection(psf_supersample=1)
    model.psf = psf
    model.atom_locations = positions
    model.solver = core.ImageAnalysisProjection(psf, positions)
    # The upstream public known-PSF calibration has isinstance(psf, np.array).
    # Use its pinned projector generator directly and the common held-out protocol.
    model._generate_and_set_projectors_no_dependencies((7, 7))
    def score(images):
        """对每帧减去已知背景 1.5 后调用 C++ solver，返回按同一位点顺序的分数。"""
        return np.asarray([model.solver.reconstruct(np.ascontiguousarray(im-1.5)) for im in images])
    calibration = score(train)
    threshold = choose_threshold(calibration, train_labels)
    started = time.perf_counter()
    values = score(test)
    elapsed = time.perf_counter()-started
    assert np.isfinite(values).all() and values.shape == labels.shape
    predicted = values > threshold
    # Independent isolated sites check ordering and discrimination, not just shape.
    isolated = 1.5 + 100*templates
    single = score(isolated)
    assert np.array_equal(np.argmax(single, axis=1), np.arange(len(positions)))
    assert np.max(np.abs(score(np.full((1,40,40), 1.5)))) < 1e-10
    with args.output.open('x') as stream:
        json.dump(dict(scope='CAPS separated-site projection; synthetic fixture, not paper reproduction',
            calibration_frames=16, test_frames=32, test_sites=int(labels.size), seeds=[110,220],
            psf_shape=list(psf.shape), projector_shape=[7,7], known_background=1.5,
            calibration_threshold=threshold, **classification_errors(predicted, labels),
            seconds_per_frame=elapsed/len(test),
            input_sha256=hashlib.sha256(train.tobytes()+train_labels.tobytes()+test.tobytes()+labels.tobytes()).hexdigest(),
            build=manifest, checks=['isolated site ordering', 'zero-background residual', 'finite scores'],
            limitations=['known PSF and geometry; automatic calibration not run',
                         'low-spacing Wei projectors not evaluated', 'not the paper EMCCD simulator']), stream, indent=2)
    print('CAPS projection evaluated on the same 512 held-out sites.')


if __name__ == '__main__':
    main()
