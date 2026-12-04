"""CNN 分配参考实现的一次运行：生成数据、训练、评估并计时对照。

对 (n, m) = (10,7)、(13,9)、(21,13) 三组分别：生成带 SciPy Hungarian
最优标签的数据集（本地规模小于论文，见 metrics 的 dataset_size），80:20
划分，训练小型 CNN（MSE + Adam），在测试集上按论文口径统计单位置准确率
与整阵列比例，并计时对比 SciPy 求解与 CNN 前向。数据集可用 seed 复现，
不压缩归档原始样本。
"""
import argparse
import json
import statistics as stats
import time
from pathlib import Path

import numpy as np
import torch

from cnn_assignment import (AssignmentCNN, decode_digits, encode_digits,
                            input_grid, make_sample, optimal_labels,
                            position_stats, summarize, train)

ROOT = Path(__file__).resolve().parents[1]
SIZES = [(10, 7), (13, 9), (21, 13)]  # 论文 Table 1 的三组 (网格, 目标边长)
DEFAULT_DATASET = {10: 4000, 13: 3000, 21: 2000}  # 本地规模，远小于论文
TIMING_SAMPLES = 500


def build_dataset(n, m, count, seed):
    """生成 count 个样本的输入、标签与原子掩码；标签由 SciPy Hungarian 求得。"""
    rng = np.random.default_rng(seed)
    inputs = np.zeros((count, 1, n, n), dtype=np.float32)
    labels = np.zeros((count, n * n), dtype=int)
    atoms_mask = np.zeros((count, n * n), dtype=bool)
    generation_seconds = 0.
    for i in range(count):
        atoms = make_sample(n, m, rng)
        started = time.perf_counter()
        labels[i] = optimal_labels(n, m, atoms)
        generation_seconds += time.perf_counter() - started
        inputs[i] = input_grid(atoms, n)
        atoms_mask[i, atoms] = True
    encoded = np.stack([encode_digits(row, n) for row in labels])
    encoded = encoded.reshape(count, -1)  # (count, digits*n²)，与网络输出对齐
    return inputs, labels, atoms_mask, encoded, generation_seconds / count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset-size', type=int, nargs='+',
                        default=[DEFAULT_DATASET[n] for n, _ in SIZES],
                        help='每组数据集规模，顺序对应 10/13/21')
    parser.add_argument('--epochs', type=int, default=60)
    parser.add_argument('--seed', type=int, default=20261028)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a new output file; previous results are retained')
    results = []
    for (n, m), count in zip(SIZES, args.dataset_size):
        started = time.perf_counter()
        inputs, labels, atoms_mask, encoded, gen_per_sample = build_dataset(
            n, m, count, args.seed + n)
        split = int(0.8 * count)
        model = AssignmentCNN(n)
        losses = train(model,
                       torch.from_numpy(inputs[:split]),
                       torch.from_numpy(encoded[:split]),
                       epochs=args.epochs, seed=args.seed + n)
        model.eval()
        with torch.no_grad():
            test_inputs = torch.from_numpy(inputs[split:])
            forward_started = time.perf_counter()
            pred = model(test_inputs).numpy()
            forward_seconds = (time.perf_counter() - forward_started) / len(test_inputs)
        pred_labels = np.stack([decode_digits(row, n) for row in pred])
        overall, per_sample = position_stats(pred_labels, labels[split:],
                                             atoms_mask[split:])
        # SciPy 计时：在测试集子集上重新求解 Hungarian。
        rng = np.random.default_rng(args.seed + 1000 + n)
        scipy_seconds = []
        for _ in range(min(TIMING_SAMPLES, len(test_inputs))):
            atoms = make_sample(n, m, rng)
            t0 = time.perf_counter()
            optimal_labels(n, m, atoms)
            scipy_seconds.append(time.perf_counter() - t0)
        row = dict(grid=n, target_side=m, atoms=m * m, dataset=count,
            train_samples=split, test_samples=count - split,
            epochs=args.epochs, final_loss=losses[-1], losses=losses,
            label_generation_ms=1e3 * gen_per_sample,
            position_accuracy_percent=100. * overall,
            **summarize(per_sample),
            scipy_solve_ms=1e3 * stats.median(scipy_seconds),
            cnn_forward_ms=1e3 * forward_seconds,
            speedup=stats.median(scipy_seconds) / max(forward_seconds, 1e-12),
            elapsed_seconds=time.perf_counter() - started)
        results.append(row)
        print(json.dumps({key: value for key, value in row.items()
                          if key != 'losses'}, ensure_ascii=False), flush=True)
    result = dict(
        paper='https://doi.org/10.3390/app14177877',
        paper_version='Applied Sciences 14, 7877 (2024), §2 cost model, '
                      '§3 CNN formulation, §4 Table 1 metrics',
        paper_reproduced=False,
        scope='Reference CNN assignment: SciPy-Hungarian labels, digit-split '
              'encoding, small CNN, paper metric口径 on a smaller local dataset',
        model=dict(cost='squared Euclidean (alpha=2) with large penalty M',
                   encoding='digits planes (2 for 10x10, 3 otherwise)',
                   cnn_channels=(16, 32, 16), dropout=0.005, loss='MSE',
                   optimizer='Adam', split='80:20'),
        limitations=['Local dataset sizes are far smaller than the paper '
                     '(200k/600k/1M); accuracies are not comparable point-by-point.',
                     'CNN channel widths and epoch counts are local defaults; '
                     'the paper does not publish them.',
                     'No collision-free path scheduling or hardware; the CNN '
                     'predicts assignments only.',
                     'Table 2 raw timing values not available in archived text; '
                     'only the qualitative speedup claims are referenced.'])
    result['results'] = results
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as out:
        json.dump(result, out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write('\n')


if __name__ == '__main__':
    main()
