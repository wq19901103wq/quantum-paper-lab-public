"""Tests for the BDSW (quant-ph/9604024) Sec. 3.2 hashing reproduction."""
from decimal import Decimal, localcontext
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from bdsw_hashing import (COMBINED_REF, bx_rotate, composite, d0_formula,
                          entropy, hashing_threshold, hashing_yield,
                          recurrence_full, recurrence_identity, werner_bell, werner_example)


class BDSWHashingTest(unittest.TestCase):
    def test_werner_preparation_cost(self):
        case = werner_example()
        self.assertEqual(case["direct_cost"]["actual"], 0.5)
        # The printed approximation falls outside its half-unit interval.
        comparison = case["formation"]
        self.assertEqual((comparison["paper"], comparison["tolerance"]), (0.117, 0.0005))
        self.assertFalse(comparison["matches"])
        self.assertGreater(comparison["delta"], 0.0005)
        self.assertAlmostEqual(comparison["actual"], 0.1176188737709178, places=14)
        for key, size in (("eq30_eight_states", 8), ("local_four_states", 4)):
            result = case[key]
            self.assertEqual(len(result["costs"]), size)
            self.assertLessEqual(result["max_matrix_error"], 1e-12)
            for cost in result["costs"]:
                self.assertAlmostEqual(cost, case["formation"]["actual"], delta=1e-12)

    def test_werner_distillation_bound(self):
        case = werner_example()
        self.assertEqual(case["DH"], 0)
        self.assertGreater(case["DM"]["rate"], 0.00457)
        self.assertAlmostEqual(case["eq48"]["DM_margin"], case["DM"]["rate"] - 0.00457)
        for method in ("DM", "DR"):
            rate = case[method]
            self.assertEqual(rate["rounds"], rate["density_rounds"])
            self.assertAlmostEqual(rate["rate"], rate["density_rate"], delta=1e-12)

    def test_small_margin_at_high_precision(self):
        # Propagate integer Bell weights and postpone normalization.
        case = werner_example()
        with localcontext() as ctx:
            ctx.prec = 60
            def bits(probs):
                return -sum(p * p.ln() for p in probs) / Decimal(2).ln()

            r = (4 + Decimal(15).sqrt()) / 8
            cost = bits((r, 1-r))
            self.assertGreater(cost, Decimal("0.1175"))
            self.assertAlmostEqual(float(cost), case["formation"]["actual"], places=14)
            weights = (5, 1, 1, 1)
            remaining = Decimal(1)
            self.assertEqual(case["DM"]["rounds"], 4)
            for _ in range(4):
                a, b, c, d = weights
                total = sum(weights)
                weights = (a*a+d*d, 2*a*d, b*b+c*c, 2*b*c)
                remaining *= Decimal(sum(weights)) / (2 * total**2)
            rate = remaining * (1 - bits(Decimal(w)/sum(weights) for w in weights))
            self.assertGreater(rate, Decimal("0.00457"))
            self.assertAlmostEqual(float(rate), case["DM"]["rate"], places=15)

    def test_entropy_at_known_points(self):
        self.assertAlmostEqual(entropy(werner_bell(0.9)), 0.62749184, places=6)
        self.assertAlmostEqual(hashing_yield(0.9), 0.37250816, places=6)
        self.assertEqual(hashing_yield(0.6), 0.0)

    def test_d0_formula_identity(self):
        for f in (0.6, 0.7, 0.8, 0.9, 0.95, 0.99):
            self.assertAlmostEqual(d0_formula(f), 1.0 - entropy(werner_bell(f)),
                                   places=9, msg=f"F={f}")

    def test_threshold(self):
        thr = hashing_threshold()
        self.assertTrue(0.8106 < thr < 0.8108)
        self.assertLessEqual(abs(thr - 0.8107), 5e-5)
        self.assertEqual(hashing_yield(thr - 1e-8), 0.0)
        self.assertGreater(hashing_yield(thr + 1e-8), 0.0)

    def test_full_recurrence_matches_companion(self):
        # Plain (pre-Bx) spectrum at F=3/4: derivation from CHANGE->BXOR->
        # keep{00,11}->CHANGE gives (a^2+d^2, 2bc, b^2+c^2, 2ad)/keep, i.e.
        # (41,1,1,9)/52; the companion archives the Bx-rotated (41,9,1,1)/52.
        keep, plain = recurrence_full(werner_bell(0.75))
        self.assertAlmostEqual(keep, 13.0 / 18.0, places=12)
        for got, want in zip(plain, (41.0, 1.0, 1.0, 9.0)):
            self.assertAlmostEqual(got, want / 52.0, places=12)

    def test_improved_rule_is_bx_rotation(self):
        # The improved round adds the deterministic Bx, which swaps PHIP/PSIP.
        keep_plain, plain = recurrence_full(werner_bell(0.75))
        keep_imp, improved = recurrence_full(werner_bell(0.75), improved=True)
        self.assertEqual(keep_plain, keep_imp)
        self.assertEqual(improved, bx_rotate(plain))
        self.assertEqual(improved[0], plain[0])     # SINGLET fixed
        self.assertEqual(improved[2], plain[2])     # PHIM fixed
        self.assertEqual(improved[1], plain[3])     # PHIP <-> PSIP swapped
        self.assertEqual(improved[3], plain[1])
        # The improved rule reproduces the companion bbpssw modified spectrum.
        for got, want in zip(improved, (41.0, 9.0, 1.0, 1.0)):
            self.assertAlmostEqual(got, want / 52.0, places=12)

    def test_standard_recurrence_identity(self):
        for f in (0.5, 0.6, 0.75, 0.8, 0.9):
            keep, fp = recurrence_identity(f)
            keep2, state = recurrence_full(werner_bell(f))
            self.assertAlmostEqual(keep, keep2, places=12, msg=f"F={f}")
            self.assertAlmostEqual(fp, state[0], places=12, msg=f"F={f}")
        keep, fp = recurrence_identity(0.5)
        self.assertAlmostEqual(keep, 5.0 / 9.0, places=12)
        self.assertAlmostEqual(fp, 0.5, places=12)

    def test_composite_matches_archived_companion(self):
        for (f, mode), (ref_yield, ref_rounds) in COMBINED_REF.items():
            net, rounds = composite(f, mode=mode)
            self.assertAlmostEqual(net, ref_yield, places=6,
                                   msg=f"composite {mode} F={f}")
            self.assertEqual(rounds, ref_rounds,
                             msg=f"composite {mode} F={f} round")

    def test_composite_bounds(self):
        for f in (0.55, 0.65, 0.7, 0.85, 0.95):
            for mode in ("standard", "full"):
                net, rounds = composite(f, mode=mode)
                self.assertGreaterEqual(net, -1e-12)
                self.assertGreaterEqual(rounds, 0)
                self.assertLessEqual(net, 1.0 + 1e-12)


    def test_asymmetric_bell_spectrum(self):
        from bbpssw import SINGLET, PHIP, PHIM, PSIP, projector, step
        import numpy as np
        p = (.71, .12, .10, .07)
        kets = (SINGLET, PHIP, PHIM, PSIP)
        rho = sum(w * projector(k) for w, k in zip(p, kets))
        prob, out = step(rho, modified=True)
        keep, weights = recurrence_full(p, improved=True)
        self.assertAlmostEqual(prob, keep, places=13)
        np.testing.assert_allclose(out, sum(w * projector(k) for w, k in zip(weights, kets)),
                                   atol=1e-13, rtol=0)

    def test_table2_recovers_recurrence(self):
        from bdsw_gates import simulate
        rows = simulate()['table2']['rows']
        # Undo the unilateral Y on both input labels and the surviving source.
        order = ('00', '11', '01', '10')
        for weights in ((.71, .12, .10, .07), (.03, .19, .27, .51), (0., 0., 1., 0.)):
            p = dict(zip(order, weights))
            output = dict.fromkeys(order, 0.)
            for row in rows:
                s, t = row['input']
                output[row['actual'][0]] += p[s]*p[t]*row['actual_parallel_probability']
            total = sum(output.values())
            keep, conditional = recurrence_full(weights)
            self.assertAlmostEqual(total, keep, places=13)
            for label, expected in zip(order, conditional):
                self.assertAlmostEqual(output[label]/total, expected, places=13)

    def test_anchors_and_input_integrity(self):
        import csv
        from bdsw_hashing import compare_anchors, digest
        ref = Path(__file__).resolve().parents[1]/"results/bdsw-hashing-20261214/reference.csv"
        with ref.open() as f:
            rows, _ = compare_anchors(csv.DictReader(f))
        for fig, total in ((7, 303), (8, 256), (9, 172)):
            points = [p for p in rows if int(p["figure"]) == fig and not p["outside"]]
            self.assertEqual(len(points), total)
            self.assertTrue(all(p["passed"] for p in points))
        self.assertEqual(sum(p["outside"] for p in rows), 7)
        with self.assertRaises(ValueError):
            digest(ref, "0"*64)

    def test_switching_rounds(self):
        from bdsw_hashing import comparison_rows
        rows = comparison_rows()
        self.assertEqual(len(rows), 50)
        for row in rows:
            for mode in ("standard", "full"):
                self.assertEqual(row[mode+"_rounds"], row[mode+"_one_step_rounds"])


if __name__ == "__main__":
    unittest.main()
