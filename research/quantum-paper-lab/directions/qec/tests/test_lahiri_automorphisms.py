"""Finite-group, row-space, fixed-readout and output checks."""
import csv
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import lahiri_automorphisms as a
import lahiri_gross_basis as g


class AffineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result, _ = a.evaluate()

    def test_complete_homomorphism_domain(self):
        # Independently choose images of order-12 and order-6 generators.
        expected = set()
        for u, v in product(range(72), repeat=2):
            ui, uj = divmod(u, 6)
            vi, vj = divmod(v, 6)
            if (6*vi) % 12:
                continue
            image = {((i*ui+j*vi) % 12, (i*uj+j*vj) % 6)
                     for i, j in product(range(12), range(6))}
            if len(image) == 72:
                expected.add((ui, vi, uj, vj))
        actual = {matrix for matrix, _ in a.linear_maps()}
        self.assertEqual(actual, expected)
        self.assertEqual(len(actual), 384)

    def test_subspace_not_generator_identity(self):
        basis = a.row_basis([0b011, 0b110])
        self.assertEqual(a.remainder(0b101, basis), 0)
        self.assertNotEqual(a.remainder(0b001, basis), 0)

    def test_legal_representatives_full_spaces_and_composition(self):
        xs, zs = g.checks()
        lx, lz = g.logical_basis()
        for record in self.result["legal_normalized_maps"]:
            aa, b, c, d = record["matrix"]
            linear = tuple(g.block(aa*i+b*j, c*i+d*j)
                           for i, j in product(range(12), range(6)))
            for u, v in product(range(12), range(6)):
                perm = a.physical_perm(linear, record["swap"], record["relative"], (u, v))
                self.assertEqual(len(set(perm)), 144)
                for rows in (xs, zs):
                    self.assertEqual(g.rank_gf2(rows+[a.permute(x, perm) for x in rows]), 66)
                cols = a.action(perm, lx, lz)
                for word in (1, 19, g.bitstring_bits(g.TARGET),
                             g.bitstring_bits(self.result["source"])):
                    support = 0
                    for j in a.indices(word):
                        support ^= lx[j]
                    self.assertEqual(g.syndrome(a.permute(support, perm), lz),
                                     a.act(cols, word))

    def test_orbits_and_fixed_readout(self):
        r = self.result
        self.assertEqual(r["source"], "010010000011")
        self.assertEqual(r["normalized_candidates"], 55296)
        self.assertEqual(r["legal_normalized_count"], 2)
        self.assertEqual(r["full_legal_count"], 144)
        self.assertEqual(r["exact_physical_matches"], 0)
        self.assertEqual(r["minimum_hamming"], 3)
        so = set(r["orbit_test"]["source_orbit"])
        to = set(r["orbit_test"]["target_orbit"])
        self.assertEqual((len(so), len(to)), (36, 9))
        self.assertFalse(so & to)
        self.assertEqual(sum(x["count"] for x in r["readouts"]), 144)
        self.assertFalse(r["paper_reproduced"])
        self.assertTrue(r["physical_quotient_agreement"])

    def test_nontrivial_representative_and_group_closure(self):
        r = self.result
        self.assertEqual(r["legal_normalized_maps"][1]["matrix"], [9, 2, 2, 3])
        identity = tuple(range(72))
        full = set()
        for record in r["legal_normalized_maps"]:
            aa,b,c,d = record["matrix"]
            linear = tuple(g.block(aa*i+b*j,c*i+d*j)
                           for i,j in product(range(12),range(6)))
            for u,v in product(range(12),range(6)):
                full.add(a.physical_perm(linear,record["swap"],record["relative"],(u,v)))
        generators = [
            a.physical_perm(identity,global_shift=(1,0)),
            a.physical_perm(identity,global_shift=(0,1)),
            a.physical_perm(tuple(g.block(9*i+2*j,2*i+3*j)
                                 for i,j in product(range(12),range(6))),1,(8,4))]
        self.assertEqual(len(full),144)
        for p in full:
            for h in generators:
                self.assertIn(tuple(h[q] for q in p),full)

    def test_cli_json_and_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)/"nested"/"metrics.json"
            subprocess.run([sys.executable,"-B",str(SCRIPTS/"lahiri_automorphisms.py"),
                            "--output",str(output)],check=True,stdout=subprocess.PIPE,text=True)
            result = json.loads(output.read_text())
            with output.with_name("comparison.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows),2)
            self.assertEqual(rows[0]["delta"],"5")
            self.assertEqual(rows[1]["delta"],"3")
            self.assertEqual(result["exact_physical_matches"],0)


if __name__ == "__main__":
    unittest.main()
