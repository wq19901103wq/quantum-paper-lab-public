"""Tests for the independent third-party complex loss and the paired comparison.

Covers the complex-reference form of the loss, the strict w=200/A_t>0.1 weight
boundary, 2*pi phase periodicity, the fixed 102/26 data split, seed-aligned
paired initialization, reproducibility of the fixed training order, and an
end-to-end run that writes metrics.json and comparison.csv into a temp outdir.

Requires numpy/torch (the parent machine runs these).
"""
import json
import sys
import tempfile
from pathlib import Path
import unittest

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import lin_complex as lc
from hologram_ai import HologramCNN, hologram_loss


def _make(amp, phi):
    t = torch.zeros(1, 2, 1, 1, dtype=torch.float64)
    t[:, 0] = amp
    t[:, 1] = phi
    return t


def _samples(n, image, rng):
    out = []
    for _ in range(n):
        n_spots = 4
        ys = rng.uniform(0.5, image - 0.5, n_spots)
        xs = rng.uniform(0.5, image - 0.5, n_spots)
        weights = rng.uniform(0.3, 1.0, n_spots)
        weights[0] = 0.0
        phases = rng.uniform(-np.pi, np.pi, n_spots)
        out.append(dict(ys=ys.tolist(), xs=xs.tolist(),
                        weights=weights.tolist(), phases=phases.tolist()))
    return out


class ComplexLossTests(unittest.TestCase):
    def test_matches_complex_reference(self):
        """独立实现等于复数参考式 mean(w |A_p e^{i φ_p} − A_t e^{i φ_t}|²)。"""
        pred = torch.randn(3, 2, 5, 4, dtype=torch.float64)
        target = torch.rand(3, 2, 5, 4, dtype=torch.float64) * 2.0
        got = float(lc.complex_loss(pred, target))
        a_p = pred[:, 0].numpy()
        phi_p = pred[:, 1].numpy()
        a_t = target[:, 0].numpy()
        phi_t = target[:, 1].numpy()
        w = np.where(a_t > 0.1, 200.0, 1.0)
        z = a_p * np.exp(1j * phi_p) - a_t * np.exp(1j * phi_t)
        ref = float((w * np.abs(z) ** 2).mean())
        self.assertAlmostEqual(got, ref, delta=abs(ref) * 1e-9)

    def test_weight_boundary_strict(self):
        """A_t 恰为 0.1 不取 200；0.2 才取 200；0.05 取 1。"""
        a = torch.tensor([0.05, 0.1, 0.2], dtype=torch.float64)
        np.testing.assert_array_equal(lc.compute_loss_weights(a).numpy(),
                                      [1.0, 1.0, 200.0])
        # 单个像素：pred 幅度/相位为 0，|err|² = A_t²，损失 = mean(w A_t²)。
        pred = torch.zeros(1, 2, 1, 3, dtype=torch.float64)
        target = torch.zeros(1, 2, 1, 3, dtype=torch.float64)
        target[:, 0] = a.view(1, 1, 1, 3)
        expected = float((lc.compute_loss_weights(a) * a ** 2).mean())
        self.assertAlmostEqual(float(lc.complex_loss(pred, target)), expected)
        self.assertAlmostEqual(expected, 2.670833333333333, places=9)

    def test_phase_periodicity(self):
        """复数损失对 2π 相位平移不变（L1+L2 不是），并对公共相移不变。"""
        pred = _make(1.0, 0.2)
        t0 = _make(0.8, 1.1)
        t2pi = _make(0.8, 1.1 + 2.0 * torch.pi)
        base = float(lc.complex_loss(pred, t0))
        self.assertAlmostEqual(float(lc.complex_loss(pred, t2pi)), base)
        self.assertNotAlmostEqual(float(hologram_loss(pred, t0)),
                                  float(hologram_loss(pred, t2pi)))
        off = 1.3
        self.assertAlmostEqual(
            float(lc.complex_loss(_make(1.0, 0.2 + off), _make(0.8, 1.1 + off))),
            base)


