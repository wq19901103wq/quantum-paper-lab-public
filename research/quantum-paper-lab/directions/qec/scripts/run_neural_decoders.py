"""历史小网络探索入口；不使用 arXiv:2605.12046 的作者网络或完整噪声。

对 d=3（SD 噪声、轮数=d）在三个训练集规模上训练 MLP/3D-CNN/TCN/
Transformer 四类解码器， held-out 测试集上报告每 shot LER，并以
PyMatching MWPM 在同一测试集对照；对最优的两个架构做 W8/W4 权重量化
（PTQ 侧）记录变化，不能据此判断 W4A4；最后在 d=5 上用
中等规模数据训练 TCN 与 CNN 各一次，检查距离扩展趋势。GNN 与 FPGA
部分不在本轮软件范围。
"""
import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import torch

from decoder_metrics import logical_error_counts, wilson
from neural_decoders import (build_decoder, detector_grid, logical_error_rate,
                             make_circuit, mwpm_logical_error_rate,
                             quantize_model_weights, sample_dataset,
                             train_decoder, volume_to_detections)

SIZES = (3000, 30000, 100000)
ARCHITECTURES = ('mlp', 'cnn', 'tcn', 'transformer')
TEST_SHOTS = 8000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--distance', type=int, default=3)
    parser.add_argument('--distance-large', type=int, default=5)
    parser.add_argument('--error-rate', type=float, default=0.005,
                        help='SD 去极化物理错误率（论文取伪阈值附近）')
    parser.add_argument('--sizes', type=int, nargs='+', default=list(SIZES))
    parser.add_argument('--epochs', type=int, default=20)
    parser.add_argument('--epochs-large', type=int, default=12,
                        help='最大训练集规模使用的轮数')
    parser.add_argument('--seed', type=int, default=20261028)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a new output file; previous results are retained')
    started = time.perf_counter()
    records = []
    for distance in (args.distance, args.distance_large):
        rounds = distance
        circuit = make_circuit(distance, rounds, args.error_rate)
        mapping, det_rounds, gh, gw = detector_grid(circuit)
        # Stim 生成电路含末轮数据测量探测器，时间维为轮数或轮数+1。
        assert det_rounds in (rounds, rounds + 1)
        # 固定测试集：所有规模与架构共用，保证 LER 可比。
        x_test, y_test = sample_dataset(circuit, mapping, det_rounds, gh, gw,
                                        TEST_SHOTS, args.seed + 77)
        det_test = volume_to_detections(x_test, mapping, circuit.num_detectors)
        _, mwpm_ler = mwpm_logical_error_rate(
            circuit, det_test, y_test.reshape(-1, 1).astype(bool))
        for size in args.sizes if distance == args.distance else (30000,):
            epochs = args.epochs if size < max(args.sizes) else args.epochs_large
            x_train, y_train = sample_dataset(circuit, mapping, det_rounds, gh, gw,
                                              size, args.seed + size)
            for name in ARCHITECTURES if distance == args.distance else ('tcn', 'cnn'):
                model = build_decoder(name, det_rounds, gh, gw, seed=args.seed)
                train_decoder(model, x_train, y_train, epochs=epochs,
                              seed=args.seed)
                ler, predicted = logical_error_rate(model, x_test, y_test)
                counts = logical_error_counts(
                    predicted.reshape(-1, 1).astype(int),
                    y_test.reshape(-1, 1).astype(int))
                record = dict(distance=distance, train_size=size,
                              architecture=name, test_ler=ler,
                              ler_wilson95=wilson(counts['errors'], counts['shots']),
                              mwpm_ler=mwpm_ler)
                if distance == args.distance and size == max(args.sizes) \
                        and name in ('tcn', 'cnn'):
                    for bits in (8, 4):
                        clone = build_decoder(name, det_rounds, gh, gw, seed=args.seed)
                        clone.load_state_dict(model.state_dict())
                        quantize_model_weights(clone, bits)
                        q_ler, _ = logical_error_rate(clone, x_test, y_test)
                        record[f'ptq_w{bits}_ler'] = q_ler
                records.append(record)
                print(json.dumps(record), flush=True)
    result = dict(
        paper='https://arxiv.org/abs/2605.12046',
        paper_version='arXiv:2605.12046v1 (2026-05-12), §3.1 architectures, '
                      '§4.1 data scaling, §4.2 PTQ',
        paper_reproduced=False,
        scope='Historical local simplified architectures, after-Clifford-only '
              'noise, MWPM reference and weight-only quantization probe',
        config=dict(distances=[args.distance, args.distance_large],
                    error_rate=args.error_rate, rounds='distance',
                    sizes=args.sizes, test_shots=TEST_SHOTS,
                    epochs=args.epochs, epochs_large=args.epochs_large,
                    architectures=list(ARCHITECTURES),
                    gnn='not implemented this round (detector-level supervision)'),
        records=records,
        limitations=['Local architectures and noise differ from the author models; '
                     'the paper uses 1e5 to 2.5e7 samples depending on distance.',
                     'GNN (detector-level neural BP) and the full Brevitas '
                     'QAT/FPGA pipeline are not implemented.',
                     'PTQ here is weight-side symmetric per-channel fake-quant; '
                     'activation quantization and QAT are not reproduced.',
                     'Sycamore fine-tuning (Table 1) requires the experimental '
                     'dataset, not converted locally.'])
    result['elapsed_seconds'] = time.perf_counter() - started
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as out:
        json.dump(result, out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write('\n')
    print(json.dumps({'status': 'done', 'records': len(records)}), flush=True)


if __name__ == '__main__':
    main()
