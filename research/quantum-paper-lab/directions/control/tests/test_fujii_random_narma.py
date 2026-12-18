import json
from pathlib import Path
import sys
import unittest

import numpy as np
from scipy.linalg import expm

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fujii_random_narma as sim
from fujii_narma import fit_nmse


class RandomNarma(unittest.TestCase):
    def test_readout_against_full_density(self):
        h, _ = sim.hamiltonian(np.random.default_rng(3), False)
        u = np.array([0.0, 0.37, 1.0, 0.19, 0.68])
        for tau in (1, 128):
            values, _ = sim.readouts(h, u, tau, 0)
            density = np.zeros((32, 32), complex)
            density[0, 0] = 1
            step = expm(-1j * h * tau / 50)
            for k, p in enumerate(u):
                memory = density.reshape(2, 16, 2, 16).trace(axis1=0, axis2=2)
                psi = np.sqrt([1 - p, p])
                density = np.kron(np.outer(psi, psi), memory)
                for m in range(50):
                    density = step @ density @ step.conj().T
                    expected = density.diagonal().real @ sim.P_ZERO
                    np.testing.assert_allclose(
                        values[k, m], expected, atol=1e-11, rtol=0
                    )

    def test_baselines(self):
        s, y = sim.signal()
        self.assertEqual(y.shape, (4000, 5))
        lr = sim.nmse(s[1000:, None], y)[0]
        np.testing.assert_allclose(
            lr, [fit_nmse(s[1000:], col) for col in y.T], rtol=1e-11
        )
        w = np.array([[0.1, 0.3], [-0.4, 0.2]])
        win = np.array([[0.7], [-0.2]])
        radii = np.array([0.05, 1.95])
        states = sim.esn_states(s[:1004], w, win, radii)
        for i, r in enumerate(radii):
            x = np.zeros(2)
            for k, u in enumerate(s[:1004]):
                x = np.tanh(r * w @ x + win[:, 0] * u)
                if k >= 1000:
                    np.testing.assert_allclose(states[k - 1000, :, i], x, atol=1e-13)

    def test_reference_and_runs(self):
        def load(name):
            return json.loads((sim.HERE / (name + ".json")).read_text())

        ref = load("reference")
        result, rows = sim.compare(ref, load("trials"))
        self.assertEqual(
            (len(rows), result["qr_hits"], result["lr_hits"]), (245, 178, 0)
        )
        self.assertLess(result["max_trace_error"], 1e-9)
        self.assertEqual(sum(r["below_lr"] for r in result["summary"].values()), 240)
        for panel in ref.values():
            self.assertTrue(
                all(
                    p["y_high"] > p["y"] > p["y_low"] and p["paper_sd"] > 0
                    for p in panel["points"]
                )
            )
        self.assertAlmostEqual(ref["20"]["lr"]["paper"], 0.00418363, places=7)
        self.assertAlmostEqual(ref["5"]["points"][-1]["paper"], 0.00011096449, places=9)

    def test_select_after_averaging(self):
        ref = json.loads((sim.HERE / "reference.json").read_text())
        data = json.loads((sim.HERE / "baselines.json").read_text())
        summary, rows = sim.compare_baselines(ref, data)
        self.assertEqual(
            (len(rows), summary["available"], summary["hits"]), (25, 18, 2)
        )
        for r in rows:
            vals = np.array(data["scores"][str(r["size"])])[
                :, :, sim.ORDERS.index(r["order"])
            ]
            self.assertEqual(min(vals.mean(axis=0)), r["local"])
            self.assertGreaterEqual(r["local"] + 1e-14, vals.min(axis=1).mean())
