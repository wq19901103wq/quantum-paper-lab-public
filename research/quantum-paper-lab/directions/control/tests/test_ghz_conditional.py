import importlib.util, math, unittest
from pathlib import Path

s = importlib.util.spec_from_file_location(
    "ghz", Path(__file__).resolve().parents[1] / "scripts/ghz_conditional.py"
)
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)


class Tests(unittest.TestCase):
    def test_integrals(self):
        for r in m.run()["cases"].values():
            self.assertAlmostEqual(r["mass"], 1, places=11)
            self.assertAlmostEqual(r["fidelity"], r["analytic"], places=11)
            self.assertAlmostEqual(r["coherence"], r["analytic_coherence"], places=11)
            self.assertLess(r["refinement"], 1e-9)

    def test_limits(self):
        r = m.calc((1, 1, 1, 1), 0)
        self.assertAlmostEqual(r["fidelity"], 0.5)
        self.assertEqual(r["coherence"], 0)
        self.assertAlmostEqual(r["energy"], -3)
        self.assertEqual(
            m.calc((1, 1, 1, 1), n=0)["fidelity"], m.calc((0, 0, 0, 0))["fidelity"]
        )
        self.assertEqual(m.calc((0, 0, 0, 0))["sd"], 0)

    def test_order(self):
        a = m.calc((1, 1, 1, 1))
        b = m.calc((1, 1, -1, -1))
        self.assertAlmostEqual(
            a["coherence"] / b["coherence"], math.exp(-0.3 * 0.2 * 9 * 64), places=14
        )
        self.assertGreater(b["sd"], 0)
        self.assertEqual(m.run()["measurements"], 9)

    def test_bounds(self):
        with self.assertRaises(ValueError):
            m.calc((6, 1, 1, 1))
        with self.assertRaises(ValueError):
            m.calc((1, 1, 1, 1), 3)


if __name__ == "__main__":
    unittest.main()
