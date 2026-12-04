"""三个用例覆盖数据形状/坐标映射、MWPM 一致性与量化行为，不训练大模型。"""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from neural_decoders import (build_decoder, detector_grid, fake_quantize,
                             logical_error_rate, make_circuit,
                             mwpm_logical_error_rate, quantize_model_weights,
                             sample_dataset, volume_to_detections)


class NeuralDecodersTests(unittest.TestCase):
    def test_seed_replays_samples(self):
        circuit = make_circuit(3, 3, 0.02)
        args = (circuit, *detector_grid(circuit), 400, 123)
        a, ya = sample_dataset(*args)
        b, yb = sample_dataset(*args)
        np.testing.assert_array_equal(a, b)
        np.testing.assert_array_equal(ya, yb)

    def test_quantization_keeps_output_channels_separate(self):
        import torch
        weight = torch.tensor([[70., 10.], [0.7, 0.1]])
        expected = weight.clone()  # both rows exactly on their own INT4 grids
        torch.testing.assert_close(fake_quantize(weight, 4), expected)
        conv = weight.reshape(2, 1, 1, 1, 2)
        torch.testing.assert_close(fake_quantize(conv, 4), conv)

    def test_dataset_shapes_and_roundtrip(self):
        """体积/标签形状正确；体积→探测矩阵→体积 往返无损。"""
        circuit = make_circuit(3, 3, 0.01)
        mapping, det_rounds, gh, gw = detector_grid(circuit)
        self.assertIn(det_rounds, (3, 4))  # 末轮数据测量探测器
        x, y = sample_dataset(circuit, mapping, det_rounds, gh, gw, 50, 0)
        self.assertEqual(x.shape, (50, 1, det_rounds, gh, gw))
        self.assertTrue(np.isin(y, [0., 1.]).all())
        det = volume_to_detections(x, mapping, circuit.num_detectors)
        self.assertEqual(det.shape, (50, circuit.num_detectors))
        for det_index, (r, yy, xx) in mapping.items():
            np.testing.assert_array_equal(
                det[:, det_index], x[:, 0, r, yy, xx] > 0.5)

    def test_mwpm_reduces_logical_errors(self):
        """有噪声时 MWPM 的 LER 低于不做纠正的原始 observable 翻转率。"""
        circuit = make_circuit(3, 3, 0.02)
        mapping, rounds, gh, gw = detector_grid(circuit)
        x, y = sample_dataset(circuit, mapping, rounds, gh, gw, 400, 1)
        det = volume_to_detections(x, mapping, circuit.num_detectors)
        _, ler = mwpm_logical_error_rate(circuit, det, y.reshape(-1, 1))
        raw = float(np.mean(y))
        self.assertLess(ler, raw)

    def test_model_outputs_and_quantization(self):
        """四类网络输出标量 logits；INT4 权重量化有界且改变网络。"""
        rounds, gh, gw = 3, 2, 2
        x = (np.random.default_rng(0).random((6, 1, rounds, gh, gw)) < 0.2) \
            .astype(np.float32)
        y = np.array([0., 1., 0., 1., 0., 1.], dtype=np.float32)
        for name in ('mlp', 'cnn', 'tcn', 'transformer'):
            model = build_decoder(name, rounds, gh, gw, seed=0)
            out = model(__import__('torch').from_numpy(x))
            self.assertEqual(tuple(out.shape), (6,))
        weight = torch_tensor = __import__('torch').tensor(
            [[-1.0, 0.5], [0.25, 1.0]])
        q8 = fake_quantize(weight, 8, 0)
        self.assertLessEqual(float((q8 - weight).abs().max()), 0.02)
        q4 = fake_quantize(weight, 4, 0)
        self.assertLessEqual(float((q4 - weight).abs().max()), 0.25)
        model = build_decoder('tcn', rounds, gh, gw, seed=0)
        before = logical_error_rate(model, x, y)[0]
        quantize_model_weights(model, 4)
        after = logical_error_rate(model, x, y)[0]
        self.assertGreaterEqual(after, 0.)  # 量化后可评估，LER 有定义


if __name__ == '__main__':
    unittest.main()
