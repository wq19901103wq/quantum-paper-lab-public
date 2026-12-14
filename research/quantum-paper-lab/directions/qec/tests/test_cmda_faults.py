"""Tests for scripts/cmda_faults.py (Python 3.11 and NumPy).

The central cross-check is a brute force over every raw-event combination of a
small DEM that includes '^'-separated joint components, identical masks,
mixed logical labels and zero-mask events: the merged full-order enumeration
must reproduce the exact (syndrome, logical) distribution, the per-weight label
marginals must match the generating function, and the partial-order lower
bounds must be valid and monotone.
"""
import csv
import json
import sys
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cmda_faults as cf

ROOT = Path(__file__).resolve().parents[1]
DEM_REAL = ROOT / "results" / "adaptive-rl-stationary-20261102" / "detector_error_model.dem"

SMALL_DEM = """detector(0, 0, 0) D0
detector(0, 1, 0) D1
error(0.10) D0
error(0.20) D0 D1
error(0.15) D1 ^ D0 L0
error(0.05) L0
error(0.07) D1 D2 ^ D0 D1 L0
error(0.03) D3 L0 ^ D3
"""


def brute_force(events):
    """Exact (syndrome, label) distribution over all 2^n configurations."""
    n = len(events)
    dist = defaultdict(lambda: [0.0, 0.0])
    for bits in range(1 << n):
        s = 0
        lab = 0
        prob = 1.0
        for i, (m, l, p) in enumerate(events):
            if (bits >> i) & 1:
                s ^= m
                lab ^= l
                prob *= p
            else:
                prob *= 1 - p
        dist[s][lab] += prob
    return dist


class ParseDemTests(unittest.TestCase):
    def test_components_and_shared_events(self):
        events = cf.parse_dem("error(0.1) D0 ^ D1\nerror(0.2) D0 D1\n")
        self.assertEqual(events, [(3, 0, 0.1), (3, 0, 0.2)])
        self.assertEqual(cf.parse_dem('error(0.3) D2 L0 ^ D2 L0'), [(0, 0, 0.3)])

    def test_reject_unsupported_inputs(self):
        for line in ("error(0.2) L1", "shift_detectors 2", "error(0.5) D0"):
            with self.assertRaises(ValueError):
                cf.parse_dem(line)

    def test_logical_and_zero_mask_tokens(self):
        events = cf.parse_dem("error(0.05) L0\nerror(0.07) D2 L0 ^ D3\n")
        self.assertEqual(events, [(0, 1, 0.05), (12, 1, 0.07)])

    def test_metadata_lines_skipped(self):
        events = cf.parse_dem("detector(0, 1, 2) D0\nshift_detectors(0, 0, 1) 0\n"
                              "error(0.3) D1\n# a comment\n")
        self.assertEqual(events, [(2, 0, 0.3)])

    def test_small_dem_parses_to_six_events(self):
        events = cf.parse_dem(SMALL_DEM)
        self.assertEqual(len(events), 6)
        # same-mask events with different labels are both present at parse time
        self.assertIn((1 | 2, 0, 0.2), events)   # D0 D1 label 0
        self.assertIn((1 | 2, 1, 0.15), events)  # D0 D1 label 1