class SplitTests(unittest.TestCase):
    def test_split_aligns_archived_run(self):
        self.assertEqual(lc.compute_split(128), 102)
        self.assertEqual(lc.compute_split(128), 128 - 26)
        self.assertEqual(lc.compute_split(10), 8)


class PairedInitTests(unittest.TestCase):
    def test_seed_aligned_init_identical(self):
        """固定 seed 下两个 HologramCNN 初始权重逐位一致（配对前提）。"""
        torch.manual_seed(lc.DEFAULT_SEED)
        m1 = HologramCNN(16)
        torch.manual_seed(lc.DEFAULT_SEED)
        m2 = HologramCNN(16)
        s1, s2 = m1.state_dict(), m2.state_dict()
        self.assertEqual(list(s1.keys()), list(s2.keys()))
        for k in s1:
            np.testing.assert_array_equal(s1[k].numpy(), s2[k].numpy())

    def test_training_reproducible(self):
        """相同 seed/顺序/批次的训练损失可复现。"""
        inputs = torch.randn(6, 2, 8, 8)
        targets = torch.rand(6, 2, 8, 8)
        trials = []
        for _ in range(2):
            torch.manual_seed(lc.DEFAULT_SEED)
            model = HologramCNN(8)
            trials.append(lc.train_model(model, inputs, targets, lc.complex_loss,
                                         epochs=2, batch=4, lr=1e-3,
                                         seed=lc.DEFAULT_SEED, verbose=False))
        np.testing.assert_allclose(trials[0], trials[1], rtol=0, atol=0)
        self.assertEqual(len(trials[0]), 2)


class EndToEndTests(unittest.TestCase):
    def test_end_to_end_io(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            data_dir = tmp / 'data'
            data_dir.mkdir()
            rng = np.random.default_rng(5)
            n, image = 10, 8
            inputs = rng.normal(size=(n, 2, image, image)).astype(np.float32)
            targets = np.stack([
                np.abs(rng.normal(size=(n, image, image))).astype(np.float32),
                rng.uniform(-np.pi, np.pi, (n, image, image)).astype(np.float32),
            ], axis=1)
            npz_path = data_dir / 'metrics.dataset.npz'
            np.savez_compressed(npz_path, inputs=inputs, targets=targets)
            (data_dir / 'metrics.samples.json').write_text(
                json.dumps(_samples(n, image, rng)))
            out = tmp / 'out'
            lc.main(['--data', str(npz_path), '--outdir', str(out),
                     '--epochs', '1', '--batch', '4', '--seed', str(lc.DEFAULT_SEED)])

            m = json.loads((out / 'metrics.json').read_text())
            self.assertEqual(m['config']['train_split'], 8)
            self.assertEqual(m['config']['test_split'], 2)
            self.assertEqual(m['config']['seed'], lc.DEFAULT_SEED)
            self.assertEqual(m['reference_phase_std_rad'], 0.2)
            self.assertEqual(len(m['per_sample_phase_std_rad']['l1l2']), 2)
            self.assertEqual(len(m['per_sample_phase_std_rad']['complex']), 2)
            self.assertEqual(len(m['losses_l1l2']), 1)
            self.assertEqual(len(m['losses_complex']), 1)
            self.assertIn('summary_vs_reference', m)
            self.assertIn('threshold_diagnostics', m)
            self.assertIn('third_party_loss', m)

            rows = (out / 'comparison.csv').read_text().splitlines()
            self.assertTrue(rows[0].startswith('sample_index'))
            self.assertIn('complex_minus_l1l2_rad', rows[0])
            self.assertIn('l1l2_minus_0.2_rad', rows[0])
            self.assertEqual(len(rows) - 1, 2)


if __name__ == '__main__':
    unittest.main()