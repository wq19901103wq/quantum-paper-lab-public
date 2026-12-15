"""Tests for the Fock-state split/loss/threshold model (scripts/duan_split.py)."""

import csv
import itertools
import json
import sys
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import duan_split as ds  # noqa: E402


def brute_sector(k, m, eta):
    eta = F(eta)
    out = [F(0)] * (min(k, m) + 1)
    choices = range(-1, m)
    for seq in itertools.product(choices, repeat=k):
        pr, occ = F(1), set()
        for x in seq:
            pr *= (1 - eta) if x == -1 else eta / m
            if x >= 0:
                occ.add(x)
        out[len(occ)] += pr
    return out


class SectorRecursionTest(unittest.TestCase):
    def test_matches_direct_photon_enumeration(self):
        for k in range(4):
            for m in range(1, 4):
                for eta in ("0.3", "0.5", "1"):
                    self.assertEqual(ds.sector(k, m, eta), brute_sector(k, m, eta))

    def test_no_loss_collision_probability(self):
        for k, m in [(1, 3), (2, 3), (3, 3), (5, 10)]:
            fs = ds.sector(k, m, "1")
            self.assertEqual(float(fs[k]), float(F(ds.falling(m, k), m**k)))
            self.assertAlmostEqual(sum(float(x) for x in fs), 1.0, places=15)

    def test_small_threshold_collision_full_matrix(self):
        p = ds.joint(2, 1, "1", ds.binomial_prior(2))
        expected = [[F(0), F(1, 4), F(0)], [F(1, 4), F(1, 2), F(0)], [F(0), F(0), F(0)]]
        self.assertEqual(p, expected)
        self.assertEqual(sum(sum(r) for r in p), 1)


class FullJointDistributionTest(unittest.TestCase):
    def test_normalization_symmetry_and_marginals(self):
        for n, m, eta in [(2, 2, "0.5"), (3, 3, "0.4"), (4, 2, "0.7")]:
            fs = ds.sectors(n, m, eta)
            for prior in (ds.binomial_prior(n), ds.uniform_prior(n)):
                p = ds.joint(n, m, eta, prior, fs)
                self.assertEqual(sum(sum(r) for r in p), 1)
                for i in range(n + 1):
                    for j in range(n + 1):
                        self.assertEqual(p[i][j], p[j][i])
                        if i + j > n:
                            self.assertEqual(p[i][j], 0)
                row = [sum(p[i]) for i in range(n + 1)]
                direct = [
                    sum(
                        prior[k] * (fs[k][i] if i < len(fs[k]) else 0)
                        for k in range(n + 1)
                    )
                    for i in range(n + 1)
                ]
                self.assertEqual(row, direct)

    def test_total_click_marginal_and_all_lost_point(self):
        n, m, eta = 3, 3, "0.4"
        for prior in (ds.binomial_prior(n), ds.uniform_prior(n)):
            s = ds.summarize(n, m, eta, prior)
            self.assertAlmostEqual(sum(s["total_clicks"]), 1.0, places=14)
            self.assertAlmostEqual(
                s["total_clicks"][0], float((1 - F(eta)) ** n), places=14
            )


class ExampleAndInversionTest(unittest.TestCase):
    def test_q_weight_and_binomial_prior(self):
        for n, m, eta, *_ in ds.EXAMPLES:
            b, q = ds.binomial_prior(n), ds.q_weights(n, m, eta)
            fs = ds.sectors(n, m, eta)
            p = ds.joint(n, m, eta, b, fs)
            for k in range(n + 1):
                self.assertEqual(p[k][n - k], b[k] * q[k])
            sb = ds.summarize(n, m, eta, b, fs)
            self.assertAlmostEqual(
                sb["n_click_total"], float(ds.paper_total(n, m, eta)), places=15
            )
            self.assertGreater(sb["conditional_max_delta_binomial"], 1e-10)
            su = ds.summarize(n, m, eta, ds.uniform_prior(n), fs)
            self.assertAlmostEqual(
                su["n_click_total"], float(sum(q) / (n + 1)), places=15
            )
            self.assertGreater(su["conditional_max_delta_binomial"], 1e-10)

    def test_inversion_exact_relations(self):
        for n, m, eta, *_ in ds.EXAMPLES:
            b, q = ds.binomial_prior(n), ds.q_weights(n, m, eta)
            inv = ds.invert(n, m, eta)
            raw_sum = sum(b[k] / q[k] for k in range(n + 1)) * ds.paper_total(n, m, eta)
            s = 1 / sum(b[k] / q[k] for k in range(n + 1))
            self.assertAlmostEqual(inv["required_p_sum"], float(raw_sum), places=15)
            self.assertGreater(inv["required_p_sum"], 1.0)
            self.assertFalse(inv["required_p_normalized"])
            self.assertLess(s, ds.paper_total(n, m, eta))
            self.assertAlmostEqual(inv["p_succ_unique"], float(s), places=15)
            en = s * (1 - F(2, 2**n))
            self.assertAlmostEqual(inv["en_unique"], float(en), places=15)
            self.assertAlmostEqual(inv["mean_trials_unique"], float(1 / en), places=12)
            self.assertEqual(inv["p_sum_error"], 0.0)
            self.assertEqual(inv["conditional_error"], 0.0)
            self.assertAlmostEqual(sum(inv["p_prior"]), 1.0, places=14)

    def test_paper_text_tolerance_outcomes(self):
        metrics = ds.build_metrics()
        by_n = {ex["n"]: ex for ex in metrics["examples"]}
        self.assertFalse(
            by_n[5]["paper_comparisons"]["normalised_inversion"]["p_en"]["within_tol"]
        )
        self.assertFalse(
            by_n[5]["paper_comparisons"]["normalised_inversion"]["mean_trials"][
                "within_tol"
            ]
        )
        self.assertTrue(
            by_n[10]["paper_comparisons"]["normalised_inversion"]["p_en"]["within_tol"]
        )
        self.assertFalse(
            by_n[10]["paper_comparisons"]["normalised_inversion"]["mean_trials"][
                "within_tol"
            ]
        )
        self.assertFalse(
            by_n[5]["paper_comparisons"]["original_formula"]["p_en"]["within_tol"]
        )
        self.assertTrue(
            by_n[10]["paper_comparisons"]["original_formula"]["p_en"]["within_tol"]
        )

    def test_metrics_and_output_files(self):
        metrics = ds.build_metrics()
        self.assertFalse(metrics["paper_reproduced"])
        self.assertTrue(all(metrics["checks"].values()))
        for key in ("binomial", "uniform_symmetric_collective_example"):
            mat = metrics["small_case"]["priors"][key]["joint_probabilities"]
            self.assertEqual(len(mat), 3)
            self.assertAlmostEqual(sum(map(sum, mat)), 1.0, places=14)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "new" / "metrics.json"
            ds.write_output(out, metrics)
            loaded = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(loaded, metrics)
            with out.with_name("comparison.csv").open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(list(rows[0]), ds.FIELDS)
            self.assertGreater(len(rows), 20)
            self.assertTrue(any(r["section"] == "inversion" for r in rows))


if __name__ == "__main__":
    unittest.main()
