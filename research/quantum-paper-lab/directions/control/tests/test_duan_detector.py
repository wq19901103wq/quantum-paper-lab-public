"""Tests for detector recording rules and occupancy-only acceptance."""

import csv
import itertools
import json
import sys
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import duan_detector as dd  # noqa: E402


def brute(n, m, rule, eta=F(1)):
    """Independent enumeration over labelled photons including loss (eta)."""
    out = [F(0)] * (n + 1)
    choices = list(range(2 * m)) + [-1]
    probs = [eta / (2 * m)] * (2 * m) + [1 - eta]
    for seq in itertools.product(range(len(choices)), repeat=n):
        w = F(1)
        for x in seq:
            w *= probs[x]
        xs = [choices[x] for x in seq]
        if any(x < 0 for x in xs):
            continue  # N counted photons requires all detected
        occ = [[0, 0] for _ in range(m)]
        for x in xs:
            occ[x // 2][x % 2] += 1
        ns = [a + b for a, b in occ]
        if rule == "A_threshold":
            ok = all(a <= 1 and b <= 1 for a, b in occ)
        elif rule == "B_pulse_once":
            ok = all(x <= 1 for x in ns)
        elif rule == "C_number_resolving":
            ok = True
        elif rule == "R_occupancy_accept":
            ok = 1
            for x in ns:
                ok *= F(1) if x <= 1 else (F(1, 2) if x == 2 else F(0))
            w *= ok
            ok = ok != 0
        elif rule == "R_deterministic":
            ok = n == 2 and m == 2 and (all(x <= 1 for x in ns) or ns == [2, 0])
        else:
            raise ValueError(rule)
        if ok:
            k = sum(1 for x in xs if x % 2 == 0)
            out[k] += w
    return out


class SmallEnumerationTest(unittest.TestCase):
    def test_rules_match_bruteforce_without_loss(self):
        for n, m in [(2, 1), (2, 2), (3, 2)]:
            for rule in dd.RULES:
                b = brute(n, m, rule)
                succ, joint = dd.rule_values(n, m, 1, rule)
                for k in range(n + 1):
                    self.assertEqual(b[k], joint[k])
                self.assertEqual(sum(b), succ)

    def test_loss_factor_with_bruteforce(self):
        eta = F(1, 2)
        for rule in dd.RULES:
            b = brute(2, 1, rule, eta)
            succ, joint = dd.rule_values(2, 1, "0.5", rule)
            for k in range(3):
                self.assertEqual(b[k], joint[k])
            self.assertEqual(sum(b), succ)

    def test_occupancy_only_filters_keep_binomial(self):
        n, m = 2, 2
        seqs = list(itertools.product(range(2 * m), repeat=n))
        patterns = [(2, 0), (1, 1), (0, 2)]
        for mask in range(1, 8):
            subset = {patterns[i] for i in range(3) if mask >> i & 1}
            counts = [0] * (n + 1)
            tot = 0
            for seq in seqs:
                ns = [0] * m
                for x in seq:
                    ns[x // 2] += 1
                if tuple(ns) in subset:
                    counts[sum(1 for x in seq if x % 2 == 0)] += 1
                    tot += 1
            self.assertEqual([F(x, tot) for x in counts], dd.binom_pmf(n))

    def test_small_explicit_and_deterministic(self):
        r21 = brute(2, 1, "R_occupancy_accept")
        self.assertEqual(r21, [F(1, 8), F(1, 4), F(1, 8)])
        det = brute(2, 2, "R_deterministic")
        self.assertEqual(det, [F(3, 16), F(6, 16), F(3, 16)])
        self.assertEqual(sum(det), F(3, 4))
        _, joint = dd.rule_values(2, 2, 1, "R_occupancy_accept")
        self.assertEqual(det, joint)
        # Deterministic occupancy-only acceptance needs integer total weight.
        for n, m in [(2, 1), (2, 3), (2, 5)]:
            weight = (m**n) * dd.rule_values(n, m, 1, "A_threshold")[0]
            self.assertNotEqual(weight.denominator, 1)
        self.assertEqual(
            ((2**2) * dd.rule_values(2, 2, 1, "A_threshold")[0]).denominator, 1
        )


class ExamplesTest(unittest.TestCase):
    def test_default_input_and_examples(self):
        self.assertTrue(dd.DEFAULT_INPUT.exists())
        self.assertEqual(
            dd.DEFAULT_INPUT,
            Path(__file__).resolve().parents[1] / "results/duan-20261214/metrics.json",
        )
        exs = dd.load_examples(dd.DEFAULT_INPUT)
        self.assertEqual(
            [(e[0], e[1], e[2]) for e in exs], [(10, 50, "0.70"), (5, 10, "0.20")]
        )

    def test_rule_values_and_text_outcomes(self):
        m = dd.build_metrics()
        self.assertFalse(m["paper_reproduced"])
        self.assertEqual(m["status_scope"], "execution")
        self.assertTrue(all(m["checks"].values()), m["checks"])
        by_n = {e["n"]: e for e in m["examples"]}
        e10, e5 = by_n[10], by_n[5]
        self.assertAlmostEqual(
            e10["rules"]["A_threshold"]["p_succ"], 0.017743866644760277, places=15
        )
        self.assertAlmostEqual(
            e5["rules"]["A_threshold"]["p_succ"], 0.000186048, places=15
        )
        self.assertEqual(
            e10["rules"]["R_occupancy_accept"]["joint"], e10["paper_formula"]["joint"]
        )
        self.assertEqual(
            e5["rules"]["R_occupancy_accept"]["p_en"], e5["paper_formula"]["p_en"]
        )
        self.assertFalse(e10["rules"]["A_threshold"]["conditional_binomial"])
        self.assertFalse(e5["rules"]["A_threshold"]["conditional_binomial"])
        for e in (e10, e5):
            for r in ("B_pulse_once", "C_number_resolving", "R_occupancy_accept"):
                self.assertTrue(e["rules"][r]["conditional_binomial"])
            self.assertFalse(e["rules"]["B_pulse_once"]["p_succ_within_paper_formula"])
            self.assertFalse(
                e["rules"]["C_number_resolving"]["p_succ_within_paper_formula"]
            )
        # Text tolerance outcomes are kept separate from printed formulas.
        self.assertTrue(e10["rules"]["A_threshold"]["p_en_within_text_tol"])
        self.assertTrue(e10["rules"]["A_threshold"]["mean_trials_within_text_tol"])
        self.assertTrue(e10["rules"]["R_occupancy_accept"]["p_en_within_text_tol"])
        self.assertTrue(
            e10["rules"]["R_occupancy_accept"]["mean_trials_within_text_tol"]
        )
        self.assertFalse(e5["rules"]["A_threshold"]["p_en_within_text_tol"])
        self.assertFalse(e5["rules"]["A_threshold"]["mean_trials_within_text_tol"])
        self.assertFalse(e5["rules"]["R_occupancy_accept"]["p_en_within_text_tol"])
        self.assertFalse(
            e5["rules"]["R_occupancy_accept"]["mean_trials_within_text_tol"]
        )

    def test_outputs_and_determinism(self):
        with tempfile.TemporaryDirectory() as tmp:
            p1 = Path(tmp) / "a" / "metrics.json"
            p2 = Path(tmp) / "b" / "metrics.json"
            m = dd.build_metrics(dd.DEFAULT_INPUT)
            dd.write_output(p1, m)
            dd.write_output(p2, m)
            self.assertEqual(p1.read_bytes(), p2.read_bytes())
            self.assertEqual(
                p1.with_name("comparison.csv").read_bytes(),
                p2.with_name("comparison.csv").read_bytes(),
            )
            loaded = json.loads(p1.read_text(encoding="utf-8"))
            self.assertEqual(loaded, m)
            with p1.with_name("comparison.csv").open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(list(rows[0]), dd.FIELDS)
            joints = [r for r in rows if r["section"] == "joint"]
            self.assertEqual(len(joints), 4 * 17)
            r_rows = [r for r in joints if r["rule"] == "R_occupancy_accept"]
            a_rows = [r for r in joints if r["rule"] == "A_threshold"]
            self.assertTrue(all(r["within_tol"] == "true" for r in r_rows))
            self.assertTrue(
                all(r["within_tol"] == "false" for r in a_rows if r["n"] in ("10", "5"))
            )
            self.assertTrue((Path(tmp) / "a" / "comparison.csv").exists())


if __name__ == "__main__":
    unittest.main()
