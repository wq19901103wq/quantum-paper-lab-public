import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import atomflow_pacing as pacing


class AtomFlowPacingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packet_rows, cls.moves, cls.chart, cls.scale = pacing.load()

    def test_stamp_formula_uses_first_packet_as_anchor(self):
        stamps = [int(row["stamp"]) for row in self.packet_rows]
        arrivals = [pacing.T0 + (stamp - 2) * pacing.DELTA for stamp in stamps]
        self.assertEqual(arrivals[0], 4.222)
        self.assertAlmostEqual(arrivals[1], 4.9965)
        self.assertEqual(arrivals[0], pacing.T0)

    def test_fifo_obeys_service_and_arrival_constraints(self):
        arrivals = [4.0, 4.5, 5.0]
        starts, finishes = pacing.replay(arrivals, [1000, 1000, 1000], 200, 1)
        self.assertEqual(starts, [4.0, 5.2, 6.4])
        self.assertEqual(finishes, [5.2, 6.4, 7.6000000000000005])

    def test_main_has_110_boundaries_and_excludes_anchor_from_score(self):
        rows = pacing.evaluate(self.packet_rows, self.moves, self.chart, self.scale,
                               pacing.T0, pacing.DELTA, "test")
        self.assertEqual(len(rows), 110)
        self.assertEqual(sum(row["anchor"] for row in rows), 1)
        groups = pacing.summarize(rows, self.scale)
        self.assertEqual(groups["generation"]["scored_boundaries"], 21)
        self.assertEqual(groups["slow"]["scored_boundaries"], 44)
        self.assertEqual(groups["fast"]["scored_boundaries"], 44)
        self.assertEqual([groups[k]["within_1px"] for k in ("generation","slow","fast")], [20,44,43])

    def test_rounding_uncertainty_is_checked_as_one_parameter_box(self):
        result = pacing.uncertainty(self.packet_rows, self.moves, self.chart, self.scale)
        self.assertFalse(result["all_boundaries_common_fit_possible"])
        self.assertEqual([(r["series"],r["move"],r["edge"]) for r in result["excluding_boundaries"]],
                         [("generation",11,"end"),("fast",11,"start")])
        r=result["first_excluding_boundary"]
        self.assertGreater(r["reachable_ms"][0],r["figure_ms"]+r["tolerance_ms"])

    def test_actual_baseline_uses_each_saved_shown_time(self):
        arrivals = [float(row["shown_ms"]) for row in self.packet_rows]
        rows = pacing.evaluate(self.packet_rows, self.moves, self.chart, self.scale,
                               0, 0, "actual", arrivals)
        generated = [row for row in rows if row["series"] == "generation"]
        self.assertAlmostEqual(generated[-1]["predicted_ms"], arrivals[-1])
        self.assertTrue(all(r["within_1px"] for r in rows))


if __name__ == "__main__":
    unittest.main()
