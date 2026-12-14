"""cnn_label_ties 的独立小规模枚举测试。

不训练任何网络。用 itertools 穷举全部指派，验证：
- 整数 Hungarian 的首解代价等于穷举最小值；
- 二级最小化解的原始代价不变、标签一一对应（双射）；
- 二级最小化报告的一致数与穷举最小值一致；
- 唯一性判定与非唯一比例正确。
"""

import itertools
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from cnn_label_ties import (
    PAPER_SIZES,
    analyze_sample,
    hungarian,
    make_atoms,
    second_level_matrix,
    squared_euclidean_cost,
    target_block_coords,
    write_outputs,
)


def brute_force_min(n, m, atoms):
    """穷举所有 atom→target 指派，返回 (最小代价, 最小一致数, 是否唯一)。

    目标是居中 m×m 方块，原子数与目标数都等于 m²。
    """
    targets = target_block_coords(n, m)
    cost = squared_euclidean_cost(n, atoms, targets)
    k = len(atoms)
    best_cost, best_agree = None, None
    unique_min = None
    for perm in itertools.permutations(range(k)):
        c = sum(cost[i][perm[i]] for i in range(k))
        if best_cost is None or c < best_cost:
            best_cost = c
            best_agree = None  # 重新统计最优指派里的一致性
            unique_min = set()
        if unique_min is not None and c == best_cost:
            unique_min.add(perm)
    # 用首解（hungarian 之解）作为"原标签"参考，统计最小一致数。
    cols1, _ = hungarian(cost)
    labels1 = [targets[cols1[i]] for i in range(k)]
    best_agree = None
    for perm in unique_min:
        agree = sum(1 for i in range(k) if targets[perm[i]] == labels1[i])
        if best_agree is None or agree < best_agree:
            best_agree = agree
    is_unique = len(unique_min) == 1
    return best_cost, best_agree, is_unique


class HungarianTests(unittest.TestCase):
    def test_squared_euclidean_cost_hand(self):
        """小例手算：格 0=(0,0)、目标 5=(1,1) 的平方欧氏距离为 2。"""
        n, m = 4, 2
        atoms = sorted(random.Random(1).sample(range(n * n), m * m))
        targets = target_block_coords(n, m)
        cost = squared_euclidean_cost(n, atoms, targets)
        self.assertEqual(len(cost), m * m)
        self.assertEqual(len(cost[0]), m * m)
        for i, a in enumerate(atoms):
            ar, ac = divmod(a, n)
            for j, t in enumerate(targets):
                tr, tc = divmod(t, n)
                self.assertEqual(cost[i][j], (ar - tr) ** 2 + (ac - tc) ** 2)

    def test_hungarian_matches_enumeration_small(self):
        """整数 Hungarian 首解代价与穷举最小值一致（多组小规模）。"""
        cases = [(4, 2), (5, 2), (5, 3)]  # m²=4,4,9 的穷举仍轻量
        rng = random.Random(7)
        for n, m in cases:
            for _ in range(5):
                atoms = sorted(rng.sample(range(n * n), m * m))
                cost = squared_euclidean_cost(n, atoms, target_block_coords(n, m))
                _, our_cost = hungarian(cost)
                best_cost, _, _ = brute_force_min(n, m, atoms)
                self.assertEqual(our_cost, best_cost)

    def test_analyze_sample_matches_brute_force(self):
        """analyze_sample 的代价、一致数与唯一性与穷举一致。"""
        cases = [(4, 2), (5, 2), (5, 3)]
        rng = random.Random(11)
        for n, m in cases:
            for _ in range(4):
                atoms = sorted(rng.sample(range(n * n), m * m))
                rec = analyze_sample(n, m, atoms, 0)
                best_cost, best_agree, is_unique = brute_force_min(n, m, atoms)
                self.assertEqual(rec["cost_first"], best_cost)
                self.assertEqual(rec["cost_second"], rec["cost_first"])  # 原代价不变
                self.assertEqual(rec["agreements"], best_agree)
                self.assertEqual(rec["unique"], is_unique)
                self.assertTrue(rec["bijective_first"])
                self.assertTrue(rec["bijective_second"])

    def test_unique_and_nonunique_cases_exist(self):
        """两个人工小例分别对应唯一/非唯一最优，验证判定。"""
        # 高度不对称：4×4，四个原子挤在左上，目标居中 2×2 —— 唯一。
        n, m = 4, 2
        atoms_unique = [0, 1, 4, 5]
        rec = analyze_sample(n, m, atoms_unique, 0)
        self.assertTrue(rec["unique"])
        # 穷举扫描得到的非唯一小例：最优指派不唯一，且可与首解全不同。
        atoms_tied = [3, 5, 7, 15]
        rec2 = analyze_sample(n, m, atoms_tied, 0)
        self.assertFalse(rec2["unique"])
        self.assertGreater(rec2["differing_positions"], 0)
        # 另一非唯一小例：4 个位置中与首解一致 2 个。
        rec3 = analyze_sample(n, m, [0, 3, 7, 11], 0)
        self.assertFalse(rec3["unique"])
        self.assertEqual(rec3["differing_positions"], 2)

    def test_second_level_matrix_keeps_optimal_cost(self):
        """二级矩阵最小化的原始代价必须等于首解（验证原代价未变）。"""
        n, m = 10, 7
        rng = random.Random(3)
        atoms = sorted(rng.sample(range(n * n), m * m))
        targets = target_block_coords(n, m)
        cost = squared_euclidean_cost(n, atoms, targets)
        cols1, c1 = hungarian(cost)
        labels1 = [targets[cols1[i]] for i in range(len(atoms))]
        sec = second_level_matrix(cost, targets, labels1)
        cols2, _ = hungarian(sec)
        c2 = sum(cost[i][cols2[i]] for i in range(len(atoms)))
        self.assertEqual(c1, c2)


