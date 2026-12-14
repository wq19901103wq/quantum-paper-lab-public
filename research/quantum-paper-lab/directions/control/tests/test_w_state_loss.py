"""Regression checks for Lougovski et al., ideal and lossy instruments."""
from collections import Counter
import json
import unittest

import numpy as np

from scripts import w_state_loss as loss


class WStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dest = loss.CONTROL / "results/w-state-20261214"
        cls.report = json.loads((dest / "metrics.json").read_text())
        cls.rows = loss.rows(dest / "loss.csv")
        cls.product = json.loads((dest / "scatter_product.json").read_text())["figures"]
        cls.biseparable = json.loads((dest / "scatter_biseparable.json").read_text())["figures"]

    def test_same_q_can_give_two_zero_variance_states(self):
        for q in (.1, .4):
            roots = np.roots([1, q-1, 3*q*q/16])
            for t in (0, .05, .5, .95, 1):
                rho = sum(w*loss.product13(q, r) for w, r in zip([t, 1-t], roots))
                obs = loss.observe13(rho)
                self.assertAlmostEqual(np.trace(rho), 1.)
                self.assertGreaterEqual(np.linalg.eigvalsh(rho).min(), -1e-14)
                self.assertAlmostEqual(obs["q"], q)
                self.assertAlmostEqual(obs["r"], np.dot([t, 1-t], roots))
                np.testing.assert_allclose(obs["F"], [1, 0, 0, 0], atol=1e-14)
                self.assertAlmostEqual(obs["delta"], 0.)
        with self.assertRaises(ValueError):
            loss.product13(.1, .4)

    def test_mixture_tail_is_outside_digitized_interval(self):
        for n in ("5", "6"):
            fig = self.product[n]
            check = self.report["scatter"]["product"]["branch_checks"][n]
            self.assertLess(check["digitized_interval"][1], check["zero_roots"][0])
            self.assertGreater(fig["boundary_search"]["below_hull_count"], 0)
            self.assertEqual(check["below_hull_before_zero"], 0)
            self.assertEqual(check["below_hull_in_read_interval"], 0)
            best = fig["boundary_search"]["best"]
            m = check["variable_q_example"]
            self.assertGreater(best["bound"]-m["delta"], .1)
            self.assertAlmostEqual(m["delta"], best["delta"])
            self.assertAlmostEqual(m["r"], best["r"])
            self.assertAlmostEqual(m["q"], fig["q"])
            self.assertAlmostEqual(check["same_q_example"]["delta"], 0.)

    def test_seeded_scatter_counts_and_coverage(self):
        summary = self.report["scatter"]
        for name, n in [("product", 12000), ("biseparable", 10000)]:
            self.assertEqual(summary[name]["count"], n)
            self.assertLess(summary[name]["max_q_error"], 1e-10)
        for key in ("outliers", "uncovered", "eq13_violations"):
            self.assertEqual(summary["product"][key], 0)
        for fig in self.product.values():
            for kind in ("pure", "mixed"):
                group = fig[kind]
                self.assertEqual(group["stats"]["count"], 1000)
                self.assertEqual(group["attempts"], 1000+sum(group["rejects"].values()))
        groups = [f[k] for f in self.biseparable.values() for k in ("pure", "mixed")]
        self.assertEqual(sum(g["theory_checked"] for g in groups), 6116)
        self.assertEqual(sum(g["paper_checked"] for g in groups), summary["biseparable"]["paper_checked"])
        self.assertEqual(summary["biseparable"]["failures"], 0)
        self.assertGreater(summary["biseparable"]["min_theory_gap"], 0.)

    def test_two_constructions_agree(self):
        for fig in (11, 12):
            for stage in ("input", "internal"):
                for mode in loss.MODES:
                    name = stage + ("_eq30" if mode == "eq30" else "")
                    np.testing.assert_allclose(loss.matrix(fig, stage, 0, mode),
                                               loss.cw.apparatus(fig, name), atol=1e-14)

    def test_output_attenuation_cancels_only_for_normalized_rows(self):
        for fig, power in [(11, .5), (12, .55)]:
            ideal = loss.cw.w.network(power)
            for arm in range(4):
                m = loss.matrix(fig, "output", arm)
                self.assertAlmostEqual(np.dot(m[arm], m[arm]), .6)
                np.testing.assert_allclose(loss.matrix(fig, "output", arm, "eq30"), ideal)
                self.assertNotAlmostEqual(loss.cw.w.detected([1, 0, 0, 0], m),
                                          loss.cw.w.detected([1, 0, 0, 0], ideal))

    def test_normalization_changes_nonorthogonal_projection_sum(self):
        m = loss.matrix(11, "internal", 0, "eq30")
        a = np.array([[1., 1., 0., 0.]])/np.sqrt(2.)
        y = a @ m.T
        self.assertNotAlmostEqual(np.sum(y*y), 1.)
        self.assertAlmostEqual(loss.cw.variance_and_descent(y, True)[0][0],
                               np.sum(y*y*(1-y*y)))

    def test_feasible_state_bounds_minimum(self):
        ref = self.report["witness"]
        w = loss.witness(ref["paper"])
        p, q, r = w["sectors"]
        self.assertAlmostEqual(8*p*r/(3*q*q), w["R"])
        self.assertAlmostEqual(q, .1)
        self.assertAlmostEqual(p+q+r, 1.)
        a = np.array(w["epsilon"])
        a /= np.linalg.norm(a)
        self.assertAlmostEqual(loss.cw.w.variance(a), .5-2*p*r/q**2)
        self.assertAlmostEqual(w["delta"], loss.cw.w.detected(a, loss.matrix(11, "internal", 0)))
        self.assertLess(w["delta"], ref["paper"]-loss.LIMIT)
        self.assertAlmostEqual(w["delta"], ref["delta"])

    def test_primary_grid_keeps_failures(self):
        rows = loss.rows(loss.BASE / "w_comparison.csv")
        self.assertEqual(len(rows), 311)
        self.assertEqual(len({(r['figure'], r['series'], r['x']) for r in rows}), 311)
        failed = Counter()
        for row in rows:
            err = abs(float(row["computed"])-float(row["paper"]))
            self.assertAlmostEqual(err, float(row["abs_error"]))
            if err > loss.LIMIT:
                failed[row["figure"], row["series"].split("/")[0]] += 1
        self.assertEqual(failed, {("11", "device"): 12, ("12", "device"): 11})
        self.assertEqual(self.report["baseline"]["within"], len(rows)-sum(failed.values()))
        self.assertFalse(self.report["paper_reproduced"])

    def test_every_site_uses_same_grid(self):
        refs = {(r["figure"], r["series"].split("/")[1], r["x"]): r
                for r in loss.rows(loss.BASE / "w_comparison.csv")
                if r["figure"] in ("11", "12") and r["series"].startswith("device/")}
        self.assertEqual(len(refs), 37)
        self.assertEqual(len(self.rows), 37*24)
        self.assertEqual(len(self.report["loss_sites"]), 24)
        for stage in loss.STAGES:
            for arm in range(1, 5):
                for mode in loss.MODES:
                    seen = set()
                    counts = Counter()
                    for r in self.rows:
                        if (r["stage"], int(r["arm"]), r["mode"]) != (stage, arm, mode):
                            continue
                        key = r["figure"], r["cut"], r["R"]
                        seen.add(key)
                        ref = refs[key]
                        value = float(r["delta"])
                        error = value - float(ref["paper"])
                        self.assertAlmostEqual(error, float(r["difference"]))
                        self.assertEqual(abs(error) <= loss.LIMIT, int(r["within"]))
                        if (stage, arm, mode) == ("internal", 1, "click"):
                            self.assertAlmostEqual(value, float(ref["computed"]), places=9)
                        counts[r["figure"]] += int(r["within"])
                    self.assertEqual(seen, refs.keys())
                    site = self.report["loss_sites"][f"{stage}-{arm}-{mode}"]
                    for fig in ("11", "12"):
                        self.assertEqual(site[fig], counts[fig])
                    self.assertLess(sum(counts.values()), 37)
        self.assertEqual(self.report["all_within"], [])


if __name__ == "__main__":
    unittest.main()
