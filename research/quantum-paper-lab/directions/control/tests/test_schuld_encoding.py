import json
from pathlib import Path
import sys
import unittest

import numpy as np
import pennylane as qml
from pennylane import numpy as qnp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import schuld_encoding as lab
import schuld_encoding_compare as comp


class Encoding(unittest.TestCase):
    def test_notebook_and_counterexample(self):
        for arm in ("demo11", "demo40"):
            runs, _, _ = lab.train((arm, "match", 42))
            gaps = np.abs([row[-1] for row in runs[10::10]]-np.array(comp.DEMO))
            if arm == "demo11":
                self.assertLess(max(gaps), 1e-8)
            else:
                self.assertGreater(max(gaps), .02)

    def test_parallel_gradient(self):
        circuit, shape = lab.model("A", 3)
        w = qnp.array(np.random.RandomState(42).uniform(size=shape))
        x = np.linspace(-6, 6, 7)
        y = lab.target(x, 5)
        cost = lambda a: qnp.mean((circuit(a, x)-y)**2)/2
        grad = qml.grad(cost)(w)
        for index in [(0, 1, 2, 1), (1, 2, 0, 0)]:
            direction = np.zeros(shape)
            direction[index] = 1e-5
            numerical = (cost(w+direction)-cost(w-direction))/2e-5
            self.assertAlmostEqual(float(grad[index]), float(numerical), places=8)
        np.testing.assert_allclose(circuit(w, x), [circuit(w, s) for s in x], atol=1e-12)

    def test_frequency_and_phase(self):
        x = np.arange(65)*2*np.pi/65
        for f, sign in [(1,-1), (2,1)]:
            c = np.fft.rfft(lab.target(x, 5, f, sign))/65
            np.testing.assert_allclose(c[f:5*f+1:f], .05-sign*.05j, atol=1e-12)
            self.assertLess(max(abs(c[5*f+1:])), 1e-12)
        bare, _ = lab.model("none", 4)
        np.testing.assert_allclose(bare([], x), np.cos(x), atol=1e-12)

    def test_structural_zeros_and_depth_counterexample(self):
        # X strings through B's ring. At depth 4 the mask misses the measured wire.
        mask = [1, 1, 1, 1]
        for depth in range(1, 6):
            for j in range(4):
                mask[(j+1) % 4] ^= mask[j]
            circuit, shape = lab.model("B", 4, depth)
            w = np.random.RandomState(0).uniform(0, 2*np.pi, shape)
            x = np.linspace(-1, 1, 11)
            y = circuit(w, x)
            self.assertGreater(max(abs(y)), .001)
            self.assertEqual(mask[0], int(depth != 4))
            np.testing.assert_allclose(circuit(w, x+np.pi), (-1)**mask[0]*y, atol=1e-12)

    def test_constructive_observable(self):
        for m in range(1, 4):
            rec = comp.construction(m)
            self.assertEqual(rec["frequencies"], (2*m+1)**2)
            self.assertLess(rec["max_error"], 1e-10)

    def test_archived_endpoints_and_bounds(self):
        history, curves, training = [comp.load(lab.OUT, k) for k in ("loss", "curves", "training")]
        self.assertEqual(len(training), 67)
        self.assertEqual(len(history), 2*61+15*101+50*201)
        for row in training:
            def take(t):
                return t[(t["arm"] == row["arm"]) & (t["seed"] == row["seed"]) & (t["panel"] == row["panel"])]
            xy, losses = take(curves), take(history)
            np.testing.assert_array_equal(losses["step"], np.arange(row["steps"]+1))
            mse = np.mean((xy["target"]-xy["prediction"])**2)
            self.assertAlmostEqual(mse, losses[-1]["mse"])
            self.assertAlmostEqual(mse, row["rmse"]**2)
            self.assertLessEqual(row["lower_bound"], row["rmse"]+1e-12)
            self.assertGreater(row["last_harmonic"], 1e-10)
            self.assertLess(row["above_band"], 1e-10)
        groups = training[training["arm"] == "main"]
        for panel, count in zip(lab.F3+lab.F4, [5,0,0,0,0,1,0,5]):
            runs = groups[groups["panel"] == panel]
            self.assertEqual(sum(runs["rmse"] <= .05), count)
            if panel in ("scale", "degree"):
                self.assertTrue(all(runs["lower_bound"] > .29))
        self.assertGreater(min(training[training["arm"] == "caption"]["lower_bound"]), .16)

    def test_comparison(self):
        results = json.loads((lab.OUT/"metrics.json").read_text())
        self.assertEqual(results["sampled"]["support"], results["original"]["support"])
        for label in ("sampled", "original"):
            dist = results[label]
            self.assertGreater(dist["template"], dist["depth"])
            self.assertEqual(dist["support"]["B5"], [1, 3])
        self.assertLess(results["grid_error"], 1e-10)
        self.assertLess(results["above_four"], 1e-10)
        for panel in lab.F4:
            p = results["panels"][panel]
            self.assertLess(p["target_max"], .05)
            self.assertGreater(p["target_candidates"]["2x_+1sin"], 1)
        seeds, ext = comp.extension(lab.OUT)
        self.assertEqual(results["extension"], ext)
        self.assertEqual(len(seeds), 400)
        for key, record in ext.items():
            self.assertLessEqual(record["terminal"], record["ever"])
            self.assertLessEqual(record["ever"], 100)