class MergeTests(unittest.TestCase):
    def test_identical_mask_same_label_xor_merge(self):
        events = [(1, 0, 0.1), (1, 0, 0.2)]
        sources = cf.merge_sources(events)
        self.assertEqual(len(sources), 1)
        fill, branches = sources[0]
        self.assertAlmostEqual(fill, 0.74, places=12)
        self.assertAlmostEqual(branches[0][2], 0.26, places=12)  # q = (1-(.8)(.6))/2
        self.assertEqual(branches[0][:2], (1, 0))

    def test_same_mask_mixed_labels_four_outcomes(self):
        events = [(1, 0, 0.1), (1, 1, 0.2)]
        sources = cf.merge_sources(events)
        self.assertEqual(len(sources), 1)
        fill, branches = sources[0]
        # Pa0=0.9 Pa1=0.1 Pb0=0.8 Pb1=0.2 -> q00=0.72 qm0=0.08 qm1=0.18 q01=0.02
        self.assertAlmostEqual(fill, 0.72, places=12)
        self.assertAlmostEqual(sum(q for _m, _l, q in branches) + fill, 1.0, places=12)
        b = {(m, l): q for m, l, q in branches}
        self.assertAlmostEqual(b[(1, 0)], 0.08, places=12)
        self.assertAlmostEqual(b[(1, 1)], 0.18, places=12)
        self.assertAlmostEqual(b[(0, 1)], 0.02, places=12)

    def test_zero_mask_toggle(self):
        events = [(0, 1, 0.05), (0, 0, 0.1)]
        sources = cf.merge_sources(events)
        self.assertEqual(len(sources), 1)
        fill, branches = sources[0]
        self.assertAlmostEqual(fill, 0.95, places=12)
        self.assertEqual(len(branches), 1)
        m, l, q = branches[0]
        self.assertEqual((m, l), (0, 1))
        self.assertAlmostEqual(q, 0.05, places=12)

    def test_fully_harmless_source_dropped(self):
        events = [(0, 0, 0.3)]
        self.assertEqual(cf.merge_sources(events), [])


class BruteForceCrossCheckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = cf.parse_dem(SMALL_DEM)
        cls.exact = brute_force(cls.events)
        cls.sources = cf.merge_sources(cls.events)
        cls.orders, cls.dist = cf.accumulate(cls.sources, max_order=len(cls.sources))

    def test_merged_full_order_equals_brute_force(self):
        for s in list(self.exact) + list(self.dist):
            e = self.exact.get(s, [0.0, 0.0])
            d = self.dist.get(s, [0.0, 0.0])
            self.assertAlmostEqual(e[0], d[0], delta=1e-12)
            self.assertAlmostEqual(e[1], d[1], delta=1e-12)

    def test_probability_conservation(self):
        total = sum(v[0] + v[1] for v in self.dist.values())
        self.assertAlmostEqual(total, 1.0, places=12)
        last = self.orders[-1]
        self.assertAlmostEqual(last["cumulative_mass"] + last["leakage"], 1.0, places=12)

    def test_full_order_lower_bound_equals_optimal_decoder_error(self):
        e_star = sum(min(c[0], c[1]) for c in self.exact.values())
        lb = self.orders[-1]["lower_bound_percent"] / 100.0
        self.assertAlmostEqual(lb, e_star, places=12)

    def test_label_parity_gf_matches_enumeration(self):
        # Both the GF and the accumulator count *source* firings, so they must
        # agree even though several raw events may share one merged source.
        margin_by_k = cf.label_marginal_by_weight(self.sources, len(self.sources))
        for k, row in enumerate(self.orders):
            mm = margin_by_k[k]
            self.assertAlmostEqual(row["inc_label0_mass"], mm["label0"], delta=1e-12)
            self.assertAlmostEqual(row["inc_label1_mass"], mm["label1"], delta=1e-12)

    def test_label_gf_matches_brute_force_when_no_masks_merge(self):
        # With every mask distinct there is no merge, so source weight == raw
        # event weight and the GF can be compared with a raw brute force.
        dem = ("error(0.1) D0\nerror(0.2) D0 D1 L0\nerror(0.05) L0\n"
               "error(0.07) D1 D2 ^ D3 L0\n")
        events = cf.parse_dem(dem)
        sources = cf.merge_sources(events)
        self.assertEqual(len(sources), len(events))  # no merging happened
        br = brute_force(events)
        by_weight = defaultdict(lambda: [0.0, 0.0])
        n = len(events)
        for bits in range(1 << n):
            k = bin(bits).count("1")
            lab = 0
            prob = 1.0
            for i, (m, l, p) in enumerate(events):
                if (bits >> i) & 1:
                    lab ^= l
                    prob *= p
                else:
                    prob *= 1 - p
            by_weight[k][lab] += prob
        margin = cf.label_marginal_by_weight(sources, len(sources))
        for k in range(n + 1):
            self.assertAlmostEqual(by_weight[k][0], margin[k]["label0"], delta=1e-12)
            self.assertAlmostEqual(by_weight[k][1], margin[k]["label1"], delta=1e-12)
        # Total distribution is still reproduced exactly under merging.
        _, dist = cf.accumulate(sources, max_order=len(sources))
        for s in list(br) + list(dist):
            self.assertAlmostEqual(br.get(s, [0.0, 0.0])[0], dist.get(s, [0.0, 0.0])[0],
                                   delta=1e-12)
            self.assertAlmostEqual(br.get(s, [0.0, 0.0])[1], dist.get(s, [0.0, 0.0])[1],
                                   delta=1e-12)

    def test_exact_flip1_matches_brute_force(self):
        flip = sum(c[1] for c in self.exact.values())
        self.assertAlmostEqual(cf.exact_flip1(self.events), flip, places=12)

    def test_partial_order_bounds_are_monotone(self):
        lbs = [o["lower_bound_percent"] for o in self.orders]
        leaks = [o["leakage"] for o in self.orders]
        self.assertEqual(lbs, sorted(lbs))
        self.assertEqual(leaks, sorted(leaks, reverse=True))
        # LB_K + R_K must be >= LB at every order and no larger than 100%
        for o in self.orders:
            self.assertGreaterEqual(o["upper_bound_percent"], o["lower_bound_percent"])
            self.assertLessEqual(o["upper_bound_percent"], 100.0)

    def test_partial_lower_bound_below_exact(self):
        e_star = sum(min(c[0], c[1]) for c in self.exact.values())
        lb2 = self.orders[2]["lower_bound_percent"] / 100.0
        self.assertLessEqual(lb2, e_star)


