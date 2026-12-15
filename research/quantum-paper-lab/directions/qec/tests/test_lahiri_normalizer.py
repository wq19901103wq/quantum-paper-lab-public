"""Independent group enumeration and cyclic-module obstruction tests."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

QEC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QEC / "scripts"))
import lahiri_normalizer as n


class NormalizerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r, _ = n.evaluate()

    def test_fixed_input_and_rank(self):
        r = self.r
        self.assertEqual(
            (r["source"], r["target"], r["flip_weight"]),
            ("010010000011", "010101000000", 30),
        )
        self.assertEqual(r["dimension_histogram"], {"6->4": 384})
        self.assertFalse(r["invertible_mapping_exists"])
        for name, rank in (("source", 6), ("target", 4)):
            self.assertEqual(n.g.rank_gf2(r[name + "_orbit_rows"]), rank)

    def test_group_completeness_independent(self):
        # A generating pair must have orders dividing 12 and 6, respectively.
        elems = [(i, j) for i in range(12) for j in range(6)]
        expected = set()
        for u in elems:
            for v in elems:
                if ((6 * v[0]) % 12, (6 * v[1]) % 6) != (0, 0):
                    continue
                generated = {
                    ((i * u[0] + j * v[0]) % 12, (i * u[1] + j * v[1]) % 6)
                    for i in range(12)
                    for j in range(6)
                }
                if len(generated) == 72:
                    expected.add((*u, *v))
        actual = {p for p, _ in n.automorphisms()}
        self.assertEqual(actual, expected)
        self.assertEqual(len(actual), 384)
        self.assertIn((1, 0, 0, 1), actual)
        self.assertNotIn((1, 0, 1, 1), actual)

    def test_renaming_preserves_full_module(self):
        x, y = [self.r["translation_rows"][k] for k in ("x", "y")]
        s = n.g.bitstring_bits(self.r["source"])
        t = n.g.bitstring_bits(self.r["target"])
        for params, _ in n.automorphisms():
            a, b, c, d = params
            rx = n.c.multiply(n.c.power(x, a), n.c.power(y, b))
            ry = n.c.multiply(n.c.power(x, c), n.c.power(y, d))
            ms = [
                n.c.multiply(n.c.power(rx, i), n.c.power(ry, j))
                for i in range(12)
                for j in range(6)
            ]
            self.assertEqual(n.g.rank_gf2(n.orbit(ms, s)), 6)
            self.assertEqual(n.g.rank_gf2(n.orbit(ms, t)), 4)

    def test_unconstrained_positive_control(self):
        s = n.g.bitstring_bits(self.r["source"])
        t = n.g.bitstring_bits(self.r["target"])
        m = n.g.build_matrix(n.g.shortest_cnot(s, t))
        self.assertEqual(n.g.rank_gf2(m), 12)
        self.assertEqual(n.c.act(m, s), t)
        # The old five-CNOT witness fails even the expanded normalizer condition.
        x, y = [self.r["translation_rows"][k] for k in ("x", "y")]
        for (a, b, c, d), _ in n.automorphisms():
            rx = n.c.multiply(n.c.power(x, a), n.c.power(y, b))
            ry = n.c.multiply(n.c.power(x, c), n.c.power(y, d))
            self.assertFalse(
                n.c.multiply(m, x) == n.c.multiply(rx, m)
                and n.c.multiply(m, y) == n.c.multiply(ry, m)
            )

    def test_cli_and_lf(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            out = Path(tmp) / "metrics.json"
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(QEC / "scripts/lahiri_normalizer.py"),
                    "--output",
                    str(out),
                ],
                check=True,
                capture_output=True,
            )
            self.assertEqual(json.loads(out.read_text()), self.r)
            self.assertNotIn(b"\r", out.with_name("comparison.csv").read_bytes())


if __name__ == "__main__":
    unittest.main()
