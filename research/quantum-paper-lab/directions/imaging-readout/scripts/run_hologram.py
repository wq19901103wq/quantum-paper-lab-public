"""Use slmsuite's GS/WGS implementations on common, deterministic spot targets."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from slmsuite.holography.algorithms import Hologram


def main():
    """给 GS/WGS 相同目标与初始相位，运行 50 次迭代并保存相位、功率和指标。

    效率为目标点功率/总功率；均匀度为 1-(最大-最小)/(最大+最小)，仅数值远场。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    rng = np.random.default_rng(551)
    rows = []
    for n in (3, 5):
        target = np.zeros((128, 128), dtype=np.float32)
        positions = np.linspace(40, 88, n).astype(int)
        target[np.ix_(positions, positions)] = 1
        phase = rng.uniform(-np.pi, np.pi, target.shape).astype(np.float32)
        for method in ('GS', 'WGS-Leonardo', 'WGS-Kim'):
            hologram = Hologram(target.copy(), phase=phase.copy())
            started = time.perf_counter()
            hologram.optimize(method=method, maxiter=50, verbose=False)
            power = np.abs(hologram.get_farfield())**2
            spots = power[target > 0]
            efficiency = float(spots.sum()/power.sum())
            uniformity = float(1-(spots.max()-spots.min())/(spots.max()+spots.min()))
            assert np.isfinite(power).all() and 0 <= efficiency <= 1.00001
            assert efficiency > .5, 'The spot target has not formed'
            artifact = args.output.parent / f'{method}-{n}x{n}.npz'
            with artifact.open('xb') as stream:
                np.savez_compressed(stream, target=target, phase=hologram.get_phase(), power=power)
            rows.append(dict(method=method, spots=n*n, iterations=50, efficiency=efficiency,
                uniformity=uniformity, seconds=time.perf_counter()-started,
                artifact=artifact.name, artifact_sha256=hashlib.sha256(artifact.read_bytes()).hexdigest()))
    with args.output.open('x') as stream:
        json.dump(dict(scope='slmsuite phase-only numerical holography baseline; no U-Net or SLM experiment',
            seed=551, shape=[128,128], records=rows), stream, indent=2)
    print('Six slmsuite target/method combinations completed.')


if __name__ == '__main__':
    main()
