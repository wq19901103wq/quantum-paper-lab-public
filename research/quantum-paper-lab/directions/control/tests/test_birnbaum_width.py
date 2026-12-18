import csv, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from birnbaum_width import collapse, crossings, peak_metrics, HALF_WIDTH, SOURCE


class WidthTests(unittest.TestCase):
    def test_duplicate_mean_spread_count(self):
        self.assertEqual(
            collapse([(1, 2), (0, 0), (1, 4)]),
            [(0.0, 0.0, 0.0, 0.0, 1), (1.0, 3.0, 2.0, 4.0, 2)],
        )

    def test_interpolated_crossings_and_boundary(self):
        p = collapse([(0, 0), (1, 2), (2, 4), (3, 2), (4, 0)])
        self.assertEqual(crossings(p, 2, 2), (1, 3))
        self.assertEqual(max(q[1] for q in p), 4)

    def test_peak_spacing_and_order(self):
        p = [(-3, 0), (-2, 2), (-1, 0), (1, 0), (2, 3), (3, 0)]
        self.assertEqual(collapse(p[::-1]), collapse(p))
        self.assertEqual(HALF_WIDTH, 4.17899 / (2 * 5302.13))

    def test_real_input_and_reversal(self):
        with SOURCE.open(encoding="utf-8", newline="") as f:
            r = [
                dict(
                    x=float(q["x"]),
                    paper=float(q["paper"]),
                    computed=float(q["computed"]),
                )
                for q in csv.DictReader(f)
                if q["quantity"] == "T"
            ]
        self.assertEqual(len(r), 344)
        result = peak_metrics(r)
        self.assertEqual(result, peak_metrics(r[::-1]))
        self.assertEqual(result["unique_x"], 330)
        self.assertAlmostEqual(result["paper_peak_spacing"], 2.0030392417826484)
        self.assertEqual(result["paper_peak_spacing"], result["model_peak_spacing"])
        for peak in result["peaks"]:
            delta = peak["model_minus_reading"]
            self.assertEqual(abs(delta["height"]) > HALF_WIDTH, peak["side"] == "left")
            self.assertEqual(delta["peak_x"], 0)
            witness = peak["width_only_witness"]
            self.assertLessEqual(abs(witness["shift"]), HALF_WIDTH)
            self.assertAlmostEqual(
                witness["right"] - witness["left"],
                peak["model_fixed_reference"]["fwhm"],
                delta=1e-14,
            )
            lo, hi = peak["vertical_error_necessary_bound"]["fwhm_necessary_bound"]
            self.assertLessEqual(lo, witness["width"])
            self.assertLessEqual(witness["width"], hi)


if __name__ == "__main__":
    unittest.main()
