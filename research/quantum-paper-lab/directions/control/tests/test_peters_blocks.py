import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import peters_blocks as b
from train_peters_blocks import row_blocks


class BlockTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("torch"), "requires training environment")
    def test_linear_gradient(self):
        import torch
        torch.manual_seed(11)
        layer = torch.nn.Linear(29, 512).double()
        x = torch.randn(256, 29, requires_grad=True, dtype=torch.float64)
        a, c = layer(x), row_blocks(layer, x)
        dy = torch.randn_like(a)
        grad = lambda y: torch.autograd.grad(y, (x, layer.weight, layer.bias), dy)
        torch.testing.assert_close(a, c, atol=1e-12, rtol=0)
        for first, second in zip(grad(a), grad(c)):
            torch.testing.assert_close(first, second, atol=1e-12, rtol=0)
        with self.assertRaises(ValueError):
            row_blocks(torch.nn.Linear(28, 512), x)

    @unittest.skipUnless(importlib.util.find_spec("torch"), "requires training environment")
    def test_float32_accumulation(self):
        import torch
        torch.manual_seed(11)
        layer = torch.nn.Linear(29, 512)
        x = torch.randn(256, 29, requires_grad=True)
        first, second = layer(x), row_blocks(layer, x)
        dy = torch.randn_like(first)
        ref = torch.autograd.grad(first, (x, layer.weight, layer.bias), dy)
        alt = torch.autograd.grad(second, (x, layer.weight, layer.bias), dy)
        for name, a, c in zip(("output", "input gradient", "weight gradient", "bias gradient"),
                              (first, *ref), (second, *alt)):
            torch.testing.assert_close(a, c, atol=5e-5, rtol=1e-5)
            print(name, int((a != c).sum()), float((a-c).detach().abs().max()))

    def test_whole_group_required(self):
        with tempfile.TemporaryDirectory() as td:
            logs = b.p.read(b.FOLDER / "seeds.json")
            logs.pop(b.NAMES[-1])
            (Path(td) / "seeds.json").write_text(json.dumps(logs))
            with self.assertRaisesRegex(ValueError, "five hot affine"):
                b.validate(Path(td))

    def test_cannot_choose_later_tie_or_short_run(self):
        name = b.NAMES[0]
        log = b.p.read(b.FOLDER / "seeds.json")[name]
        log.update(validation_mean_rewards=[1., 1.] + [0.]*8, mean_validation_reward=1.)
        for step, updates in [(200000, 126720), (100000, 126464)]:
            with self.assertRaises(ValueError):
                b.p.selection(dict(log, selected_step=step, updates=updates), name, "affine")

    def test_all_unchanged_groups_and_comparison(self):
        result = b.rebuild()
        old = b.p.read(b.p.ROOT / "peters-selection-20261219/metrics.json")
        self.assertEqual(result["original_affine"]["outside_band_times_ms"], [0., .0273, 1.2285])
        self.assertEqual(len(result["selection"]), 30)
        for k in set(old["selection"])-set(b.NAMES):
            self.assertEqual(old["selection"][k], result["selection"][k])
        for k in set(old["bars"])-{b.KEY}:
            self.assertEqual(old["bars"][k], result["bars"][k])
        for k in ("mlp", "mlp_large"):
            self.assertEqual(old["hot_curves"][k], result["hot_curves"][k])
        self.assertEqual(len(result["hot_curves"]["affine"]["points"]), 100)
        before = old["hot_curves"]["affine"]["points"]
        after = result["hot_curves"]["affine"]["points"]
        self.assertEqual(result["affine_diagnostic"]["new_inside_old_band"],
                         sum(abs(after[i]["delta"]) <= before[i]["tolerance"] for i in range(100)))
        self.assertEqual(result, b.p.read(b.FOLDER / "metrics.json"))
