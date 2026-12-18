import importlib.util, unittest
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "scripts" / "fern_steane_joint.py"
s = importlib.util.spec_from_file_location("joint", p)
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)


class TestJoint(unittest.TestCase):
    def test_identity(self):
        r = m.combine([[1, 0, 0, 0]] * 7)
        self.assertAlmostEqual(r[0], 1)
        self.assertAlmostEqual(sum(r), 1)

    def test_asymmetric(self):
        rows = [
            [0.7, 0.1, 0.15, 0.05],
            [0.6, 0.2, 0.1, 0.1],
            [0.8, 0.05, 0.1, 0.05],
            [0.55, 0.15, 0.2, 0.1],
            [0.65, 0.1, 0.05, 0.2],
            [0.75, 0.05, 0.15, 0.05],
            [0.5, 0.2, 0.2, 0.1],
        ]
        r = m.combine(rows)
        self.assertAlmostEqual(sum(r), 1, places=13)
        self.assertTrue(all(x >= 0 for x in r))

    def test_exact_logical_order(self):
        A = [62795200, 207040, 207040, 207040]
        B = [4962496, 1140160, 124096, 124096]
        C = [4962496, 124096, 1140160, 124096]
        D = [4962496, 124096, 124096, 1140160]
        E = [511168, 511168, 172480, 511168]
        self.assertEqual(sum(A) + 21 * sum(B) + 42 * sum(E), 16**7)
        for r, e in zip(
            m.combine([A, B, C, D, E, A, B]),
            [0.94730598273, 0.05037163173, 0.00069114446, 0.00163124108],
        ):
            self.assertAlmostEqual(r, e, places=10)

    def test_archived_batches(self):
        import json

        path = p.parents[1] / "results/fern-steane-joint-20261218/batches.json"
        data = json.loads(path.read_text())
        rec = [m.analyze(l, data[str(l)]) for l in m.CONFIG]
        for r in rec[:2]:
            self.assertTrue(r["regression_ok"])
        self.assertTrue(all(r["precision_pass"] for r in rec[2:]))
        self.assertEqual([r["level"] for r in rec[2:] if r["passed"]], [5, 6, 7])
        self.assertTrue(all(r["next_digit_intersects"] for r in rec[2:]))
        self.assertEqual(sum(r["next_digit_point"] for r in rec[2:]), 2)
        for r in rec:
            self.assertEqual(r["physical_positions_per_tree"], 7 ** r["level"])
            self.assertTrue(all(abs(t["mean_weight"] - 1) < 0.001 for t in r["grid"]))

    def test_unbracketed_retains_residuals(self):
        r = m.analyze(
            3, dict(groups=2, per_group=1, grid=[0.06, 0.07], sums=[[0.1, 1, 1]] * 4)
        )
        self.assertIsNone(r["estimate_percent"])
        self.assertFalse(r["passed"])
        self.assertEqual(len(r["grid"]), 2)

    def test_cpp_grid_and_second_level(self):
        import tempfile, shutil, os

        if not shutil.which(os.environ.get("CXX", "c++")):
            self.skipTest("C++17 unavailable")
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "joint"
            m.compile_engine(exe)
            m.regression(exe)
            for l in (3, 5):
                ps = m.CONFIG[l][-1]
                conf = (2, 17, 74, ps)
                raw = m.sample(exe, l, conf, 2)
                a = m.parse(raw, conf)
                flipped = (*conf[:3], ps[::-1])
                b = m.parse(m.sample(exe, l, flipped, 1), flipped)
                for start in (0, len(ps)):
                    self.assertEqual(
                        a["sums"][start : start + len(ps)],
                        list(reversed(b["sums"][start : start + len(ps)])),
                    )
                    self.assertEqual(a["sums"][start + len(ps) // 2][1:], [17.0, 17.0])


if __name__ == "__main__":
    unittest.main()
