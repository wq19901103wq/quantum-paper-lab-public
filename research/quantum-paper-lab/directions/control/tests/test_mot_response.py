"""Response signs, paired accumulation and full-domain timing constraints."""
import copy
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import mot_response as mr
from test_mot_trajectories import synthetic_traces, write_synthetic_npz, write_paper_csv
from mot_trajectories import EXPECTED_COLUMNS, CONDITIONS


def fixture():
    traces = synthetic_traces(200)
    return {"traces": traces, "seeds": list(range(200)),
            "conditions": list(CONDITIONS), "columns": EXPECTED_COLUMNS}


def paper():
    return {**{c: [16/mr.G]*23+[50/mr.G]*2 for c in CONDITIONS},
            "initial_optimum": 2.554, "shifted_optimum": 3.378}


class ResponseTests(unittest.TestCase):
    def test_no_compensation_nine_step_sum(self):
        m = mr.analyze(fixture(), paper())
        self.assertEqual(m["cumulative_15_to_23"]["local_signed_MHz_step"]["mean"], 45)
        for row in m["per_step"][14:]:
            self.assertEqual(row["local_compensation_fraction"], 0)
            self.assertEqual(row["local_residual_MHz"], 5)
        self.assertEqual(m["per_step"][13]["local_residual_MHz"], 0)
        self.assertEqual(m["per_step"][22]["local_cumulative_15_to_min_step_23_MHz_step"], 45)
        self.assertEqual(m["per_step"][24]["local_cumulative_15_to_min_step_23_MHz_step"], 45)

    def test_ideal_response_and_paired_sd(self):
        data = fixture()
        for seed, ep in enumerate(data["traces"][1]):
            for row in ep[15:]:
                row[2] -= 4 if seed < 100 else 6
                row[4] = row[2]+row[3]
        m = mr.analyze(data, paper())
        self.assertAlmostEqual(m["per_step"][15]["local_compensation_fraction"], 1)
        self.assertEqual(m["per_step"][15]["local_residual_MHz"], 0)
        self.assertAlmostEqual(m["cumulative_15_to_23"]["local_signed_MHz_step"]["mean"], 5)
        self.assertGreater(m["cumulative_15_to_23"]["local_signed_MHz_step"]["sd"], 8)

    def test_invalid_pair_and_nonfinite_rejected(self):
        for kind in ("pair", "nan", "count"):
            data = fixture()
            if kind == "pair":
                data["traces"][1][0][0][2] -= 1
            elif kind == "nan":
                data["traces"][0][0][20][5] = float("nan")
            else:
                data["traces"][0].pop()
            with self.assertRaises(ValueError):
                mr.analyze(data, paper())

    def test_shift_keeps_all_common_and_no_endpoint_upgrade(self):
        local = {c: list(range(25)) for c in CONDITIONS}
        p = {c: [-1]+list(range(24)) for c in CONDITIONS}
        shifted = mr.timing_comparison(local, p, 1)
        self.assertEqual(len(shifted["points"]), 48)
        self.assertEqual(shifted["missing_paper_steps_per_condition"], [1])
        self.assertEqual(shifted["first14"]["count"], 26)
        self.assertEqual(shifted["step24"]["count"], 2)
        self.assertEqual(shifted["step25"]["count"], 2)
        self.assertTrue(shifted["all_common"]["all_within_tolerance"])
        self.assertFalse(shifted["full_25_step_match"])
        early = mr.timing_comparison(local, p, -1)
        self.assertIsNone(early["step25"])
        self.assertEqual(early["missing_paper_steps_per_condition"], [25])

    def test_cli_lf_and_determinism(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            npz, pc = d/"input.npz", d/"paper.csv"
            write_synthetic_npz(npz, fixture()["traces"], 200)
            write_paper_csv(pc)
            out = d/"metrics.json"
            args = [str(npz), str(pc), "--output", str(out)]
            self.assertEqual(mr.main(args), 0)
            before = (out.read_bytes(), (d/"comparison.csv").read_bytes())
            mr.main(args)
            self.assertEqual(before, (out.read_bytes(), (d/"comparison.csv").read_bytes()))
            self.assertNotIn(b"\r", before[1])
            self.assertNotIn(str(d), before[0].decode())
            metrics = json.loads(before[0])
            self.assertEqual(metrics["primary"]["no_shift"]["count"], 25)
            with (d/"comparison.csv").open() as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), 25)


if __name__ == "__main__":
    unittest.main()
