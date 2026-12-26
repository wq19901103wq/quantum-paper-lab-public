import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import ghz_survival as g


class Survival(unittest.TestCase):
    def test_mixed_state_steps(self):
        for n in range(2,7):
            w = g.werner(n,.61)
            rho = g.old.werner_type(n,.61)
            np.testing.assert_allclose(g.density(w),rho,atol=1e-14)
            for op in [1,2,1,2]:
                rho,p = (g.old.step_p1 if op==1 else g.old.step_p2)(rho,n)
                w,q = g.step(w,op)
                self.assertAlmostEqual(p,q,places=12)
                np.testing.assert_allclose(g.density(w),rho,atol=1e-12,rtol=0)

    def test_bell_fusion(self):
        # Explicit branch projection onto the target Alice qubit, followed
        # by the known X correction on the last participant.
        f = .9
        fr = g.old.reduced_fidelity(3,f)
        weights = np.array([fr]+[(1-fr)/3]*3)
        rho = g.dejmps.rotate(np.diag(weights),g.dejmps.BELL.T)
        for j in range(7):
            out = np.zeros((8,8),complex)
            joint = np.kron(rho,rho)
            for m in [0,1]:
                idx = [8*a+4*b+2*(a^m)+(c^m) for a in range(2) for b in range(2) for c in range(2)]
                out += joint[np.ix_(idx,idx)]
            w = g.dejmps.populations(rho)
            self.assertAlmostEqual(g.old.fidelity_plus(out,3),w[0]**2+w[3]**2,places=12)
            if j in [5,6]:
                self.assertEqual(g.old.fidelity_plus(out,3)>=g.TARGET,j==6)
            rho,_ = g.dejmps.purify(rho,rho)
        self.assertEqual(g.indirect(3,f,final=True)[1],6)

    def test_order_and_cost(self):
        at51, at53, high = [g.cases(3,t) for t in (.51,.53,.970366)]
        self.assertLess(at51['gap'],0)
        self.assertGreater(at53['gap'],0)
        self.assertGreater(high['gap'],0)
        self.assertLess(high['direct_yield'],high['fused_yield'])
        self.assertGreater(high['direct_cnot'],high['fused_cnot'])
        self.assertAlmostEqual(g.cases(4,1.)['fused_cnot'],2.)
        self.assertEqual(g.indirect(3,.4)[1],None)

    def test_table(self):
        for i in range(2,7):
            row = g.table(i)
            self.assertLess(abs(row['measured_B']-g.B[i-2]),1e-12)
            self.assertIsNone(row['previous_J'])
            self.assertIsNotNone(row['paper_J'])
            self.assertEqual(row['original_2sig'],i<6)
            self.assertGreater(row['p2_upper'],0)
            self.assertLess(row['p2_lower'],0)
        m = json.loads((g.BASE/'metrics.json').read_text())
        self.assertEqual(m['tracks']['pair']['within'],19)
        self.assertEqual(m['tracks']['direct']['within'],20)
