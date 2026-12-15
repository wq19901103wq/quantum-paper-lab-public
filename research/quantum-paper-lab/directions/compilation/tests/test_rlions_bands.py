import gzip
import importlib.util
import json
from pathlib import Path
import random
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/rlions_bands.py"
spec = importlib.util.spec_from_file_location("rlions_bands", SCRIPT)
bands = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bands)


class BandsTests(unittest.TestCase):
    def test_percentile_linear(self):
        self.assertAlmostEqual(bands.percentile([0, 10, 20, 30], .025), .75)
        self.assertEqual(bands.percentile([0, 10], 1), 10)

    def test_bootstrap_explicit_resampling(self):
        values = [1., 4., 13.]
        rng = random.Random("example")
        draws = sorted(sum(values[rng.randrange(3)] for _ in range(3)) / 3
                       for _ in range(1000))
        expected = (draws[24] + .975 * (draws[25] - draws[24]),
                    draws[974] + .025 * (draws[975] - draws[974]))
        actual = bands.bootstrap(values, "example")
        for a, b in zip(actual, expected):
            self.assertAlmostEqual(a, b)
        self.assertEqual(actual, bands.bootstrap(values, "example"))

    def fixture(self, directory, mutate=None):
        source = Path(directory) / "cases.gz"
        reference = Path(directory) / "reference.json"
        header = {f: {m: [1.] * 12 for m in methods}
                  for f, methods in bands.METHODS.items()}
        cases = [dict(name=f"{n}_{i}", ions=n, heuristic=1 if i < 50 else 3,
                      ops=1 if i < 50 else 3,
                      runs={m: [2, "invalid actions deliberately ignored"]
                            for m in ("x", "q", "q3", "linear")})
                 for n in bands.SIZES for i in range(100)]
        if mutate:
            mutate(cases)
        with gzip.open(source, "wt", encoding="utf-8") as out:
            out.write(json.dumps(header) + "\n")
            for case in cases:
                out.write(json.dumps(case) + "\n")
        refs = {f: {m: [[1., 1.]] * 12 for m in methods}
                for f, methods in bands.METHODS.items()}
        refs["6"]["x"][9] = [None, 1.]
        reference.write_text(json.dumps(refs), encoding="utf-8")
        return source, reference

    def test_fixed_denominator_and_missing_reference(self):
        with tempfile.TemporaryDirectory() as directory:
            source, reference = self.fixture(directory)
            metrics, rows = bands.analyze(source, reference)
        # mean(duration)/mean(ops) = 1; mean(duration/ops) would be 4/3.
        self.assertEqual(rows[24]["local_mean"], 1)
        self.assertEqual(rows[24]["local_lower"], 1)
        missing = next(r for r in rows if r["figure"] == "6"
                       and r["method"] == "x" and r["ions"] == 42)
        self.assertIsNone(missing["passed_lower"])
        self.assertIsNone(missing["difference_lower"])
        self.assertFalse(metrics["complete_bands_match"])
        self.assertFalse(metrics["all_available_passed"])  # heuristic reference has zero width
        # Heuristic variance is retained despite normalized mean 1.
        heuristic = next(r for r in rows if r["method"] == "heuristic")
        self.assertLess(heuristic["local_lower"], 1)
        self.assertGreater(heuristic["local_upper"], 1)

    def test_no_filtering_or_missing_cases(self):
        mutations = (lambda cases: cases.pop(),
                     lambda cases: cases[0]["runs"]["x"].__setitem__(0, None),
                     lambda cases: cases[0]["runs"]["q"].__setitem__(0, float("nan")),
                     lambda cases: cases[0].__setitem__("name", cases[1]["name"]))
        for mutate in mutations:
            with self.subTest(mutate=mutate), tempfile.TemporaryDirectory() as directory:
                source, _ = self.fixture(directory, mutate)
                with self.assertRaises(ValueError):
                    bands.load_samples(source)


if __name__ == "__main__":
    unittest.main()
