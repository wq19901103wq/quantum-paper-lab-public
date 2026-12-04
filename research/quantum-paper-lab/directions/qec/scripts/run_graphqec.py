"""Run GraphQEC's BB code builder and BP+OSD decoder without rewriting either."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
from decoder_metrics import logical_error_counts


def main():
    """调用作者 BB72 电路与 BP+OSD，三个噪声点各 128 shots，统计块错误。

    解码器按 p=0.001 固定校准；多逻辑位任一错误算一次块错误，未运行神经解码。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upstream', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.upstream))
    from graphqec.qecc import get_code
    from graphqec.decoder.bposd import BPOSD
    code = get_code('ETHBBCode', profile_name='[[72,12,6]]', check_basis='ZX')
    rows = []
    # Calibrate decoder at p=.001, also check the same decoder on zero-noise data.
    dem = code.get_dem(3, physical_error_rate=.001)
    decoder = BPOSD(dem, max_iter=100, osd_order=2, n_process=1)
    try:
        for p in (0., .001, .005):
            circuit = code.get_syndrome_circuit(3, physical_error_rate=p)
            samples, observables = circuit.compile_detector_sampler(seed=601).sample(128, separate_observables=True)
            started = time.perf_counter()
            predicted = decoder.decode(samples, batch_size=32)
            assert predicted.shape == observables.shape
            counts = logical_error_counts(predicted, observables)
            errors = counts["errors"]
            if p == 0:
                assert errors == 0 and not np.any(samples)
            rows.append(dict(physical_error_rate=p, decoder_error_rate=.001, shots=128,
                logical_block_errors=errors, logical_block_error_rate=errors/128,
                no_decoder_block_errors=counts["uncorrected"],
                seconds=time.perf_counter()-started, num_detectors=circuit.num_detectors,
                num_observables=circuit.num_observables,
                circuit_sha256=hashlib.sha256(str(circuit).encode()).hexdigest(),
                sample_sha256=hashlib.sha256(samples.tobytes()+observables.tobytes()).hexdigest()))
    finally:
        if decoder._pool is not None:
            decoder._pool.close()
            decoder._pool.join()
    with args.output.open('x') as stream:
        json.dump(dict(scope='author BB72 circuit and BP+OSD baseline; neural decoder not evaluated',
            cycles=3, seed=601, bp_max_iter=100, osd_order=2, records=rows), stream, indent=2)
    print('GraphQEC BB72 circuit and BP+OSD adapter passed.')


if __name__ == '__main__':
    main()
