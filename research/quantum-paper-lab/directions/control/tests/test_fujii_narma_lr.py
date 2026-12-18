"""Regression checks for the offline Fujii NARMA LR index diagnostic."""

import csv
import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "fujii_narma_lr.py"
spec = importlib.util.spec_from_file_location("fujii_narma_lr", SCRIPT)
fn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fn)


class Tests(unittest.TestCase):
    def test_signal_array_physical_k_mapping(self):
        origin = 0
        samples = [fn.signal(origin + i) for i in range(2)]
        self.assertEqual(samples[0], fn.signal(0))
        self.assertEqual(samples[1], fn.signal(1))
        self.assertAlmostEqual(samples[0], 0.1, places=15)

    def test_k0_timestamp_and_zero_history_first_step(self):
        # At origin k=0, array i maps to s_i. The recurrence bootstrap q=0
        # uses zero history, giving y[1] = 0.1 before the first input.
        samples = [fn.signal(i) for i in range(3)]
        for order, equation in ((2, 17), (5, 18)):
            y = fn.targets(samples, order, equation)
            self.assertEqual(y[0], 0.0)
            self.assertAlmostEqual(y[1], 0.1, places=15)
        # The physical input s_0 first contributes on the next transition.
        y2 = fn.targets(samples, 2, 17)
        self.assertAlmostEqual(
            y2[2], 0.4 * 0.1 + 0.6 * samples[0] ** 3 + 0.1, places=15
        )

    def test_archived_k1_prediction_matches_csv_values_deltas_and_passes(self):
        with fn.ARCHIVE.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        archived = {r["task"]: r for r in rows if r["readout"] == "LR"}
        self.assertEqual(set(archived), {name for name, *_ in fn.TASKS})
        v = next(
            v
            for v in fn.run()["variants"]
            if v["signal_origin_k"] == 1 and v["alignment"] == "预测 y_(k+1)"
        )
        for cell in v["cells"]:
            old = archived[cell["task"]]
            old_value = float(old["local_nmse"])
            paper = float(old["paper_nmse"])
            limit = float(old["limit"])
            delta = cell["nmse"] - paper
            self.assertAlmostEqual(cell["nmse"], old_value, delta=2e-15)
            self.assertAlmostEqual(cell["delta"], float(old["delta"]), delta=2e-15)
            self.assertEqual(cell["within_tolerance"], abs(delta) <= limit)
            self.assertEqual(cell["within_tolerance"], old["within_limit"] == "True")
        self.assertEqual(
            v["common_pass_count"],
            sum(r["within_limit"] == "True" for r in archived.values()),
        )

    def test_zero_intercepted_linear_fit(self):
        x = list(map(float, range(5000)))
        y = [3.25 - 2.5 * q for q in x]
        self.assertLess(fn.ols_nmse(x, y), 1e-25)

    def test_four_shared_conventions_and_preserved_archive_sequence(self):
        variants = fn.run()["variants"]
        self.assertEqual(
            [(v["signal_origin_k"], v["alignment"]) for v in variants],
            [
                (1, "同步 y_k"),
                (1, "预测 y_(k+1)"),
                (0, "同步 y_k"),
                (0, "预测 y_(k+1)"),
            ],
        )
        self.assertTrue(all(len(v["cells"]) == 5 for v in variants))
        self.assertEqual([v["signal_origin_k"] for v in variants[:2]], [1, 1])


if __name__ == "__main__":
    unittest.main()
