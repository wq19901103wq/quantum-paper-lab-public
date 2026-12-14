"""Numerical invariants; no bytecode or workspace output required."""
import csv
import importlib.util
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]/"scripts/w_loss_bounds.py"
SPEC = importlib.util.spec_from_file_location("w_loss_bounds",SOURCE)
w = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(w)


class BoundsTests(unittest.TestCase):
    def test_single_mode_variance(self):
        for mode in ("click","eq30"):
            m = [[.5,.5,.5,.5],[.5,-.5,.5,-.5],
                 [.5,.5,-.5,-.5],[.5,-.5,-.5,.5]]
            self.assertAlmostEqual(w.observe([1,0,0,0],m,mode)[0],.75)

    def test_network_contraction_and_row_norms(self):
        for fig in (11,12):
            for stage in ("input","internal","output"):
                for arm in range(4):
                    m = w.network(fig,stage,arm,"click")
                    self.assertAlmostEqual(sum(x*x for row in m for x in row),3.6)
                    # Eigenvalue-free singular spectrum check:
                    # G=I-.4 uu^T, so trace((I-G)^2)=.16.
                    g = w.mm([list(c) for c in zip(*m)],m)
                    self.assertAlmostEqual(sum((float(i==j)-g[i][j])**2
                                               for i in range(4) for j in range(4)),.16)
                    n = w.network(fig,stage,arm,"eq30")
                    for row in n:
                        self.assertAlmostEqual(w.dot(row,row),1.)

    def test_product_constraints_all_abscissas(self):
        for R in (.1,.2,.3,.4,.5,.6,.7,.8,.9):
            for z in w.products(R,4):
                a = w.describe(z,[[i] for i in range(4)],
                               w.network(12,"input",0,"click"),"click",R)
                self.assertLess(a["constraint_error"],2e-9)

    def test_complex_phases_and_normalization(self):
        z = [.1+.2j,-.2j,.03,.11-.04j]
        psi = w.ket(z,[[i] for i in range(4)])
        self.assertAlmostEqual(sum(abs(a)**2 for a in psi),1.)
        for i in range(4):
            self.assertAlmostEqual(abs(psi[1<<i]-psi[0]*z[i]),0.)
        self.assertAlmostEqual(abs(psi[3]-psi[0]*z[0]*z[1]),0.)

    def test_explicit_old_witness(self):
        R = .4
        v = (1+math.sqrt(1-1.5*R))/2
        r = .75*w.Q*w.Q*R/((1-w.Q)+math.sqrt((1-w.Q)**2-1.5*w.Q*w.Q*R))
        z = [math.sqrt(w.Q/(1-w.Q-r)*x/2) for x in (v,v,1-v,1-v)]
        a = w.describe(z,[[0,1],[2,3]],w.network(11,"internal",0,"click"),"click",R)
        self.assertAlmostEqual(a["delta"],.103187,places=5)
        self.assertLess(a["delta"],.154489-.02)

    def test_block_constraints(self):
        for size in (1,2):
            for mode in ("click","eq30"):
                m = w.network(12,"input",0,mode)
                z,b = w.block_search(.4,size,m,mode,4)
                self.assertLess(w.describe(z,b,m,mode,.4)["constraint_error"],1e-12)

    def test_archived_coverage(self):
        with (w.CONTROL/"results/w-state-20261214/loss.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows),888)
        keys = {(x["figure"],x["cut"],x["R"]) for x in rows}
        self.assertEqual(len(keys),37)
        self.assertEqual(len({(x["stage"],x["arm"],x["mode"]) for x in rows}),24)

    def test_eq30_uses_unit_single_excitation_throughout_search(self):
        row = dict(figure="12", stage="input", arm="1", mode="eq30",
                   cut="separable", R=".4", paper=".4", delta=".4")
        observe = w.observe

        def check(a, m, mode):
            self.assertAlmostEqual(sum(abs(v)**2 for v in a), 1., places=12)
            return observe(a, m, mode)

        with patch.object(w, "observe", side_effect=check):
            w.solve(row, {.4: w.products(.4, 8)}, 1)

    def test_output_temporary_directory(self):
        with tempfile.TemporaryDirectory() as d:
            # Serialization and full original-row coverage; search is tested separately.
            def cheap(row,candidates,steps):
                return dict(delta=.5,constraint_error=0.,state=[[1.,0.]],
                            condition="inside_band_not_certificate",
                            **{k:row[k] for k in ("figure","stage","arm","mode")})
            with patch.object(w,"products",return_value=[]), patch.object(w,"solve",side_effect=cheap):
                target = Path(d)/"metrics.json"
                result = w.run(target,4,4)
            self.assertEqual(json.loads(target.read_text())["rows"],888)
            with target.with_name("comparison.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))),888)
            self.assertEqual(result["rows"],888)


if __name__ == "__main__":
    unittest.main()
