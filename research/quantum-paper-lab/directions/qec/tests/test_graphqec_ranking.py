import csv
import importlib.util
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/graphqec_ranking.py"
spec = importlib.util.spec_from_file_location("graphqec_ranking", SCRIPT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class RankingTests(unittest.TestCase):
    def test_s11_and_exact_limits(self):
        self.assertAlmostEqual(m.s11(8536, 80000, 3), 0.038447276081763716, places=15)
        self.assertAlmostEqual(m.binom_two_sided(10, 0), 2 / 1024, places=15)
        lo, hi = m.paired_bounds(100, 20, 30)
        self.assertLessEqual(lo, hi)
        self.assertAlmostEqual(hi, m.binom_two_sided(50, 20))
        self.assertLess(m.fisher_two_sided(1000, 100, 150), 0.03)

    def test_source_counts_and_rank_reversal(self):
        rows = m.calculate()["records"]
        self.assertEqual(len(rows), 10)
        bp = {(r["d"]): r for r in rows if r["method"] == "BPOSD"}
        self.assertEqual(
            (bp[7]["paper_ranking"]["direction"], bp[7]["local_ranking"]["direction"]),
            ("BPOSD_worse", "ConcatMatching_worse"),
        )
        self.assertTrue(
            all(r["paper_shots"] == 80000 and r["local_shots"] == 80000 for r in rows)
        )
        for d in (3, 5, 7, 9, 11):
            self.assertLessEqual(
                bp[d]["paper_ranking"]["unknown_pair_exact_mcnemar_p_range"][0],
                bp[d]["paper_ranking"]["unknown_pair_exact_mcnemar_p_range"][1],
            )

    def test_small_all_overlaps(self):
        for n in range(1, 14):
            for a in range(n + 1):
                for b in range(n + 1):
                    p = []
                    for overlap in range(max(a + b - n, 0), min(a, b) + 1):
                        k = a + b - 2 * overlap
                        p.append(
                            min(
                                1,
                                2
                                * sum(
                                    math.comb(k, i)
                                    for i in range(min(a, b) - overlap + 1)
                                )
                                / 2**k,
                            )
                        )
                    lo, hi = m.paired_bounds(n, a, b)
                    self.assertAlmostEqual(lo, min(p), places=12)
                    self.assertAlmostEqual(hi, max(p), places=12)
                    weights = {
                        x: math.comb(n, x) * math.comb(n, a + b - x)
                        for x in range(max(0, a + b - n), min(n, a + b) + 1)
                    }
                    self.assertAlmostEqual(
                        m.fisher_two_sided(n, a, b),
                        sum(w for w in weights.values() if w <= weights[a])
                        / sum(weights.values()),
                        places=12,
                    )

    def test_marginal_families(self):
        rows = m.calculate()["records"]
        self.assertEqual(
            sum(
                abs(r["local_delta_vs_paper_print"]) <= r["paper_tolerance"]
                for r in rows
            ),
            1,
        )
        self.assertTrue(
            all(abs(r["paper_delta_vs_print"]) <= r["paper_tolerance"] for r in rows)
        )
        for source in ("paper", "local"):
            self.assertEqual(
                [
                    r["d"]
                    for r in rows
                    if r["method"] == "BPOSD"
                    and r[source + "_ranking"]["bonferroni_p_range"][1] < 0.05
                ],
                [3, 9, 11],
            )

    def test_cli_and_lf_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "metrics.json"
            subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--output", str(out)], check=True
            )
            data = json.loads(out.read_text())
            raw = out.with_name("comparison.csv").read_bytes()
            self.assertEqual(len(data["records"]), 10)
            self.assertNotIn(b"\r", raw)
            self.assertEqual(len(list(csv.DictReader(raw.decode().splitlines()))), 10)


if __name__ == "__main__":
    unittest.main()
