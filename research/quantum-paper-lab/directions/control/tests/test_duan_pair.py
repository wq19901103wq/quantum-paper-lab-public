"""Tests for duan_pair.pair (Duan & Kimble PRL 90, 253601 (2003))."""

import json
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from duan_pair import pair  # noqa: E402


def analytic_total(g0, g1, eta):
    """2|g0 g1|^2 eta^2 / (|g0|^2 + |g1|^2)^2."""
    return 2.0 * abs(g0 * g1) ** 2 * eta**2 / (abs(g0) ** 2 + abs(g1) ** 2) ** 2


class DuanPairTest(unittest.TestCase):
    tol = 1e-10

    def assertClose(self, value, reference, msg=""):
        self.assertTrue(
            math.isclose(value, reference, abs_tol=self.tol, rel_tol=self.tol),
            f"{msg}: {value} != {reference} (tol {self.tol})",
        )

    def test_basic_combination(self):
        for g1 in (0.5, 1.0, 2.0):
            for eta in (1.0, 0.7, 0.2):
                g0 = 1.0
                res = pair(g0, g1, eta)
                total_ref = analytic_total(g0, g1, eta)

                self.assertClose(res["total"], total_ref, "total")
                self.assertClose(res["single"], total_ref / 4.0, "single=total/4")
                self.assertClose(res["four_fidelity"], 1.0, "four_fidelity")

                self.assertEqual(
                    [o["signs"] for o in res["outcomes"]], ["++", "+-", "-+", "--"]
                )
                self.assertClose(
                    sum(o["probability"] for o in res["outcomes"]),
                    res["total"],
                    "probabilities sum to total",
                )

                for o in res["outcomes"]:
                    self.assertClose(
                        o["probability"],
                        res["single"],
                        f"each outcome = single ({o['signs']})",
                    )
                    self.assertClose(
                        o["fidelity"], 1.0, f"phase-corrected fidelity ({o['signs']})"
                    )
                    if o["signs"] in ("++", "--"):
                        self.assertClose(
                            o["raw_fidelity"], 1.0, f"raw fidelity ({o['signs']})"
                        )
                    else:
                        self.assertClose(
                            o["raw_fidelity"], 0.0, f"raw fidelity ({o['signs']})"
                        )

    def test_common_scaling_invariant(self):
        ref = pair(1.0, 2.0, 0.7)
        for scale in (3.0, 0.5, 0.1):
            res = pair(1.0 * scale, 2.0 * scale, 0.7)
            self.assertClose(res["total"], ref["total"], f"scale {scale}")
            self.assertClose(res["single"], ref["single"], f"scale {scale}")
            self.assertClose(
                res["four_fidelity"], ref["four_fidelity"], f"scale {scale}"
            )
            for ro, rr in zip(res["outcomes"], ref["outcomes"]):
                self.assertEqual(ro["signs"], rr["signs"])
                self.assertClose(
                    ro["probability"], rr["probability"], f"scale {scale} {ro['signs']}"
                )
                self.assertClose(
                    ro["fidelity"], rr["fidelity"], f"scale {scale} {ro['signs']}"
                )
                self.assertClose(
                    ro["raw_fidelity"],
                    rr["raw_fidelity"],
                    f"scale {scale} {ro['signs']}",
                )

    def test_complex_phase_invariant(self):
        ref = pair(1.0, 2.0, 0.7)
        cases = [
            (1j, 2.0),
            (1.0, 2j),
            (1.0, 2.0 * (1j - 1) / math.sqrt(2.0)),
            (math.e ** (0.3j), 2.0 * math.e ** (-1.1j)),
            (-1.0, -2.0),
        ]
        for g0, g1 in cases:
            res = pair(g0, g1, 0.7)
            self.assertClose(res["total"], ref["total"], f"phase case g0={g0}, g1={g1}")
            self.assertClose(
                res["single"], ref["single"], f"phase case g0={g0}, g1={g1}"
            )
            self.assertClose(
                res["four_fidelity"],
                ref["four_fidelity"],
                f"phase case g0={g0}, g1={g1}",
            )
            for ro, rr in zip(res["outcomes"], ref["outcomes"]):
                self.assertClose(
                    ro["probability"], rr["probability"], f"phase {ro['signs']}"
                )
                self.assertClose(ro["fidelity"], rr["fidelity"], f"phase {ro['signs']}")
                self.assertClose(
                    ro["raw_fidelity"], rr["raw_fidelity"], f"phase {ro['signs']}"
                )

    def test_json_serialisable(self):
        res = pair(1.0, 2.0, 0.7)
        text = json.dumps(res, sort_keys=True)
        loaded = json.loads(text)
        self.assertEqual(
            sorted(loaded.keys()),
            sorted(["four_fidelity", "single", "total", "outcomes"]),
        )
        self.assertEqual(len(loaded["outcomes"]), 4)
        self.assertTrue(all("signs" in o for o in loaded["outcomes"]))
        # Everything must round-trip through JSON as finite numbers.
        for key in ("four_fidelity", "single", "total"):
            self.assertTrue(math.isfinite(loaded[key]))
        for o in loaded["outcomes"]:
            for key in ("probability", "fidelity", "raw_fidelity"):
                self.assertTrue(math.isfinite(o[key]))

    def test_invalid_inputs(self):
        for g0, g1, eta in [
            (0.0, 1.0, 0.7),
            (1.0, 0.0, 0.7),
            (0.0, 0.0, 0.7),
            (1.0, 2.0, 0.0),
            (1.0, 2.0, -0.5),
            (1.0, 2.0, 1.5),
        ]:
            with self.assertRaises(ValueError, msg=f"g0={g0}, g1={g1}, eta={eta}"):
                pair(g0, g1, eta)


if __name__ == "__main__":
    unittest.main()
