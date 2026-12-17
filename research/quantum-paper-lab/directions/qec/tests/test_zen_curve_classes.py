import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import zen_curve_classes as curves


class ExactCurveClassTests(unittest.TestCase):
    def test_integer_polynomial_expansion(self):
        self.assertEqual(curves._poly_by_order([1, 1]), (1, 0))
        self.assertEqual(curves._poly_by_order([0, 1]), (0, 1))
        self.assertEqual(curves._mul((1, 1), (1, -1)), (1, 0, -1))

    def test_rational_identity_uses_cross_products(self):
        self.assertTrue(curves._same_ratio(((1, 1), (0, 1)), ((2, 2), (0, 2))))
        self.assertFalse(curves._same_ratio(((1, 1), (0, 1)), ((1, 2), (0, 2))))

    def test_archive_identity_counts_and_printed_comparison(self):
        data = curves.run()
        self.assertEqual(data["archived_candidate_pairs"], 384)
        self.assertEqual(data["candidate_curve_pair_classes"], 73)
        self.assertEqual(data["largest_exact_identity_class"], 16)
        self.assertEqual(data["printed_curve_pair_matches_candidate_count"], 0)
        self.assertEqual(data["printed_combination"]["class"], 2)
        self.assertEqual(data["printed_combination"]["table"], "0x115e")
        self.assertEqual(
            len(data["printed_combination"]["point_comparison"][0]["rows"]), 20
        )

    def test_cli_emits_complete_lf_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "metrics.json"
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(ROOT / "scripts/zen_curve_classes.py"),
                    "--output",
                    str(out),
                ],
                cwd=ROOT,
                check=True,
            )
            raw = out.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r\n", raw)
            rows = list(csv.DictReader(raw.decode().splitlines()))
            self.assertEqual(len(rows), 384)
            self.assertEqual(
                json.loads(out.read_text())["archived_candidate_pairs"], 384
            )


if __name__ == "__main__":
    unittest.main()
