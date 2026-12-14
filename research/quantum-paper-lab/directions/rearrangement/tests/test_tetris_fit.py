import importlib.util, unittest
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "scripts/tetris_fit.py"
s = importlib.util.spec_from_file_location("fit", p)
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)


class FitTest(unittest.TestCase):
    def test_fit(self):
        x = [1, 2, 4, 8, 16]
        y = [3 + 7 * (t / 16) ** 1.3 for t in x]
        p = m.fit(x, y)
        self.assertAlmostEqual(p["b"], 1.3, places=6)
        self.assertLess(p["sse"], 1e-15)

    def test_signs(self):
        x = [1, 2, 3, 4]
        self.assertEqual(
            m.diagnose(x, [1, -1, 1, -1], 1)["status"], "stationary_feasible"
        )
        self.assertEqual(m.diagnose(x, [1, 1, -1, -1], 1)["status"], "excluded")
        self.assertEqual(m.diagnose(x, [1, 0.01, 1, -1], 1, 0.05)["status"], "unknown")

    def test_moments(self):
        x = [1, 2, 4, 8]
        r = [-8, 16, -10, 2]
        self.assertTrue(all(abs(v) < 1e-12 for v in m.moments(x, r, 1, [1] * 4)))


if __name__ == "__main__":
    unittest.main()
