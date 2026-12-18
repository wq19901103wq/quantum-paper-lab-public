import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bdsw_parity as bp


class ParityProtocolTest(unittest.TestCase):
    def test_bell_basis_normalized_and_orthogonal(self):
        states = list(bp.BELL.values())
        for i, a in enumerate(states):
            self.assertAlmostEqual(sum(abs(x) ** 2 for x in a), 1.0, places=14)
            for b in states[:i]:
                self.assertAlmostEqual(
                    abs(sum(x.conjugate() * y for x, y in zip(a, b))), 0.0, places=14
                )

    def test_masks_cover_each_binary_parity_half(self):
        for code in range(1, 256):
            mask = bp.bits_of(code)
            ones = 0
            for xcode in range(256):
                x = tuple(bp.unpack(v) for v in bp.bits_of(xcode))
                parity = 0
                for (p, a), m in zip(x, mask):
                    parity ^= a if m == 1 else p if m == 2 else (p ^ a) if m == 3 else 0
                ones += parity
            self.assertEqual(ones, 128)

    def test_caption_candidate_counterexample_by_point_product(self):
        s = ("00", "11", "01", "10")
        x = ("00", "11", "00", "00")
        dot = sum(bin(int(a, 2) & int(b, 2)).count("1") for a, b in zip(s, x)) % 2
        self.assertEqual(dot, 0)
        # Fig. 10 says a result-1 candidate is allowed. The example is
        # therefore inconsistent with the stated ordinary dot-product rule.

    def test_source_and_breeding_circuits_on_examples(self):
        mask = (0, 3, 1, 2)
        x = ((0, 0), (1, 1), (0, 0), (0, 0))
        h = bp.run_hash_circuit(x, mask)
        self.assertAlmostEqual(
            sum(h[b]["probability"] for b in ("01", "10")), 0.0, places=12
        )
        b = bp.pure_target_circuit(x, mask)
        self.assertAlmostEqual(
            sum(b[k]["probability"] for k in ("00", "11")), 1.0, places=12
        )
        restored, fidelity = bp.overlap_label(
            next(v["state"] for v in b.values() if v["probability"] > 1e-12), 0, 4
        )
        self.assertEqual(restored, ["00", "11", "00", "00"])
        self.assertAlmostEqual(fidelity, 1.0, places=12)

    def test_two_nonzero_branches_and_back_action(self):
        mask = (0, 3, 1, 2)
        for i in range(256):
            x = tuple(bp.unpack(j) for j in bp.bits_of(i))
            result = bp.run_hash_circuit(x, mask)
            parity = (i & 0b00110110).bit_count() % 2
            (p0, a0), (pt, _), (p2, a2), (p3, a3) = x
            expected = bp.product_state(((p0, a0), (p2 ^ pt, a2), (a3 ^ pt, p3)))
            for key, b in result.items():
                if int(key[0]) ^ int(key[1]) == parity:
                    self.assertAlmostEqual(b["probability"], 0.5, delta=1e-12)
                    fid = (
                        abs(
                            sum(a.conjugate() * c for a, c in zip(expected, b["state"]))
                        )
                        ** 2
                    )
                    self.assertAlmostEqual(fid, 1, delta=1e-12)
                else:
                    self.assertAlmostEqual(b["probability"], 0, delta=1e-12)

    def test_result_schema_is_serializable(self):
        sample = {"tolerance": bp.TOL, "labels": list(bp.BELL)}
        json.dumps(sample, allow_nan=False)


if __name__ == "__main__":
    unittest.main()
