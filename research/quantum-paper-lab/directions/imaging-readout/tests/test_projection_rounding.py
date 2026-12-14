import importlib.util, json, math, unittest
from pathlib import Path

p = Path(__file__).resolve().parents[1]
s = importlib.util.spec_from_file_location(
    "rounding", p / "scripts/projection_rounding.py"
)
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)


class ProjectionTests(unittest.TestCase):
    def test_vector(self):
        x = (3.0, 4.0)
        h = (2.5, 7.5)
        a = 1.125
        n = math.hypot(*x)
        norm = lambda b: math.hypot(*(hi - b * xi for hi, xi in zip(h, x))) / (b * n)
        r = m.solve(norm(1), norm(a), a)
        self.assertAlmostEqual(r["d"], 0.5)
        self.assertAlmostEqual(r["q"], 0.5)
        self.assertAlmostEqual(r["best_removed"], 0.5)
        self.assertAlmostEqual(r["archive_removed"], 1 - (a * norm(a) / norm(1)) ** 2)
        self.assertAlmostEqual(r["back_e"], norm(1))
        self.assertAlmostEqual(r["back_f"], norm(a))

    def test_invalid(self):
        for v in (
            (0.1, 0.1, 1),
            (0.1, 0.1, 1 + 1e-13),
            (0.01, 0.01, 2),
            (-1, 1, 2),
            (math.nan, 1, 2),
            (".2499999999999999", 0, 1.25),
        ):
            with self.assertRaises(ValueError):
                m.solve(*v)
        self.assertEqual(m.solve(0.25, 0, 1.25)["q"], 0)

    def test_archive(self):
        d = json.loads(m.SOURCE.read_text())
        r = m.analyze(d)
        self.assertEqual(
            (r["input_records"], r["unique_inputs"], r["unique_sites"]), (8, 7, 5372)
        )
        self.assertEqual(
            [v["case"] for v in r["records"] if v["archive_removed"] < 0], ["16x16"]
        )
        d["records"][-2]["sites"] = 1
        with self.assertRaises(ValueError):
            m.analyze(d)


if __name__ == "__main__":
    unittest.main()