class SamplingTests(unittest.TestCase):
    def test_make_atoms_deterministic_and_sorted(self):
        """固定种子、无放回、升序；不按效果挑选。"""
        rng = random.Random(19100)
        for n, m in [(10, 7), (13, 9), (21, 13)]:
            atoms = make_atoms(n, m, rng)
            self.assertEqual(len(atoms), m * m)
            self.assertEqual(atoms, sorted(atoms))
            self.assertEqual(len(set(atoms)), m * m)  # 无放回
            self.assertTrue(all(0 <= a < n * n for a in atoms))
        # 相同种子可复现
        rng1 = random.Random(19100)
        rng2 = random.Random(19100)
        a1 = [make_atoms(10, 7, rng1) for _ in range(3)]
        a2 = [make_atoms(10, 7, rng2) for _ in range(3)]
        self.assertEqual(a1, a2)


class OutputTests(unittest.TestCase):
    def test_write_outputs_creates_metrics_and_lf_csv(self):
        """写出的 metrics.json 可解析、comparison.csv 为 LF 且含表头。"""
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "metrics.json"
            payload = {
                "paper": "x",
                "results": [],
                "per_sample": [
                    {
                        "grid": 10,
                        "target_side": 7,
                        "atoms": 49,
                        "sample_index": 0,
                        "cost_first": 1,
                        "cost_second": 1,
                        "cost_unchanged": True,
                        "bijective_first": True,
                        "bijective_second": True,
                        "agreements": 49,
                        "agreement_rate": 1.0,
                        "differing_positions": 0,
                        "unique": True,
                    },
                ],
            }
            write_outputs(out, payload)
            self.assertTrue(out.exists())
            self.assertTrue(out.with_name("comparison.csv").exists())
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["paper"], "x")
            csv_text = out.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r\n", csv_text)  # LF
            self.assertTrue(
                csv_text.startswith((b"grid,target_side,atoms,sample_index",))
            )


class ConfigTests(unittest.TestCase):
    def test_paper_sizes_match_comparison_doc(self):
        """三组规模与 CNN_COMPARISON.md 对齐。"""
        self.assertEqual([s["grid"] for s in PAPER_SIZES], [10, 13, 21])
        self.assertEqual([s["target_side"] for s in PAPER_SIZES], [7, 9, 13])
        self.assertEqual(
            [
                s["atoms"] if "atoms" in s else s["target_side"] ** 2
                for s in PAPER_SIZES
            ],
            [49, 81, 169],
        )
        # 论文 Table 1 数值（来自 CNN_COMPARISON.md）
        self.assertEqual(
            [s["position_accuracy_percent"] for s in PAPER_SIZES], [99.63, 98.93, 97.24]
        )
        self.assertEqual(
            [s["defect_free_percent"] for s in PAPER_SIZES], [87.85, 68.54, 4.45]
        )


if __name__ == "__main__":
    unittest.main()
