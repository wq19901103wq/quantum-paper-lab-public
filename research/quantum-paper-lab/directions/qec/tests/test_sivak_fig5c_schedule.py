import csv
from pathlib import Path
import sys
import unittest

QEC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QEC / "scripts"))
import sivak_fig5c_schedule as timing


class ScheduleTest(unittest.TestCase):
    def test_nonuniform_quadratic(self):
        for h in (1, 10, 200, 490):
            x = [3*t*t - 2*t + 7 for t in (-10, 0, h)]
            self.assertEqual(timing.last_pair(x, h), (200, 200-600*h))

    def test_input_order(self):
        with timing.SOURCE.open() as f:
            rows = list(csv.DictReader(f))[:21]
        with self.assertRaises(ValueError):
            timing.inspect_trace(rows[1:])

    def test_plot_constraints(self):
        rows = timing.tables()["schedule.csv"]
        self.assertEqual(len(rows), 14)
        self.assertEqual(sum(r["markers"] for r in rows), 445)
        for row in rows:
            self.assertAlmostEqual(row["implied_initial_step"], 10, delta=.001)
            gaps = [int(h) for h in row["compatible_steps"].split()]
            if (row["P"], row["d"]) == (10, 11):
                self.assertEqual(gaps, list(range(180, 229)))
                self.assertGreater(row["last_pair_error_h10"], .008)
                self.assertLess(row["last_pair_error_h200"], 1e-5)
            else:
                self.assertEqual(gaps, [10])

    def test_archived_tables(self):
        for name, rows in timing.tables().items():
            with (QEC/"references/sivak-fig5c"/name).open() as f:
                self.assertEqual(list(csv.DictReader(f)),
                                 [{k: str(v) for k, v in r.items()} for r in rows])
