import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import atomflow_arrivals as arrivals


class AtomFlowArrivalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packets, cls.moves, cls.chart, cls.scale = arrivals.load()

    def test_equal_stamps_share_one_predicted_arrival(self):
        values = arrivals.fixed_arrivals([2, 3, 3, 4])
        self.assertEqual(values[1], values[2])
        self.assertEqual(values, sorted(values))

    def test_fifo_max_recurrence(self):
        starts, ends = arrivals.replay([1, 1.5], [[0, 4, 0], [0, 4, 0]], 800, 0.054)
        self.assertEqual(starts[1], ends[0])
        self.assertGreater(ends[1], starts[1])

    def test_shared_stamp_minimum_witness_satisfies_every_edge(self):
        fixed, witness, optimum, bound, rows = arrivals.solve(
            self.packets, self.moves, self.chart, self.scale
        )
        self.assertAlmostEqual(max(abs(a - b) for a, b in zip(fixed, witness)), optimum)
        self.assertAlmostEqual(witness[10], bound)
        self.assertTrue(all(r["within_1px"] for r in rows if not r["anchor"]))
        self.assertEqual(len(rows), 110)
        self.assertEqual(
            {self.packets[j]["stamp"] for j, t in enumerate(witness) if fixed[j] != t},
            {"14"},
        )
        self.assertAlmostEqual(optimum * 1000, 1.900217, places=5)
        altered = witness[:]
        altered[10] += 1e-7
        self.assertTrue(
            any(
                not r["within_1px"]
                for r in arrivals.boundaries(
                    altered, self.moves, self.chart, self.scale, "changed"
                )
            )
        )

    def test_only_stamp_fourteen_fails_fixed_interval(self):
        fixed = arrivals.fixed_arrivals([p["stamp"] for p in self.packets])
        rows = arrivals.boundaries(fixed, self.moves, self.chart, self.scale, "test")
        bad = [r for r in rows if not r["anchor"] and not r["within_1px"]]
        self.assertEqual({self.packets[r["stamp_index"]]["stamp"] for r in bad}, {"14"})
        self.assertEqual(
            {(r["series"], r["edge"]) for r in bad},
            {("generation", "end"), ("fast", "start")},
        )

    def test_actual_arrivals_pass(self):
        actual = [float(p["shown_ms"]) for p in self.packets]
        rows = arrivals.boundaries(actual, self.moves, self.chart, self.scale, "actual")
        self.assertTrue(all(r["within_1px"] for r in rows if not r["anchor"]))


if __name__ == "__main__":
    unittest.main()