class RealDEMTests(unittest.TestCase):
    def test_tracked_dem_values(self):
        if not DEM_REAL.exists():
            self.skipTest("tracked DEM not present")
        events = cf.parse_dem(DEM_REAL.read_text())
        self.assertEqual(len(events), 286)
        self.assertAlmostEqual(cf.exact_flip1(events), 0.084910184718135, places=12)

    def test_walsh_against_full_distribution(self):
        for events in [cf.parse_dem(SMALL_DEM), [], [(0, 1, 0.25)],
                       [(2, 1, .2), (2, 0, .1), (0, 1, .1)]]:
            truth = brute_force(events)
            risk, decisions = cf.bayes_error(events, return_table=True)
            self.assertAlmostEqual(risk, sum(min(v) for v in truth.values()), places=12)
            self.assertAlmostEqual(risk, sum(v[int(not decisions[k])] for k, v in truth.items()), places=12)

    def test_run_and_write_output(self):
        if not DEM_REAL.exists():
            self.skipTest("tracked DEM not present")
        result = cf.run(DEM_REAL, max_order=3)
        self.assertAlmostEqual(result["result"]["bayes_error_percent"], 0.93979962, places=6)
        self.assertEqual(result["model"]["merged_sources"], 219)
        self.assertEqual(result["result"]["sandwich_percent"][0],
                         result["result"]["lower_bound_percent"])
        self.assertEqual(result["result"]["sandwich_percent"][1],
                         result["result"]["upper_bound_percent"])
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "metrics.json"
            cf.write_output(result, out)
            data = json.loads(out.read_text())
            self.assertEqual(data["result"]["lower_bound_percent"],
                             result["result"]["lower_bound_percent"])
            rows = list(csv.reader((out.with_name("comparison.csv")).read_text().splitlines()))
            self.assertEqual(rows[0][0], "order")
            self.assertEqual(len(rows) - 1, len(result["orders"]))


if __name__ == "__main__":
    unittest.main()
