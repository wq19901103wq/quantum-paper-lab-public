"""Independent checks for the standard-form CSS logical basis."""
import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import lahiri_standard as m

class StandardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r,cls.rows=m.evaluate()
    def test_small_standard_form(self):
        lx,lz,meta=m.standard_form([15],[15],n=4,expect=2)
        self.assertEqual((lx,lz),([6,10],[5,9]))
        self.assertEqual(meta["column_order"],[2,3,0,1])
        self.assertEqual([x.bit_count() for x in lx+lz],[2,2,2,2])
        self.assertTrue(all((v&15).bit_count()%2==0 for v in lx+lz))
        self.assertEqual([m.log.pairing([x],lz)[0] for x in lx],[1,2])
    def test_gross_standard_form(self):
        r=self.r; sf,sw=r["standard_form"],r["css_swap_diagnostic"]
        self.assertEqual(sf["readout"],"110001110001")
        self.assertEqual(sf["readout_vs_paper"]["xor"],"100100110001")
        self.assertEqual(sf["readout_vs_paper"]["positions"],[0,3,6,7,11])
        self.assertEqual((sf["readout_vs_paper"]["hamming"],sf["readout_vs_bravyi"]["hamming"]),(5,6))
        self.assertTrue(all(sf["validity"].values()))
        self.assertEqual(len(set(sf["logical_x_int"])),12)
        self.assertEqual(sorted(sf["column_order"]),list(range(144)))
        self.assertEqual(m.log.pairing(sf["logical_x_int"],sf["logical_z_int"]),m.ID)
        self.assertEqual((sw["readout"],sw["readout_vs_paper"]["hamming"]),("100011110101",8))
        self.assertTrue(all(sw["validity"].values()))
    def test_basis_comparisons(self):
        r=self.r
        self.assertFalse(r["primary_same_basis_as_bravyi"])
        self.assertFalse(r["css_swap_same_basis_as_bravyi"])
        self.assertEqual(len(r["sixteen_candidates"]),16)
        self.assertEqual(r["primary_same_basis_candidates"],[])
        self.assertEqual(r["css_swap_same_basis_candidates"],[])
        self.assertTrue(all(not c["same_basis_primary"] for c in r["sixteen_candidates"]))
        rel=r["standard_form"]["basis_vs_bravyi"]
        self.assertEqual(rel["x_rows_same_coset"],0)
        self.assertEqual((len(rel["X_in_ref"]),len(rel["Z_in_ref"])),(12,12))
    def test_automorphisms(self):
        a=self.r["automorphisms"]
        self.assertEqual(a["count"],144)
        for k in ("rowspaces_preserved","all_actions_invertible","all_z_actions_dual",
                  "all_cosets_restored","all_flip_readouts_match"):
            self.assertTrue(a[k])
        self.assertEqual(sum(x["count"] for x in a["readout_histogram"]),144)
        self.assertEqual((a["distinct_readouts"],a["target_exact_matches"],a["minimum_hamming"]),(36,0,3))
        self.assertFalse(a["target_reachable"])
    def test_output_contract(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"nested"/"metrics.json"; m.main(["--output",str(out)])
            b=out.read_bytes()
            self.assertNotIn(d.encode(),b); self.assertNotIn(b"elapsed",b)
            self.assertTrue(b.endswith(b"\n")); self.assertNotIn(b"\r",b)
            data=json.loads(b.decode())
            self.assertEqual((data["target"],data["standard_form"]["readout"]),
                             ("010101000000","110001110001"))
            c=out.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r",c); self.assertTrue(c.endswith(b"\n"))
            self.assertEqual(c.decode().splitlines()[0].split(","),list(self.rows[0]))
if __name__=="__main__":
    unittest.main()
